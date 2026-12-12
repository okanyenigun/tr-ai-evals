"""Prepare and record versioned GPQA Diamond evaluations."""

from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import nullcontext
from datetime import UTC, datetime
from functools import partial
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
from time import perf_counter

from datasets import load_dataset
from filelock import FileLock
import httpx
import ollama

from tr_ai_evals.benchmarks.mmlu_pro_tr import funcs as ollama_pool


HERE = Path(__file__).parent
EXPERIMENTS_DIR = HERE / "experiments"
METHOD = "gpqa_diamond_zero_shot_chat_v1"
LETTERS = "ABCD"
CHOICE_FIELDS = [
    "Incorrect Answer 1",
    "Incorrect Answer 2",
    "Incorrect Answer 3",
    "Correct Answer",
]
PEG_PARSE_ERROR = (
    "The model produced output that does not match the expected peg-native format"
)
# These versions used the same prompts, requests, and answer extraction.
RESUMABLE_SCORER_HASHES = {
    "1d0d8db805545ba225bb4ae86589091f450f87b140dc695630c79152f0c746fb",
    "099dafcd574b463ccdcb6843a37e12cdd926ddaa80212c90cb026f045779f30e",
}
# These launcher revisions differ only in formatting and worker startup logging.
RESUMABLE_LAUNCHER_HASHES = {
    "a086b08b412bbd9356ca6fa75fb4196d10fccebed9ccf2c9492ec807efffbb6c",
    "b2f0b0cd038da65ba3b490ef9a6cd6ec5210a4b46ef0dc6c7a8f8ac54d2751ab",
    "ed6b2dc5e2324879effea77cb12e7e83405e99186186bbab973e7f6044b798e1",
}


def short_hash(value) -> str:
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()[:8]


def load_versioned(folder: str, name: str, revision: str) -> tuple[dict, dict]:
    """Load an immutable version file and return its manifest reference."""
    path = HERE / folder / f"{name}_{revision}.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    return value, {"name": name, "version": revision, "hash": short_hash(value)}


def load_questions(dataset: dict, split: str):
    questions = load_dataset(
        dataset["repo"],
        dataset["config"],
        revision=dataset["revision"],
        split=split,
        token=dataset.get("token_required"),
    )
    expected_shape = (dataset["num_rows"][split], dataset["num_columns"])
    if questions.shape != expected_shape:
        raise ValueError(
            f"Dataset shape is {questions.shape}, expected {expected_shape}."
        )
    record_ids = questions["Record ID"]
    if len(set(record_ids)) != len(questions) or any(
        not record_id for record_id in record_ids
    ):
        raise ValueError("GPQA Record IDs must be present and unique.")
    return questions


def prepare_items(questions, template: dict, params: dict, sample: dict) -> list[dict]:
    """Shuffle in dataset order so paired English and Turkish records share an answer key."""
    if questions.split != sample["split"]:
        raise ValueError("The sample and dataset splits differ.")
    choice_rng = random.Random(params["choice_order_seed"])
    items = {}
    for row in questions:
        fields = CHOICE_FIELDS.copy()
        choice_rng.shuffle(fields)
        choices = "\n".join(
            f"({letter}) {row[field]}"
            for letter, field in zip(LETTERS, fields, strict=True)
        )
        items[row["Record ID"]] = {
            "record_id": row["Record ID"],
            "domain": row["High-level domain"],
            "prompt": template["prompt"].format(
                question=row["Question"], choices=choices
            ),
            "expected": LETTERS[fields.index("Correct Answer")],
        }

    record_ids = sample["record_ids"]
    if record_ids is None:
        record_ids = list(items)
    if (
        not record_ids
        or len(set(record_ids)) != len(record_ids)
        or not set(record_ids) <= items.keys()
    ):
        raise ValueError(
            "The sample must contain at least one record and use unique IDs from the dataset."
        )
    selected = [items[record_id] for record_id in record_ids]
    if Counter(item["domain"] for item in selected) != sample["domain_counts"]:
        raise ValueError("The sample does not match its versioned domain counts.")
    return selected


def parse_final_answer(text: str | None, template: dict) -> str | None:
    if template["answer_line"] != "last_nonblank":
        raise ValueError("Unsupported answer line rule.")
    lines = (text or "").strip().splitlines()
    final_line = lines[-1].strip() if lines else ""
    if template["strip_markdown_bold"]:
        final_line = final_line.replace("**", "").strip()
    flags = re.IGNORECASE if template["ignore_case"] else 0
    match = re.fullmatch(template["answer_pattern"], final_line, flags)
    return match.group(1).upper() if match else None


def command_output(*command: str) -> str | None:
    try:
        result = subprocess.run(
            command, cwd=HERE, capture_output=True, text=True, check=True, timeout=5
        )
        return result.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return None


def run_environment(host: str) -> dict:
    try:
        response = httpx.get(f"{host.rstrip('/')}/api/version", timeout=5)
        response.raise_for_status()
        server_version = response.json().get("version")
    except (httpx.HTTPError, ValueError):
        server_version = None
    git_status = command_output("git", "status", "--porcelain")
    return {
        "git": {
            "commit": command_output("git", "rev-parse", "HEAD"),
            "dirty": bool(git_status) if git_status is not None else None,
        },
        "ollama": server_version,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {
            package: version(package)
            for package in (
                "datasets",
                "filelock",
                "httpx",
                "ollama",
                "pandas",
                "polyollama",
                "pyarrow",
            )
        },
        "gpu": command_output(
            "nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"
        ),
    }


def write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def canonical_model_parameters(parameters: str | None) -> str | None:
    """Ignore Ollama's display order while preserving the order of repeated keys."""
    if not parameters:
        return parameters
    lines = [line for line in parameters.splitlines() if line.strip()]
    return "\n".join(sorted(lines, key=lambda line: line.split(maxsplit=1)[0]))


def manifest_matches(saved: dict, config: dict, record_ids: list[str]) -> bool:
    if saved.get("record_ids") != record_ids:
        return False
    if saved.get("scoring_code_sha256") not in RESUMABLE_SCORER_HASHES | {
        config["scoring_code_sha256"]
    }:
        return False
    if (
        canonical_model_parameters(saved.get("model_parameters"))
        != config["model_parameters"]
    ):
        return False
    saved_inference = saved.get("inference", {})
    inference = config["inference"]
    current_launcher = inference.get("launcher_sha256")
    if (
        current_launcher in RESUMABLE_LAUNCHER_HASHES
        and saved_inference.get("launcher_sha256") in RESUMABLE_LAUNCHER_HASHES
    ):
        saved_inference = {**saved_inference, "launcher_sha256": current_launcher}
    if saved_inference != inference:
        return False
    return all(
        saved.get(key) == value
        for key, value in config.items()
        if key not in {"model_parameters", "scoring_code_sha256", "inference"}
    )


def find_saved_run(
    root: Path, model_slug: str, config: dict, record_ids: list[str]
) -> Path | None:
    """Prefer the matching run with the most saved answers over empty or shorter runs."""
    most_saved = -1
    selected = None
    for manifest_path in sorted(root.glob(f"{model_slug}_*/manifest.json")):
        saved = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_matches(saved, config, record_ids):
            answers = manifest_path.with_name("answers.jsonl")
            count = answers.read_bytes().count(b"\n") if answers.is_file() else 0
            if count > most_saved:
                most_saved = count
                selected = manifest_path.parent
    return selected


def read_answers(path: Path, expected_ids: list[str]) -> list[dict]:
    """Recover complete lines after an interruption and verify sample membership."""
    if not path.exists():
        return []
    data = path.read_bytes()
    complete = data.rfind(b"\n") + 1
    if complete < len(data):
        os.truncate(path, complete)
    records = [json.loads(line) for line in data[:complete].splitlines()]
    saved_ids = {record["record_id"] for record in records}
    if len(saved_ids) != len(records) or not saved_ids <= set(expected_ids):
        raise ValueError(f"Saved answers in {path} do not match the versioned sample.")
    return records


def peg_failure_record(item: dict, seconds: float | None) -> dict:
    """Count a parser failure in the score denominator and record its cause."""
    return {
        "record_id": item["record_id"],
        "domain": item["domain"],
        "response": None,
        "thinking": None,
        "answer": None,
        "expected": item["expected"],
        "correct": False,
        "invalid": False,
        "stop_reason": "peg_native_parse_error",
        "error": PEG_PARSE_ERROR,
        "status_code": 500,
        "prompt_tokens": None,
        "output_tokens": None,
        "seconds": seconds,
    }


def ask_question(
    client, model: str, item: dict, template: dict, options: dict, thinking: bool | None
) -> dict:
    before = perf_counter()
    try:
        reply = client.chat(
            model=model,
            messages=[{"role": "user", "content": item["prompt"]}],
            options=options,
            think=thinking,
            stream=False,
        )
    except ollama.ResponseError as error:
        if error.status_code == 500 and PEG_PARSE_ERROR in str(error):
            return peg_failure_record(item, perf_counter() - before)
        # The server may stop a repeating generation and return it as a model error.
        if "token repeat limit reached" not in str(error):
            raise
        reply = None
    elapsed = perf_counter() - before
    if reply is not None and (not reply.done or reply.done_reason is None):
        raise RuntimeError(
            "Ollama returned an incomplete response. Rerun to resume this question."
        )
    text = reply.message.content if reply is not None else None
    answer = parse_final_answer(text, template)
    return {
        "record_id": item["record_id"],
        "domain": item["domain"],
        "response": text,
        "thinking": reply.message.thinking if reply is not None else None,
        "answer": answer,
        "expected": item["expected"],
        "correct": answer == item["expected"],
        "invalid": answer is None,
        "stop_reason": reply.done_reason if reply is not None else "repeat_limit",
        "prompt_tokens": reply.prompt_eval_count if reply is not None else None,
        "output_tokens": reply.eval_count if reply is not None else None,
        "seconds": elapsed,
    }


def ask_questions(clients: list[ollama.Client], items: list[dict], ask):
    """Keep one request in flight per server and yield answers as they finish."""
    if len(clients) == 1:
        for item in items:
            yield ask(clients[0], item=item)
        return

    executor = ThreadPoolExecutor(max_workers=len(clients))
    pending = iter(items)
    active = {}

    def submit(client):
        item = next(pending, None)
        if item is not None:
            active[executor.submit(ask, client, item=item)] = client

    try:
        for client in clients:
            submit(client)
        failure = None
        while active:
            finished, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in finished:
                client = active.pop(future)
                try:
                    record = future.result()
                except Exception as error:
                    if failure is None:
                        failure = error
                else:
                    yield record
                if failure is None:
                    submit(client)
        if failure is not None:
            raise failure
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def run_evaluation(
    items: list[dict],
    *,
    experiment: int,
    model: str,
    host: str,
    template: dict,
    params: dict,
    versions: dict,
    resume: bool = False,
    parallel: dict | None = None,
) -> tuple[list[dict], dict, Path]:
    """Score one call per item and record settings, responses, and the summary locally."""
    client = ollama.Client(host=host, timeout=params["request_timeout_seconds"])
    installed = next(
        (item for item in client.list().models if item.model == model), None
    )
    if installed is None:
        raise ValueError(f"Install the selected model with ollama pull {model}.")
    model_info = client.show(model)
    thinking_options = params.get("thinking_options")
    thinking = (
        True
        if thinking_options and "thinking" in (model_info.capabilities or [])
        else None
    )
    options = dict(params["ollama_options"])
    if thinking:
        options.update(thinking_options)
    environment = run_environment(host)
    started = datetime.now(UTC)
    config = {
        "experiment": experiment,
        "method": METHOD,
        "model": model,
        "model_digest": installed.digest,
        "model_parameters": canonical_model_parameters(model_info.parameters),
        **versions,
        "shots": 0,
        "options": options,
        "think": thinking,
        "choice_order_seed": params["choice_order_seed"],
        "scoring_code_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "prompts_hash": short_hash([item["prompt"] for item in items]),
        "runtime_hash": short_hash(
            {key: value for key, value in environment.items() if key != "git"}
        ),
        "inference": {"backend": "ollama"},
    }
    if parallel is not None:
        config["inference"] = {
            "backend": "polyollama",
            **parallel,
            "launcher_sha256": sha256(
                Path(ollama_pool.__file__).read_bytes()
            ).hexdigest(),
        }
    model_slug = re.sub(r"[^A-Za-z0-9.]+", "-", model)
    root = EXPERIMENTS_DIR / f"experiment_{experiment}"
    run_id = f"{model_slug}_{short_hash(config)}"
    if not resume:
        run_id += f"_{started:%Y%m%dT%H%M%S%fZ}"
    folder = root / run_id
    record_ids = [item["record_id"] for item in items]
    if resume:
        folder = find_saved_run(root, model_slug, config, record_ids) or folder
        run_id = folder.name
    folder.mkdir(parents=True, exist_ok=resume)
    manifest_path = folder / "manifest.json"
    answers_path = folder / "answers.jsonl"
    with FileLock(folder / ".run.lock", timeout=0):
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if not manifest_matches(manifest, config, record_ids):
                raise ValueError(f"Saved manifest in {folder} does not match this run.")
        else:
            manifest = {
                **config,
                "run_id": run_id,
                "timestamp": started.isoformat(),
                "record_ids": record_ids,
                "environment": environment,
            }
            write_json(manifest_path, manifest)

        records = {
            record["record_id"]: record
            for record in read_answers(answers_path, record_ids)
        }
        if resume:
            print(f"{run_id}: {len(records)}/{len(items)} saved answers.")
        pending = [item for item in items if item["record_id"] not in records]
        if pending:
            manifest["peg_failure_policy"] = {
                "version": "v1",
                "scoring_code_sha256": config["scoring_code_sha256"],
            }
            write_json(manifest_path, manifest)
            servers = (
                nullcontext([host])
                if parallel is None
                else ollama_pool.ollama_servers(
                    model,
                    options["num_ctx"],
                    parallel["max_servers"],
                    installed.digest,
                    spare=parallel["spare_servers"],
                )
            )
            ask = partial(
                ask_question,
                model=model,
                template=template,
                options=options,
                thinking=thinking,
            )
            with servers as hosts, answers_path.open("a", encoding="utf-8") as answers:
                if not hosts:
                    raise RuntimeError(f"No Ollama servers started for {model}.")
                clients = [
                    ollama.Client(
                        host=worker, timeout=params["request_timeout_seconds"]
                    )
                    for worker in hosts
                ]
                for record in ask_questions(clients, pending, ask):
                    record["servers"] = len(clients)
                    answers.write(json.dumps(record, ensure_ascii=False) + "\n")
                    answers.flush()
                    records[record["record_id"]] = record
                    if record.get("error"):
                        print(
                            f"{model} {record['record_id']} failed to score ({record['stop_reason']}).",
                            flush=True,
                        )
                    if resume and len(records) % 10 == 0:
                        print(f"{model}: {len(records)}/{len(items)} answered.")

        results = [records[record_id] for record_id in record_ids]
        correct = sum(record["correct"] for record in results)
        summary = {
            "run_id": run_id,
            "questions": len(results),
            "correct": correct,
            "invalid": sum(record["invalid"] for record in results),
            "failed": sum(bool(record.get("error")) for record in results),
            "accuracy": correct / len(results),
            "stop_reasons": dict(Counter(record["stop_reason"] for record in results)),
        }
        write_json(folder / "summary.json", summary)
    return results, manifest, folder
