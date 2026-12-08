"""Check how closely a stratified sample's scores match the full benchmark, using the runs already finished.

Usage:
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/check_sample.py
    uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/check_sample.py --fraction 0.1 --seeds 1000

For every model with a full run in both languages, scores the sample the benchmark would ask
(stratified_sample with SAMPLE_SEED) and the full set, and prints both. Then draws the sample again
with --seeds other seeds and reports how far sample accuracy typically lands from full accuracy, so
the chosen sample can be judged against chance. Nothing is asked: it only reads saved answers.
"""

import argparse
import json
import statistics
import sys
from collections import Counter

from tr_ai_evals.benchmarks.mmlu_pro_tr.funcs import EXPERIMENTS_DIR, read_answers, stratified_sample, stratum
from tr_ai_evals.benchmarks.mmlu_pro_tr.run_all_models import LANGUAGES, SAMPLE_SEED, load_setup


def finished_runs(questions: list[dict]) -> dict[tuple[str, str], dict[int, dict]]:
    """Return {(language, model): answers by question id} for runs that answered every question."""
    ids = {question["question_id"] for question in questions}
    runs = {}
    for language, config in LANGUAGES.items():
        for answers_path in sorted((EXPERIMENTS_DIR / f"experiment_{config['experiment']}").glob("*/answers.jsonl")):
            records = read_answers(answers_path)
            if ids <= records.keys():
                model = json.loads((answers_path.parent / "manifest.json").read_text(encoding="utf-8"))["model"]
                runs[(language, model)] = records
    return runs


def scores(records: dict[int, dict], ids: list[int]) -> dict[str, float]:
    """Accuracy, valid-answer rate, accuracy among valid answers and cut-off rate over the given questions."""
    answers = [records[question_id] for question_id in ids]
    correct = sum(answer["prediction"] == answer["correct_answer"] for answer in answers)
    valid = sum(answer["prediction"] is not None for answer in answers)
    cut_off = sum(answer["done_reason"] in ("length", "repeat_limit") for answer in answers)
    return {
        "accuracy": correct / len(ids),
        "valid": valid / len(ids),
        "accuracy_valid": correct / valid if valid else 0.0,
        "cut_off": cut_off / len(ids),
    }


def ranking(runs: dict, language: str, ids: list[int]) -> list[str]:
    models = [model for lang, model in runs if lang == language]
    return sorted(models, key=lambda model: -scores(runs[(language, model)], ids)["accuracy"])


def main(fraction: float, seeds: int) -> int:
    questions = load_setup("tr", None, None).questions
    english_ids = [question["question_id"] for question in stratified_sample(load_setup("en", None, None).questions, fraction, SAMPLE_SEED)]
    sample = stratified_sample(questions, fraction, SAMPLE_SEED)
    full_ids = [question["question_id"] for question in questions]
    sample_ids = [question["question_id"] for question in sample]
    if sorted(english_ids) != sorted(sample_ids):
        raise RuntimeError("The Turkish and English samples have different questions.")
    print(f"Sample: {len(sample_ids)} of {len(full_ids)} questions ({len(sample_ids) / len(full_ids):.2%}), seed {SAMPLE_SEED}")

    print("\nShare of questions by category and source, full set → sample:")
    for name, key in (("category", lambda q: q["category"]), ("source", lambda q: stratum(q)[1])):
        full, part = Counter(map(key, questions)), Counter(map(key, sample))
        print(f"  by {name}: " + ", ".join(
            f"{group} {full[group] / len(questions):.1%}→{part[group] / len(sample):.1%} ({part[group]})" for group in sorted(full)
        ))

    runs = finished_runs(questions)
    models = sorted({model for _, model in runs}, key=lambda model: -scores(runs[("tr", model)], full_ids)["accuracy"])
    print(f"\n{'Model':<24} {'Lang':<4} {'Accuracy full → sample':>24} {'Diff':>7} {'Valid full → sample':>21} {'Cut off full → sample':>23}")
    for language in LANGUAGES:
        for model in models:
            if (language, model) not in runs:
                continue
            full, part = scores(runs[(language, model)], full_ids), scores(runs[(language, model)], sample_ids)
            print(
                f"{model:<24} {language.upper():<4} {full['accuracy']:>11.2%} → {part['accuracy']:>7.2%} "
                f"{100 * (part['accuracy'] - full['accuracy']):>+7.2f} {full['valid']:>10.2%} → {part['valid']:>7.2%} "
                f"{full['cut_off']:>11.2%} → {part['cut_off']:>7.2%}"
            )

    print(f"\n{'Model':<24} {'Turkish–English gap, full → sample (points)':>46}")
    for model in models:
        if ("en", model) in runs:
            gap = {
                name: 100 * (scores(runs[("tr", model)], ids)["accuracy"] - scores(runs[("en", model)], ids)["accuracy"])
                for name, ids in (("full", full_ids), ("sample", sample_ids))
            }
            print(f"{model:<24} {gap['full']:>+30.2f} → {gap['sample']:+.2f} ({gap['sample'] - gap['full']:+.2f})")

    for language in LANGUAGES:
        same = ranking(runs, language, full_ids) == ranking(runs, language, sample_ids)
        print(f"\n{language.upper()} ranking, full: {ranking(runs, language, full_ids)}")
        print(f"{language.upper()} ranking, sample: {'the same' if same else ranking(runs, language, sample_ids)}")

    # The same sampling with other seeds shows how far a sample usually lands from the full score.
    correct = {
        key: {question_id: record["prediction"] == record["correct_answer"] for question_id, record in records.items()}
        for key, records in runs.items()
    }
    full_accuracy = {key: sum(values[i] for i in full_ids) / len(full_ids) for key, values in correct.items()}
    differences = {key: [] for key in runs}
    gap_differences = {model: [] for model in models if ("en", model) in runs}
    same_ranking = Counter()
    for seed in range(1, seeds + 1):
        ids = [question["question_id"] for question in stratified_sample(questions, fraction, seed)]
        accuracy = {key: sum(values[i] for i in ids) / len(ids) for key, values in correct.items()}
        for key in runs:
            differences[key].append(100 * (accuracy[key] - full_accuracy[key]))
        for model, values in gap_differences.items():
            sample_gap = accuracy[("tr", model)] - accuracy[("en", model)]
            full_gap = full_accuracy[("tr", model)] - full_accuracy[("en", model)]
            values.append(100 * (sample_gap - full_gap))
        for language in LANGUAGES:
            order = sorted((model for lang, model in runs if lang == language), key=lambda model: -accuracy[(language, model)])
            full_order = sorted((model for lang, model in runs if lang == language), key=lambda model: -full_accuracy[(language, model)])
            same_ranking[language] += order == full_order

    def spread(values: list[float]) -> str:
        absolute = sorted(abs(value) for value in values)
        return (
            f"typical {statistics.median(absolute):.2f}, 95% within {absolute[int(0.95 * len(absolute)) - 1]:.2f}, "
            f"largest {absolute[-1]:.2f}"
        )

    print(f"\nAcross {seeds} other seeds, sample accuracy − full accuracy (points):")
    for language in LANGUAGES:
        for model in models:
            if (language, model) in differences:
                print(f"  {model:<24} {language.upper():<3} {spread(differences[(language, model)])}")
    print("Turkish–English gap, sample − full (points):")
    for model, values in gap_differences.items():
        print(f"  {model:<24}     {spread(values)}")
    for language in LANGUAGES:
        print(f"{language.upper()} ranking the same as the full set's: {same_ranking[language]} of {seeds} seeds")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fraction", type=float, default=0.1, help="share of questions to sample (default: 0.1)")
    parser.add_argument("--seeds", type=int, default=1000, help="other seeds to compare against (default: 1000)")
    args = parser.parse_args()
    sys.exit(main(args.fraction, args.seeds))
