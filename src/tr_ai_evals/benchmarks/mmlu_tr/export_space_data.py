"""Write the result tables the Hugging Face Space reads, from the saved MMLU-TR runs.

Usage: uv run src/tr_ai_evals/benchmarks/mmlu_tr/export_space_data.py

Writes overall_comparison.json and course_accuracy_comparison.json to data/mmlu_tr/ at the repository
root, with the Turkish runs (experiment 1) and the English baseline (experiment 2). The second table
has one row per subject. Invalid answers count as incorrect, as in the benchmark report.
"""

import json
from pathlib import Path

from tr_ai_evals.benchmarks.mmlu_tr.funcs import load_experiment

EXPERIMENTS = {1: "TR", 2: "EN"}
QUESTIONS = 14042
OUTPUT_DIR = Path(__file__).resolve().parents[4] / "data" / "mmlu_tr"


def is_correct(record: dict) -> bool:
    return record["prediction"] == record["correct_answer"]


def main() -> None:
    runs = []
    for experiment, language in EXPERIMENTS.items():
        for manifest, records in load_experiment(experiment).values():
            if len(records) < QUESTIONS:
                print(f"Skipping {manifest['model']} ({language}): {len(records)} of {QUESTIONS} questions.")
                continue
            by_id = {record["question_id"]: record for record in records}
            total = len(by_id)
            correct = sum(map(is_correct, by_id.values()))
            valid = sum(record["prediction"] is not None for record in by_id.values())
            row = {
                "Experiment": experiment,
                "Language": language,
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

    subject_of = {question_id: record["subject"] for question_id, record in runs[0][1].items()}
    subject_rows = []
    for subject in sorted(set(subject_of.values())):
        ids = [question_id for question_id, label in subject_of.items() if label == subject]
        subject_row = {"Course": subject, "Questions": len(ids)}
        for row, by_id in runs:
            column = f"Exp {row['Experiment']} ({row['Language']}): {row['Model']}"
            subject_row[column] = sum(is_correct(by_id[question_id]) for question_id in ids) / len(ids)
        subject_rows.append(subject_row)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in (
        ("overall_comparison.json", [row for row, _ in runs]),
        ("course_accuracy_comparison.json", subject_rows),
    ):
        (OUTPUT_DIR / name).write_text(
            json.dumps(table, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Wrote {len(runs)} runs and {len(subject_rows)} subjects to {OUTPUT_DIR}.")


if __name__ == "__main__":
    main()
