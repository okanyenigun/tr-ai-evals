"""Run every model through MMLU-Pro-TR (experiment 1), or the original English MMLU-Pro (experiment 2).

Usage:
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/run_all_models.py         # Turkish
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/run_all_models.py --en    # English baseline

Both languages use the same models, generation settings, example questions and question ids, so they
can be compared question by question. It is safe to stop this and run it again: each model continues
where it stopped.
"""

import argparse
import sys

import ollama

from tr_ai_evals.benchmarks.mmlu_pro_tr.funcs import (
    build_manifest,
    build_prompt,
    generation_options,
    get_model_digest,
    load_data,
    load_versioned,
    order_questions,
    run_experiment,
    select_shots,
    thinking_setting,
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

MODELS = [
    "qwen2.5:3b",
    "gemma2:2b",
    "gemma3:4b",
    "qwen2.5:7b",
    "mistral-small3.2:latest",
    "ministral-3:14b",
]
# Models with thinking are left out for now: in a 20-per-category check they would have needed about
# 1 day (gemma4:e4b), 1.7 days (qwen3.8:27b), 5 days (qwen3.5:2b) and 13 days (gemma4:12b) per
# language, mostly because qwen3.5:2b and gemma4:12b often think in loops until the token limit.
# Their check runs are kept; add a model back to MODELS to continue it.
THINKING_MODELS = [
    "qwen3.5:2b",
    "qwen3.8:27b",
    "gemma4:12b-it-q8_0",
    "gemma4:e4b",
]
# None asks all 12,032 questions. A number, such as 100, asks that many per category: an even sample
# that a later run with None extends without asking anything twice.
QUESTIONS_PER_CATEGORY = None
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
    # An empty prompt only loads the model, so a broken one fails here and not on every question.
    # Loading it with the run's context length avoids a reload on the first question.
    num_ctx = generation_options(params, thinking_setting(model, params))["num_ctx"]
    client.generate(model=model, prompt="", options={"num_ctx": num_ctx})


def main(language: str) -> int:
    sys.stdout.reconfigure(line_buffering=True)
    config = LANGUAGES[language]

    data, dataset_revision = load_data(name=config["dataset"], version=DATASET_VERSION)
    shots = select_shots(data["validation"])
    template, template_hash = load_versioned("templates", config["template"], TEMPLATE_VERSION)
    category_names, categories_hash = load_versioned("categories", config["categories"], CATEGORIES_VERSION)
    params, params_hash = load_versioned("params", PARAMS_NAME, PARAMS_VERSION)

    questions = order_questions(data["test"])
    if QUESTIONS_PER_CATEGORY is not None:
        taken = {}
        sample = []
        for question in questions:
            if taken.get(question["category"], 0) < QUESTIONS_PER_CATEGORY:
                taken[question["category"]] = taken.get(question["category"], 0) + 1
                sample.append(question)
        questions = sample

    def make_prompt(question: dict) -> str:
        category = question["category"]
        return build_prompt(template, category_names[category], shots[category], question)

    summaries = {}
    problems = {}
    for position, model in enumerate(MODELS, start=1):
        print(f"\n=== {language.upper()}, model {position} of {len(MODELS)}: {model} ===")
        try:
            prepare_model(model, params)
            manifest = build_manifest(
                experiment=config["experiment"],
                model=model,
                model_digest=get_model_digest(model),
                thinking=thinking_setting(model, params),
                dataset=(config["dataset"], DATASET_VERSION, dataset_revision),
                template=(config["template"], TEMPLATE_VERSION, template_hash),
                categories=(config["categories"], CATEGORIES_VERSION, categories_hash),
                params=(PARAMS_NAME, PARAMS_VERSION, params_hash),
                shots=shots,
                description=config["description"],
                # The settings the model ships with. Ours override some (temperature); the rest still apply.
                model_parameters=ollama.Client().show(model).parameters,
            )
            summaries[model] = run_experiment(
                manifest, questions, make_prompt, params, template, retry_failed=RETRY_FAILED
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
