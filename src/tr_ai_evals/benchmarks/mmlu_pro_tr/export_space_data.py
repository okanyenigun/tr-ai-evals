"""Write the result tables the Hugging Face Space reads, from the saved MMLU-Pro-TR runs.

Usage: uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/export_space_data.py

Writes two benchmarks to the repository root's data/ folder, each with overall_comparison.json
and course_accuracy_comparison.json (one row per category):

- data/mmlu_pro_tr/: every model on the 10% stratified sample (1,203 questions), so all models
  are compared on the same questions
- data/mmlu_pro_tr_full/: the models that answered all 12,032 questions

Turkish runs are experiment 1 and the English baseline experiment 2. Invalid answers count as
incorrect, as in the benchmark report. Runs that don't cover a table's questions are left out.
"""

import json
from pathlib import Path

from tr_ai_evals.benchmarks.mmlu_pro_tr.funcs import load_experiment
from tr_ai_evals.benchmarks.mmlu_pro_tr.run_all_models import LANGUAGES, SAMPLE_SEED, load_setup

DATA_DIR = Path(__file__).resolve().parents[4] / "data"
# The second round's sample; run_all_models.py may later be set to ask all questions.
SAMPLE = 0.1


def is_correct(record: dict) -> bool:
    return record["prediction"] == record["correct_answer"]


def tables(question_ids: list[int], category_of: dict[int, str]) -> tuple[list[dict], list[dict]]:
    """Return the overall and by-category tables for the runs that answered all the given questions."""
    runs = []
    for language, config in LANGUAGES.items():
        for manifest, records in load_experiment(config["experiment"]).values():
            by_id = {record["question_id"]: record for record in records}
            if not set(question_ids) <= by_id.keys():
                continue
            answers = [by_id[question_id] for question_id in question_ids]
            total = len(answers)
            correct = sum(map(is_correct, answers))
            valid = sum(record["prediction"] is not None for record in answers)
            row = {
                "Experiment": config["experiment"],
                "Language": language.upper(),
                "Model": manifest["model"],
                "Questions": total,
                "Correct": correct,
                "Incorrect": total - correct,
                "Invalid / missing": total - valid,
                "Accuracy": correct / total,
                "Valid-answer rate": valid / total,
                "Accuracy among valid predictions": correct / valid if valid else 0.0,
            }
            runs.append((row, by_id))
    runs.sort(key=lambda run: (run[0]["Experiment"], -run[0]["Accuracy"]))

    category_rows = []
    for category in sorted(set(category_of.values())):
        ids = [question_id for question_id in question_ids if category_of[question_id] == category]
        category_row = {"Course": category, "Questions": len(ids)}
        for row, by_id in runs:
            column = f"Exp {row['Experiment']} ({row['Language']}): {row['Model']}"
            category_row[column] = sum(is_correct(by_id[question_id]) for question_id in ids) / len(ids)
        category_rows.append(category_row)
    return [row for row, _ in runs], category_rows


def write(directory: str, overall: list[dict], categories: list[dict]) -> None:
    output = DATA_DIR / directory
    output.mkdir(parents=True, exist_ok=True)
    for name, table in (("overall_comparison.json", overall), ("course_accuracy_comparison.json", categories)):
        (output / name).write_text(json.dumps(table, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(overall)} runs and {len(categories)} categories to {output}.")


def main() -> None:
    questions = load_setup("tr", None, None).questions
    category_of = {question["question_id"]: question["category"] for question in questions}
    sample = load_setup("tr", None, SAMPLE).questions
    print(f"Sample: {len(sample)} questions, seed {SAMPLE_SEED}.")
    write("mmlu_pro_tr", *tables([question["question_id"] for question in sample], category_of))
    write("mmlu_pro_tr_full", *tables([question["question_id"] for question in questions], category_of))


if __name__ == "__main__":
    main()
