"""Prove that parallel Ollama servers give the same answers as one server, and measure how much faster they are.

Usage:
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/check_parallel.py
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/check_parallel.py --model gemma2:2b --questions 100
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/check_parallel.py --servers 2 4 max

Asks the same questions several times, preferring ones the model's benchmark run has already answered:
1. one at a time on the system Ollama service, as the benchmark ran until now;
2. on polyollama servers sharing the GPU through MPS, as many as fit in GPU memory (or at most each
   number given with --servers).
Prints the time each took and how many answers came out word for word the same as in step 1, and
as in the model's saved benchmark run where it has answered them.

Everything is saved under experiments/parallel_check/, apart from the benchmark's runs, so nothing
here counts toward the results. The system Ollama service unloads its models first.
"""

import argparse
import contextlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import ollama
from polyollama import MPSContext

from tr_ai_evals.benchmarks.mmlu_pro_tr.funcs import (
    EXPERIMENTS_DIR,
    generate_run_id,
    generation_options,
    ollama_servers,
    read_answers,
    run_experiment,
    unload_models,
)
from tr_ai_evals.benchmarks.mmlu_pro_tr.run_all_models import (
    MAX_SERVERS,
    MODELS,
    build_run_manifest,
    load_setup,
)

CHECK_DIR = EXPERIMENTS_DIR / "parallel_check"


def timed_run(label: str, folder: Path, setup, manifest: dict, questions: list[dict], hosts: list[str] | None) -> dict:
    """Ask the questions on the given servers into a fresh folder; return the time it took and the scores."""
    print(f"\n--- {label} ---", flush=True)
    started = time.perf_counter()
    summary = run_experiment(
        manifest, questions, setup.make_prompt, setup.params, setup.template, hosts=hosts, folder=folder
    )
    return {
        "label": label,
        "folder": folder.name,
        "servers": len(hosts) if hosts else 1,
        "seconds": round(time.perf_counter() - started, 1),
        "accuracy": summary["accuracy"],
        "invalid": summary["invalid"],
        "failed": summary["failed"],
    }


def runner_settings() -> list[str]:
    """Return the settings of each model process Ollama is running now (its llama-server command line).

    The port is left out, so servers that run the model the same way give the same line.
    """
    output = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True, check=True).stdout
    lines = [line for line in output.splitlines() if "llama-server" in line and "--model" in line]
    return [re.sub(r"--port \d+ ", "", line) for line in lines]


def is_right(record: dict) -> bool:
    return record["prediction"] == record["correct_answer"]


def same_answers(first: dict[int, dict], second: dict[int, dict]) -> tuple[int, int]:
    """Return (answers word for word the same, answers compared) over the questions both have answered."""
    shared = [question_id for question_id in first if question_id in second]
    same = sum(first[question_id]["response"] == second[question_id]["response"] for question_id in shared)
    return same, len(shared)


def main(model: str, language: str, count: int, server_limits: list[str]) -> int:
    sys.stdout.reconfigure(line_buffering=True)
    setup = load_setup(language, questions_per_category=None)
    manifest = build_run_manifest(model, setup)
    benchmark_path = EXPERIMENTS_DIR / f"experiment_{manifest['experiment']}" / generate_run_id(manifest) / "answers.jsonl"
    benchmark = read_answers(benchmark_path)
    # Questions the benchmark run has already answered come first, so they can be compared too.
    answered = [question for question in setup.questions if benchmark.get(question["question_id"], {}).get("error", 1) is None]
    rest = [question for question in setup.questions if question not in answered]
    questions = (answered + rest)[:count]
    num_ctx = generation_options(setup.params, manifest["thinking"])["num_ctx"]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    root = CHECK_DIR / f"{language}_{re.sub(r'[^A-Za-z0-9.]+', '-', model)}_{stamp}"
    print(f"Checking {model} ({language.upper()}) on {len(questions)} questions; answers go to {root}")

    # 1. One at a time on the system service, as the benchmark ran until now. The model is loaded
    # first, so loading time isn't counted, as it isn't for the parallel servers either.
    unload_models()
    ollama.Client().generate(model=model, prompt="", options={"num_ctx": num_ctx})
    system_settings = runner_settings()
    results = [timed_run("system Ollama service, one at a time", root / "1_system_service", setup, manifest, questions, None)]
    results[0]["runner_settings"] = system_settings
    unload_models()

    # 2. polyollama servers, inside MPS so they share the GPU at the same time.
    with MPSContext(gpu_id=0) if MPSContext.is_available() else contextlib.nullcontext():
        for position, limit in enumerate(server_limits, start=2):
            most = MAX_SERVERS if limit == "max" else int(limit)
            with ollama_servers(model, num_ctx, most, manifest["model_digest"]) as hosts:
                settings = runner_settings()
                folder = root / f"{position}_polyollama_{len(hosts)}_servers"
                label = f"polyollama, {len(hosts)} servers (limit {limit})"
                results.append(timed_run(label, folder, setup, manifest, questions, hosts))
                results[-1]["runner_settings"] = settings

    baseline = read_answers(root / "1_system_service" / "answers.jsonl")
    for result in results:
        answers = read_answers(root / result["folder"] / "answers.jsonl")
        result["same_as_one_server"] = same_answers(baseline, answers)
        result["same_as_benchmark_run"] = same_answers(benchmark, answers)
        result["speedup"] = round(results[0]["seconds"] / result["seconds"], 2)
        # Questions one server got right and this setup got wrong, and the other way round.
        result["right_to_wrong"] = sum(is_right(baseline[q]) and not is_right(answers[q]) for q in baseline)
        result["wrong_to_right"] = sum(not is_right(baseline[q]) and is_right(answers[q]) for q in baseline)

    print(f"\n=== {model} ({language.upper()}), {len(questions)} questions ===")
    print(
        f"{'Setup':<44} {'Time':>9} {'Speed-up':>9} {'Same as 1 server':>17} {'Same as benchmark':>18} "
        f"{'Right>wrong':>12} {'Wrong>right':>12} {'Accuracy':>9}"
    )
    for result in results:
        same, compared = result["same_as_one_server"]
        same_run, compared_run = result["same_as_benchmark_run"]
        print(
            f"{result['label']:<44} {result['seconds']:>8.1f}s {result['speedup']:>8.2f}x "
            f"{f'{same} / {compared}':>17} {f'{same_run} / {compared_run}' if compared_run else '-':>18} "
            f"{result['right_to_wrong']:>12} {result['wrong_to_right']:>12} {result['accuracy']:>8.1%}"
        )
    (root / "summary.json").write_text(
        json.dumps({"model": model, "language": language, "questions": len(questions), "results": results}, indent=2),
        encoding="utf-8",
    )
    print("\nHow Ollama started the model (the port left out):")
    for result in results:
        print(f"  {result['label']}:")
        for setting in sorted(set(result["runner_settings"])):
            print(f"    {result['runner_settings'].count(setting)} x {setting}")
    all_same = all(result["same_as_one_server"][0] == result["same_as_one_server"][1] for result in results)
    print("\nAll answers are the same as on one server." if all_same else "\nWARNING: some answers differ from one server.")
    return 0 if all_same else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=MODELS[0], help=f"model to check (default: {MODELS[0]})")
    parser.add_argument("--en", action="store_true", help="use the English questions instead of Turkish")
    parser.add_argument("--questions", type=int, default=100, help="how many questions to ask (default: 100)")
    parser.add_argument(
        "--servers", nargs="+", default=["max"],
        help="parallel set-ups to try: at most this many servers each, or max for as many as fit (default: max)",
    )
    args = parser.parse_args()
    try:
        sys.exit(main(args.model, "en" if args.en else "tr", args.questions, args.servers))
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(130)
