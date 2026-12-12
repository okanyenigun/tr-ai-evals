"""Run the full GPQA Diamond benchmark locally through Ollama.

Run with uv from the repository root. The default uses the Turkish dataset.
Pass --en for the English baseline with the same models and choice order.
Rerunning the same configuration resumes from its last saved answer.

By default, PolyOllama starts as many servers per model as fit on the GPU and
uses NVIDIA MPS when available. This unloads models from the system Ollama
server before the run. Pass --serial to use the system server directly.
"""

import argparse
from contextlib import nullcontext

from polyollama import MPSContext

from tr_ai_evals.benchmarks.gpqa_diamond.funcs import (
    load_questions,
    load_versioned,
    prepare_items,
    run_evaluation,
)
from tr_ai_evals.benchmarks.mmlu_pro_tr.funcs import unload_models


MODELS = [
    "gemma4:e4b",
    "ornith-1.5:35b",
    "muse-glimmer:30b",
    "gemma3:27b",
    "deepseek-r1:14b",
    "qwen3.8:27b",
]
EXPERIMENTS = {"tr": 3, "en": 4}
OLLAMA_HOST = "http://127.0.0.1:11434"
DATASET_VERSION = "v1"
TEMPLATE_VERSION = "v1"
PARAMS_VERSION = "v2"
SAMPLE_VERSION = "v1"
MAX_SERVERS = 16
SPARE_SERVERS = 1


def main(language: str, *, parallel: bool = True) -> int:
    prefix = f"gpqa_diamond_{language}"
    data_spec, data_version = load_versioned(
        "data_versions", f"{prefix}_questions", DATASET_VERSION
    )
    template, template_version = load_versioned(
        "templates", f"{prefix}_template", TEMPLATE_VERSION
    )
    params, params_version = load_versioned(
        "params", "gpqa_diamond_ollama_params", PARAMS_VERSION
    )
    sample, sample_version = load_versioned("samples", f"{prefix}_full", SAMPLE_VERSION)
    split = sample["split"]
    items = prepare_items(load_questions(data_spec, split), template, params, sample)
    versions = {
        "dataset": {
            **data_version,
            "repo": data_spec["repo"],
            "config": data_spec["config"],
            "revision": data_spec["revision"],
            "split": split,
        },
        "template": template_version,
        "params": params_version,
        "sample": sample_version,
    }
    experiment = EXPERIMENTS[language]
    print(f"Experiment {experiment} ({language}): {len(items)} questions per model.")
    use_mps = parallel and MPSContext.is_available()
    inference = (
        {
            "max_servers": MAX_SERVERS,
            "spare_servers": SPARE_SERVERS,
            "mps": use_mps,
        }
        if parallel
        else None
    )
    if parallel:
        unload_models(OLLAMA_HOST)
    failures = []
    with MPSContext(gpu_id=0) if use_mps else nullcontext():
        for index, model in enumerate(MODELS, start=1):
            print(f"\n[{index}/{len(MODELS)}] {model}", flush=True)
            try:
                results, manifest, folder = run_evaluation(
                    items,
                    experiment=experiment,
                    model=model,
                    host=OLLAMA_HOST,
                    template=template,
                    params=params,
                    versions=versions,
                    resume=True,
                    parallel=inference,
                )
            except Exception as error:
                failures.append(model)
                print(f"{model} stopped: {type(error).__name__}: {error}", flush=True)
                continue
            correct = sum(record["correct"] for record in results)
            invalid = sum(record["invalid"] for record in results)
            failed = sum(bool(record.get("error")) for record in results)
            print(
                f"{model}: {correct}/{len(items)} correct ({correct / len(items):.2%}), "
                f"{invalid} invalid, {failed} failed."
            )
            print(f"Run {manifest['run_id']}: {folder}", flush=True)

    if failures:
        print(f"Unfinished models: {', '.join(failures)}. Rerun to resume.")
    return int(bool(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--en", action="store_true", help="use the English dataset instead of Turkish"
    )
    parser.add_argument(
        "--serial", action="store_true", help="use one system Ollama server"
    )
    args = parser.parse_args()
    try:
        raise SystemExit(main("en" if args.en else "tr", parallel=not args.serial))
    except KeyboardInterrupt:
        print("\nStopped. Rerun the same command to resume.")
        raise SystemExit(130) from None
