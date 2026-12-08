"""Run every model through MMLU-Pro-TR (experiment 1), or the original English MMLU-Pro (experiment 2).

Usage:
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/run_all_models.py         # Turkish
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/run_all_models.py --en    # English baseline

Both languages use the same models, generation settings, example questions and question ids, so they
can be compared question by question. It is safe to stop this and run it again: each model continues
where it stopped.

With PARALLEL on, each model runs on as many Ollama servers as fit in GPU memory, started with
polyollama and sharing the GPU through NVIDIA MPS. All their answers go to the model's one run. The
system Ollama service unloads its models first; don't use it until this finishes.
"""

import argparse
import contextlib
import sys
from types import SimpleNamespace

import ollama
from polyollama import MPSContext

from tr_ai_evals.benchmarks.mmlu_pro_tr.funcs import (
    build_manifest,
    build_prompt,
    generation_options,
    get_model_digest,
    load_data,
    load_versioned,
    ollama_servers,
    order_questions,
    stratified_sample,
    run_experiment,
    select_shots,
    thinking_setting,
    unload_models,
)

LANGUAGES = {
    "tr": {
        "experiment": 1,
        "description": "MMLU-Pro-TR test split with the official MMLU-Pro chain-of-thought prompt translated into Turkish.",
        "dataset": "mmlu_pro_tr_questions",
        "template": "mmlu_pro_tr_template",
        "categories": "mmlu_pro_tr_categories",
    },
    "en": {
        "experiment": 2,
        "description": "Original English MMLU-Pro test split with the official chain-of-thought prompt, as a baseline for MMLU-Pro-TR.",
        "dataset": "mmlu_pro_en_questions",
        "template": "mmlu_pro_en_template",
        "categories": "mmlu_pro_en_categories",
    },
}
DATASET_VERSION = "v1"
# v2 has no stop sequence; v1 stopped chat models that start by repeating "Soru:".
TEMPLATE_VERSION = "v2"
CATEGORIES_VERSION = "v1"
PARAMS_NAME = "mmlu_pro_params"
# v3 turns thinking on for models that support it, as the official leaderboard runs reasoning
# models, with 16,384 tokens for thinking and answer. Other models get 4,096-token answers.
# All models answer at temperature 0, as in the official scripts.
# v2 had thinking off; v1 also allowed only 2,048 tokens, which cut off long reasoning.
PARAMS_VERSION = "v3"

# The second round: three larger models on the 10% stratified sample (SAMPLE_FRACTION), in both
# languages. The first round's models already have answers for the sample questions.
MODELS = [
    "phi4:14b",
    "qwen3.8:27b",
    "gemma4:e4b",
]
# The first round asked all 12,032 questions of these six models, which don't support thinking.
FULL_RUN_MODELS = [
    "qwen2.5:3b",
    "gemma2:2b",
    "gemma3:4b",
    "qwen2.5:7b",
    "mistral-small3.2:latest",
    "ministral-3:14b",
]
# Left out: in a 20-per-category check they would have needed about 5 days (qwen3.5:2b) and 13 days
# (gemma4:12b) per language for all questions, mostly because they often think in loops until the
# token limit. Their check runs are kept; add a model to MODELS to continue it.
LEFT_OUT_MODELS = [
    "qwen3.5:2b",
    "gemma4:12b-it-q8_0",
]
# None asks all 12,032 questions. A number, such as 100, asks that many per category: an even sample
# that a later run with None extends without asking anything twice.
QUESTIONS_PER_CATEGORY = None
# A fraction, such as 0.1, asks a stratified random sample: that share of every category and source,
# so the sample has the full set's mix (see stratified_sample and check_sample.py). None asks all.
# A later run with None extends the same runs without asking anything twice.
SAMPLE_FRACTION = 0.1
SAMPLE_SEED = 0
# Run each model on several Ollama servers at once, as many as fit in GPU memory, up to MAX_SERVERS.
# check_parallel.py (qwen2.5:3b, 300 questions) found no significant change in accuracy, at
# 1.33x the speed with 2 servers, 1.41x with 3 and 1.47x with 10. Ollama reuses already computed
# prompt parts (the examples) from earlier questions on the same server, which changes rounding
# slightly, so the wording of some answers depends on which questions each server had before: 223,
# 226 and 167 of 300 answers matched one server word for word. The run uses as many servers as
# fit in GPU memory and RAM, minus SPARE_SERVERS to stay on the safe side; larger models fit fewer
# (mistral-small3.2: 1). With 10 servers and no RAM limit, the first full run ran out of RAM.
PARALLEL = True
MAX_SERVERS = 16
SPARE_SERVERS = 1
# Download models that are not installed. Set to False to skip them instead.
PULL_MISSING_MODELS = True
# Failed requests count as wrong and are not asked again. Set to True only when they failed
# for reasons outside the model, such as Ollama being down.
RETRY_FAILED = False


def prepare_model(model: str, params: dict) -> None:
    """Make sure a model is installed and can load, or raise an error saying why not."""
    client = ollama.Client()
    try:
        get_model_digest(model)
    except ValueError:
        if not PULL_MISSING_MODELS:
            raise
        print(f"Downloading {model}...", flush=True)
        client.pull(model)
    if PARALLEL:
        # The parallel servers load the model themselves.
        return
    # An empty prompt only loads the model, so a broken one fails here and not on every question.
    # Loading it with the run's context length avoids a reload on the first question.
    num_ctx = generation_options(params, thinking_setting(model, params))["num_ctx"]
    client.generate(model=model, prompt="", options={"num_ctx": num_ctx})


def load_setup(
    language: str,
    questions_per_category: int | None = QUESTIONS_PER_CATEGORY,
    sample_fraction: float | None = SAMPLE_FRACTION,
) -> SimpleNamespace:
    """Load a language's questions, examples, template, category names and params, and its prompt builder."""
    if questions_per_category is not None and sample_fraction is not None:
        raise ValueError("Set QUESTIONS_PER_CATEGORY or SAMPLE_FRACTION, not both.")
    config = LANGUAGES[language]
    data, dataset_revision = load_data(name=config["dataset"], version=DATASET_VERSION)
    shots = select_shots(data["validation"])
    template, template_hash = load_versioned("templates", config["template"], TEMPLATE_VERSION)
    category_names, categories_hash = load_versioned("categories", config["categories"], CATEGORIES_VERSION)
    params, params_hash = load_versioned("params", PARAMS_NAME, PARAMS_VERSION)

    questions = order_questions(data["test"])
    if questions_per_category is not None:
        taken = {}
        sample = []
        for question in questions:
            if taken.get(question["category"], 0) < questions_per_category:
                taken[question["category"]] = taken.get(question["category"], 0) + 1
                sample.append(question)
        questions = sample
    if sample_fraction is not None:
        questions = stratified_sample(questions, sample_fraction, SAMPLE_SEED)
    sample = {"fraction": sample_fraction, "seed": SAMPLE_SEED, "questions": len(questions)} if sample_fraction else None

    def make_prompt(question: dict) -> str:
        category = question["category"]
        return build_prompt(template, category_names[category], shots[category], question)

    return SimpleNamespace(
        language=language, config=config, dataset_revision=dataset_revision, shots=shots,
        template=template, template_hash=template_hash, categories_hash=categories_hash,
        params=params, params_hash=params_hash, questions=questions, make_prompt=make_prompt, sample=sample,
    )


def build_run_manifest(model: str, setup: SimpleNamespace) -> dict:
    """Return the manifest of a model's run, which also gives its run id."""
    config = setup.config
    return build_manifest(
        experiment=config["experiment"],
        model=model,
        model_digest=get_model_digest(model),
        thinking=thinking_setting(model, setup.params),
        dataset=(config["dataset"], DATASET_VERSION, setup.dataset_revision),
        template=(config["template"], TEMPLATE_VERSION, setup.template_hash),
        categories=(config["categories"], CATEGORIES_VERSION, setup.categories_hash),
        params=(PARAMS_NAME, PARAMS_VERSION, setup.params_hash),
        shots=setup.shots,
        description=config["description"],
        # The settings the model ships with. Ours override some (temperature); the rest still apply.
        model_parameters=ollama.Client().show(model).parameters,
        # The stratified sample asked, if any. It isn't part of the run id, so a full run continues it.
        sample=setup.sample,
    )


def main(language: str) -> int:
    sys.stdout.reconfigure(line_buffering=True)
    setup = load_setup(language)
    config, params, template = setup.config, setup.params, setup.template
    questions, make_prompt = setup.questions, setup.make_prompt

    summaries = {}
    problems = {}
    if PARALLEL:
        # Free the GPU before the parallel servers start.
        unload_models()
    # MPS lets the servers' work run on the GPU at the same time; servers must start inside it.
    use_mps = PARALLEL and MPSContext.is_available()
    with MPSContext(gpu_id=0) if use_mps else contextlib.nullcontext():
        for position, model in enumerate(MODELS, start=1):
            print(f"\n=== {language.upper()}, model {position} of {len(MODELS)}: {model} ===")
            try:
                prepare_model(model, params)
                manifest = build_run_manifest(model, setup)
                if not PARALLEL:
                    summaries[model] = run_experiment(
                        manifest, questions, make_prompt, params, template, retry_failed=RETRY_FAILED
                    )
                    continue
                num_ctx = generation_options(params, manifest["thinking"])["num_ctx"]
                with ollama_servers(model, num_ctx, MAX_SERVERS, manifest["model_digest"], SPARE_SERVERS) as hosts:
                    summaries[model] = run_experiment(
                        manifest, questions, make_prompt, params, template, hosts=hosts, retry_failed=RETRY_FAILED
                    )
            except Exception as error:
                problems[model] = f"{type(error).__name__}: {error}"
                print(f"Moving on from {model}: {problems[model]}")

    print(f"\n=== Experiment {config['experiment']} ({language.upper()}) results ===")
    for model in MODELS:
        if model in summaries:
            summary = summaries[model]
            print(
                f"{model:<24} {summary['asked']} of {summary['total']} asked, "
                f"{summary['failed']} failed, {summary['invalid']} invalid, {summary['cut_off']} cut off, "
                f"accuracy {summary['accuracy']:.2%}"
            )
        else:
            print(f"{model:<24} NOT FINISHED: {problems[model]}")
    if problems:
        print("\nFix the problems above and run this again; finished work is kept.")
    return 1 if problems else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--en", action="store_true", help="run the English baseline instead of Turkish")
    args = parser.parse_args()
    try:
        sys.exit(main("en" if args.en else "tr"))
    except KeyboardInterrupt:
        print("\nStopped. Run this again to continue where each model stopped.")
        sys.exit(130)
