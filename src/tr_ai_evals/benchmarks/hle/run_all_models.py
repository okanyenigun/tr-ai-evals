"""Answer all 2,500 Turkish HLE questions with each model on a local vLLM server.

Run with uv from the repository root:

    uv run python -m tr_ai_evals.benchmarks.hle.run_all_models

The run takes days. Stop it at any time with Ctrl+C (or by killing the process);
rerunning the same command resumes each model from its last saved answer. Failed
requests are not saved, so a rerun retries them. Pass --models to run only some.

Each answer is judged in the background as soon as it is saved, with the official
judge prompt, and the progress line shows the accuracy so far. Judging needs
OPENAI_API_KEY (from the environment or the project .env). Pass --no-judge to only
answer; judging resumes the same way, so the answers can be judged later.

Before starting a server the script waits until the GPU is free, so it does not
take memory another job is using. Each server is stopped when its model is done,
fails or the script is stopped.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import signal
import subprocess
from threading import Lock
import time

from openai import OpenAI

from tr_ai_evals.benchmarks.hle import funcs, vllm_funcs


# Model name -> its settings version, in run order. Ornith v2 and Qwen v2 ran out of
# GPU memory on a large image question; v3 leaves more memory free and starts a new run.
MODELS = {"qwen38_27b": "v3", "muse_glimmer_30b": "v2", "ornith15_35b": "v3"}
EXPERIMENT = 4
DATASET_VERSION = "v1"
TEMPLATE_VERSION = "v1"
SAMPLE_VERSION = "v1"
JUDGE_TEMPLATE_VERSION = "v1"
JUDGE_PARAMS_VERSION = "v2"
JUDGE_WORKERS = 4
LOG_DIR = funcs.EXPERIMENTS_DIR / f"experiment_{EXPERIMENT}" / "server_logs"
# Memory another job may hold before the GPU counts as busy.
BUSY_GPU_MIB = 2048
GPU_POLL_SECONDS = 60


def gpu_used_mib() -> int:
    output = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    return int(output.split()[0])


def wait_for_free_gpu() -> None:
    """Wait until no other job holds GPU memory. Our own running server does not count."""
    state = vllm_funcs.container_state()
    if state and state["running"]:
        return
    used = gpu_used_mib()
    if used <= BUSY_GPU_MIB:
        return
    print(
        f"The GPU is busy ({used:,} MiB in use). Waiting for it to be free...",
        flush=True,
    )
    while gpu_used_mib() > BUSY_GPU_MIB:
        time.sleep(GPU_POLL_SECONDS)
    print("The GPU is free.", flush=True)


def load_openai_key() -> None:
    """Take OPENAI_API_KEY from the project .env if it is not already set."""
    if os.environ.get("OPENAI_API_KEY"):
        return
    root = next(
        p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file()
    )
    env_file = root / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "OPENAI_API_KEY":
                os.environ["OPENAI_API_KEY"] = value.strip().strip("\"'")
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit(
            "Set OPENAI_API_KEY in the environment or the project .env, or pass --no-judge."
        )


class LiveJudge:
    """Judge answers in the background as they are saved, in the same file funcs.judge_answers uses."""

    def __init__(self, items: list[dict], template: dict, params: dict, versions: dict):
        self.items = {item["id"]: item for item in items}
        self.template, self.params, self.versions = template, params, versions
        self.judge_id = funcs.short_hash(versions)
        self.client = OpenAI(
            api_key=os.environ["OPENAI_API_KEY"],
            timeout=params["timeout_seconds"],
            max_retries=params["max_retries"],
        )
        self.lock = Lock()
        self.pool = None
        self.path = None
        self.judged: dict[str, dict] = {}
        self.queued: set[str] = set()
        # Answers with no response, such as those cut off at the output limit: wrong without judging.
        self.no_response: set[str] = set()

    def start(self, folder: Path) -> None:
        """Open a run's judgement file and queue every saved answer not yet judged."""
        self.pool = ThreadPoolExecutor(max_workers=JUDGE_WORKERS)
        self.path = folder / f"judged_{self.judge_id}.jsonl"
        funcs.write_json(folder / f"judge_{self.judge_id}.json", self.versions)
        self.judged = funcs.read_jsonl(self.path)
        self.queued = set()
        self.no_response = set()
        for record in funcs.read_jsonl(folder / "answers.jsonl").values():
            self.submit(record)

    def submit(self, record: dict) -> None:
        # Like funcs.judge_answers: a missing response is never judged and counts as wrong.
        record_id = record["record_id"]
        with self.lock:
            if record["response"] is None:
                self.no_response.add(record_id)
                return
            if record_id in self.judged or record_id in self.queued:
                return
            self.queued.add(record_id)
        self.pool.submit(self._judge, self.items[record_id], record["response"])

    def _judge(self, item: dict, response: str) -> None:
        judgement = funcs.judge_response(
            self.client, item, response, self.template, self.params
        )
        with self.lock:
            self.queued.discard(item["id"])
            if judgement is not None:  # A failed call is retried on the next run.
                with self.path.open("a", encoding="utf-8") as output:
                    output.write(json.dumps(judgement, ensure_ascii=False) + "\n")
                self.judged[item["id"]] = judgement

    def on_answer(self, record: dict, item: dict, folder: Path) -> str:
        """Hook for vllm_funcs.generate_answers: judge the new answer, report the accuracy so far."""
        if self.path is None or self.path.parent != folder:
            self.start(folder)
        self.submit(record)
        return " | " + self.progress()

    def progress(self) -> str:
        """Correct out of the answers scored so far; answers awaiting the judge are left out."""
        with self.lock:
            judged = len(self.judged)
            no_response = len(self.no_response)
            correct = sum(j["correct"] == "yes" for j in self.judged.values())
        scored = judged + no_response
        share = f"{100 * correct / scored:.1f}%" if scored else "-"
        return f"accuracy so far {share} ({correct}/{scored}: {judged} judged, {no_response} without an answer)"

    def finish(self, wait: bool) -> None:
        """Wait for queued judgements, or drop them when the run is stopped."""
        if self.pool is not None:
            self.pool.shutdown(wait=wait, cancel_futures=not wait)
        self.pool = self.path = None

    def metrics(self) -> dict:
        """The official metrics over all questions: missing answers and judgements count as wrong."""
        judgements = [self.judged[i] for i in self.items if i in self.judged]
        return funcs.compute_metrics(judgements, n=len(self.items))


def summary(answers: list[dict], total: int) -> str:
    answered = sum(bool((answer["response"] or "").strip()) for answer in answers)
    cut_off = sum(answer["stop_reason"] == "length" for answer in answers)
    return (
        f"{len(answers):,}/{total:,} saved, {answered:,} with a reply, "
        f"{cut_off:,} hit the output limit"
    )


def main(models: list[str], *, judge: bool = True) -> int:
    source, source_version = funcs.load_versioned(
        "data_versions", "hle_tr_questions", DATASET_VERSION
    )
    template, template_version = funcs.load_versioned(
        "templates", "hle_tr_template", TEMPLATE_VERSION
    )
    sample, sample_version = funcs.load_versioned(
        "samples", "hle_tr_full", SAMPLE_VERSION
    )
    questions = funcs.load_questions(source)
    items = funcs.select_items(questions, sample)
    print(f"Experiment {EXPERIMENT}: {len(items):,} questions per model.", flush=True)

    live_judge = None
    if judge:
        load_openai_key()
        judge_template, judge_template_version = funcs.load_versioned(
            "templates", "hle_judge_template", JUDGE_TEMPLATE_VERSION
        )
        judge_params, judge_params_version = funcs.load_versioned(
            "params", "hle_judge_params", JUDGE_PARAMS_VERSION
        )
        judge_versions = {
            "judge_template": judge_template_version,
            "judge_params": judge_params_version,
        }
        live_judge = LiveJudge(items, judge_template, judge_params, judge_versions)
        print(f"Judging with {judge_params['model']} as answers arrive.", flush=True)

    unfinished = []
    for index, name in enumerate(models, start=1):
        params, params_version = funcs.load_versioned(
            "params", f"hle_tr_vllm_{name}_params", MODELS[name]
        )
        print(
            f"\n[{index}/{len(models)}] {name} ({params['server']['model']})",
            flush=True,
        )
        versions = {
            "dataset": {**source_version, "revision": source["revision"]},
            "template": template_version,
            "params": params_version,
            "sample": sample_version,
        }
        interrupted = True
        try:
            wait_for_free_gpu()
            vllm_funcs.start_server(params)
            answers, manifest, folder = vllm_funcs.generate_answers(
                items,
                experiment=EXPERIMENT,
                template=template,
                params=params,
                versions=versions,
                on_answer=live_judge.on_answer if live_judge else None,
            )
            interrupted = False
        except Exception as error:
            interrupted = False
            unfinished.append(name)
            print(f"{name} stopped: {type(error).__name__}: {error}", flush=True)
            continue
        finally:
            log = vllm_funcs.save_server_log(LOG_DIR, name)
            if log:
                print(f"Server log: {log}", flush=True)
            vllm_funcs.stop_server()
            if live_judge:
                # Finish the queued judgements, unless the script is being stopped.
                live_judge.finish(wait=not interrupted)
        if len(answers) < len(items):
            unfinished.append(name)
        print(f"{name}: {summary(answers, len(items))}.", flush=True)
        if live_judge:
            # Judge any saved answer that was never judged, such as one from a run without judging.
            live_judge.start(folder)
            live_judge.finish(wait=True)
            metrics = live_judge.metrics()
            print(
                f"{name}: accuracy {metrics['accuracy']:.2f}% ± {metrics['accuracy_half_width']:.2f} "
                f"over all {metrics['questions']:,} questions ({metrics['correct']:,} correct, "
                f"{metrics['judged']:,} judged), calibration error {metrics['calibration_error']}.",
                flush=True,
            )
        print(f"Run {manifest['run_id']}: {folder}", flush=True)

    if unfinished:
        print(f"\nUnfinished models: {', '.join(unfinished)}. Rerun to resume.")
    return int(bool(unfinished))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--models", nargs="+", choices=list(MODELS), default=list(MODELS),
        help="run only these models, in this order",
    )  # fmt: skip
    parser.add_argument(
        "--no-judge", action="store_true", help="only answer; judge later"
    )
    args = parser.parse_args()
    # Treat kill like Ctrl+C, so the server is stopped and the GPU freed.
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        raise SystemExit(main(args.models, judge=not args.no_judge))
    except KeyboardInterrupt:
        vllm_funcs.stop_server()
        print("\nStopped. Rerun the same command to resume.")
        raise SystemExit(130) from None
