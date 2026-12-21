"""Export aggregate results for the reported Turkish HLE runs to the Space's data folder.

Usage: uv run python -m tr_ai_evals.benchmarks.hle.export_space_data

Only counts and rates are written: no question text, as the HLE authors ask.
"""

from collections import Counter
import json

from tr_ai_evals.benchmarks.hle import funcs


EXPERIMENT = 4
QUESTIONS = 2500
JUDGE_ID = "81c030e2"
# Model name shown in the Space -> reported run.
RUNS = {
    "Muse Glimmer 30B": "vllm-muse-glimmer-30b-nvfp4_9aa10b21",
    "Qwen3.8 27B": "vllm-qwen3.8-27b-nvfp4_fc6b13d0",
    "Ornith 1.5 35B": "vllm-ornith-1.5-35b-nvfp4_d8d97f3a",
}
# The Turkish category labels saved with each answer -> the Space's category keys.
CATEGORY_KEYS = {
    "Matematik": "math",
    "Biyoloji/Tıp": "biology/medicine",
    "Bilgisayar Bilimi/Yapay Zekâ": "computer science/ai",
    "Diğer": "other",
    "Fizik": "physics",
    "Beşerî Bilimler/Sosyal Bilimler": "humanities/social science",
    "Kimya": "chemistry",
    "Mühendislik": "engineering",
}
OUTPUT = funcs.HERE.parents[3] / "data" / "hle"


def main() -> None:
    overall, correct_by_category, category_by_id = [], {}, None
    for model, run_id in RUNS.items():
        folder = funcs.EXPERIMENTS_DIR / f"experiment_{EXPERIMENT}" / run_id
        answers = funcs.read_jsonl(folder / "answers.jsonl")
        judged = funcs.read_jsonl(folder / f"judged_{JUDGE_ID}.jsonl")
        if len(answers) != QUESTIONS or not set(judged) <= set(answers):
            raise ValueError(f"{run_id} is not a complete run.")
        categories = {record_id: CATEGORY_KEYS[a["category"]] for record_id, a in answers.items()}
        if category_by_id is None:
            category_by_id = categories
        if categories != category_by_id:
            raise ValueError(f"Question categories differ for run {run_id}.")

        metrics = funcs.compute_metrics(list(judged.values()), n=QUESTIONS)
        correct = [record_id for record_id, j in judged.items() if j["correct"] == "yes"]
        cut_off = sum(a["stop_reason"] == "length" for a in answers.values())
        overall.append({
            "Experiment": EXPERIMENT,
            "Language": "TR",
            "Model": model,
            "Quantization": "NVFP4",
            "Questions": QUESTIONS,
            "Correct": len(correct),
            "Incorrect": QUESTIONS - len(correct),
            # Answers with no reply are never judged and count as wrong.
            "Invalid / missing": QUESTIONS - len(judged),
            "Accuracy": len(correct) / QUESTIONS,
            "Valid-answer rate": len(judged) / QUESTIONS,
            "Accuracy among valid predictions": len(correct) / len(judged),
            "Cut-off rate": cut_off / QUESTIONS,
            "Calibration error": round(float(metrics["calibration_error"])) / 100,
        })
        correct_by_category[f"Exp {EXPERIMENT} (TR): {model}"] = Counter(categories[i] for i in correct)

    overall.sort(key=lambda row: (-row["Accuracy"], row["Model"]))
    counts = Counter(category_by_id.values())
    category_rows = [
        {
            "Course": category,
            "Questions": count,
            **{column: correct[category] / count for column, correct in correct_by_category.items()},
        }
        for category, count in counts.most_common()
    ]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("overall_comparison.json", overall), ("course_accuracy_comparison.json", category_rows)):
        (OUTPUT / name).write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(overall)} runs and {len(category_rows)} categories to {OUTPUT}.")


if __name__ == "__main__":
    main()
