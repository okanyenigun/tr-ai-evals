"""Building blocks for the MMLU-Pro-TR benchmark.

Prompts follow the official MMLU-Pro evaluation (TIGER-AI-Lab/MMLU-Pro), translated into Turkish: an
instruction naming the category, the category's 5 worked examples from the validation split, then the
test question. The model reasons step by step and ends with its answer, which is read with the
official patterns.

The same code runs the original English MMLU-Pro as a baseline. Both use MMLU-Pro's question ids, so the
two can be compared question by question.

Differences from the official scripts, chosen for this benchmark:
- The prompt goes to the model as one chat message with its chat template, as in the official API
  script. As there, there is no stop sequence: chat models often start by repeating "Question:".
- Models that support thinking think, as reasoning models do on the official leaderboard. Their
  thinking and answer share the token limit, so they get a larger one (thinking_num_predict) than
  models without thinking, whose loops would otherwise just run longer.
- The context is large enough for all 5 examples, so they are never dropped to make a prompt fit.
- A letter must not be followed by another letter or digit, so "Cevap: Adım adım" doesn't read as "A".
- The last-resort pattern (the last standalone letter) is used only on answers that finished, not on
  ones cut off mid-reasoning, where it picks whatever letter the reasoning mentioned last.
- An answer with no letter counts as invalid and wrong, not as a random guess.
"""

import hashlib
import json
import os
import platform
import random
import re
import subprocess
import time
from collections import defaultdict
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import httpx
import ollama
from datasets import load_dataset

HERE = Path(__file__).parent
EXPERIMENTS_DIR = HERE / "experiments"
LETTERS = "ABCDEFGHIJ"
METHOD = "mmlu_pro_cot_chat"
# The official prompt file ends in three line breaks, and the official script adds a fourth.
HEADER_END = "\n\n\n\n"
# The official last-resort pattern: the last standalone letter A-J in the answer.
LAST_LETTER = r"\b[A-J]\b(?!.*\b[A-J]\b)"
# The manifest fields that define a run. The same values always give the same run id.
RUN_ID_FIELDS = (
    "experiment",
    "method",
    "model",
    "model_digest",
    "thinking",
    "dataset",
    "template",
    "categories",
    "params",
    "shots",
)
# More failed requests in a row than this means something is broken.
MAX_CONSECUTIVE_FAILURES = 50
# Guessing scores about 10%, so scoring under this many questions in means something is broken.
MIN_ACCURACY = 0.05
MIN_ACCURACY_AFTER = 100
# Thinking can be long, so a single request may take many minutes on the largest models.
# Ollama stops a model that repeats itself with this error. It is the model's answer, cut off, not a failure.
REPEAT_LIMIT_ERROR = "token repeat limit reached"
# Ollama cuts a prompt that doesn't fit in num_ctx without an error. The prompt and the longest
# possible answer must fit, with this many tokens to spare.
CONTEXT_MARGIN = 64
REQUEST_TIMEOUT = 1800
BROKEN_REPLY_ATTEMPTS = 3
PROGRESS_EVERY = 100


def short_hash(value) -> str:
    """Return an 8-character sha256 of value's canonical JSON."""
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]


def drop_na_options(row: dict) -> dict:
    """Remove "N/A" filler options, as the official scripts do.

    They only ever come after the correct option, which is checked here, so the answer letter stays right.
    """
    options = [option for option in row["options"] if option != "N/A"]
    if row["answer_index"] >= len(options):
        raise ValueError(f"Question {row['question_id']}: removing N/A options would move its answer.")
    return {**row, "options": options}


def load_data(name: str, version: str) -> tuple[dict[str, list[dict]], str]:
    """Download the dataset pinned in data_versions/<name>_<version>.json; return ({split: rows}, revision).

    The revision is an immutable Hub commit, so it identifies the data the way a hash would.
    Each split's row count is checked against the version file, and "N/A" options are removed.
    """
    spec = json.loads(
        (HERE / "data_versions" / f"{name}_{version}.json").read_text(encoding="utf-8")
    )
    dataset = load_dataset(spec["repo"], spec.get("config"), revision=spec["revision"])
    data = {
        split: [drop_na_options(row) for row in dataset[split].to_list()]
        for split in spec["num_rows"]
    }
    for split, expected in spec["num_rows"].items():
        if len(data[split]) != expected:
            raise ValueError(f"The {split} split has {len(data[split])} rows, expected {expected}.")
    return data, spec["revision"]


def load_versioned(folder: str, name: str, version: str) -> tuple[dict, str]:
    """Load <folder>/<name>_<version>.json; return (content, 8-character hash).

    Used for templates/, categories/ and params/. Never edit a published version; add a new one.
    """
    content = json.loads((HERE / folder / f"{name}_{version}.json").read_text(encoding="utf-8"))
    return content, short_hash(content)


def select_shots(validation: list[dict], k: int = 5) -> dict[str, list[dict]]:
    """Return each category's first k validation questions, in dataset order, as the official scripts do."""
    shots = defaultdict(list)
    for row in validation:
        if len(shots[row["category"]]) < k:
            shots[row["category"]].append(row)
    return dict(sorted(shots.items()))


def order_questions(questions: list[dict], round_size: int = 50, seed: int = 0) -> list[dict]:
    """Order test questions so that a run stopped after any round has answered an even sample.

    Each category's questions are shuffled with a fixed seed. Round 1 is the first round_size of every
    category, round 2 the next round_size, and so on, until every question is in. Within a round each
    category's questions stay together, so Ollama can reuse the shared examples at the start of the prompt.
    """
    by_category = defaultdict(list)
    for question in questions:
        by_category[question["category"]].append(question)
    for category, rows in sorted(by_category.items()):
        random.Random(f"{seed}-{category}").shuffle(rows)
    ordered, start = [], 0
    while len(ordered) < len(questions):
        for category in sorted(by_category):
            ordered.extend(by_category[category][start : start + round_size])
        start += round_size
    return ordered


def question_block(template: dict, row: dict, with_answer: bool = True) -> str:
    """One question with its options, then its worked answer or the start of the model's answer."""
    block = f"{template['question']}\n{row['question']}\n{template['options']}\n"
    block += "".join(f"{letter}. {option}\n" for letter, option in zip(LETTERS, row["options"]))
    if with_answer:
        worked = row["cot_content"].replace(template["example_start"], template["answer_start"], 1)
        return block + worked + "\n\n"
    return block + template["answer_start"]


def build_prompt(template: dict, category_name: str, shots: list[dict], item: dict) -> str:
    """The official MMLU-Pro prompt for one test question: the instruction, the examples, then the question."""
    header = template["header"].format(subject=category_name) + HEADER_END
    examples = "".join(question_block(template, shot) for shot in shots)
    return header + examples + question_block(template, item, with_answer=False)


def get_model_digest(model: str, host: str | None = None) -> str:
    """Return the digest of an installed Ollama model, which identifies its exact weights."""
    name = model if ":" in model else f"{model}:latest"
    for installed in ollama.Client(host=host).list().models:
        if installed.model == name:
            return installed.digest
    raise ValueError(f"Model {name} is not installed in Ollama.")


def generation_options(params: dict, thinking: str) -> dict:
    """Return the Ollama options for a model: models that think get the thinking token limit and context."""
    if thinking == "on":
        return {
            "temperature": params["temperature"],
            "num_predict": params["thinking_num_predict"],
            "num_ctx": params["thinking_num_ctx"],
        }
    return {key: params[key] for key in ("temperature", "num_predict", "num_ctx")}


def thinking_setting(model: str, params: dict, host: str | None = None) -> str:
    """Return "on" or "off" for a model that supports thinking, or "not supported" for one that doesn't."""
    capabilities = ollama.Client(host=host).show(model).capabilities or []
    if "thinking" not in capabilities:
        return "not supported"
    return "on" if params["think"] else "off"


def environment(host: str | None = None) -> dict:
    """Return the software and hardware a run used: Ollama's version, Python, key packages and the GPU."""
    base = host or os.environ.get("OLLAMA_HOST") or "127.0.0.1:11434"
    base = base if "://" in base else f"http://{base}"
    try:
        ollama_version = httpx.get(f"{base}/api/version", timeout=5).json()["version"]
    except Exception:
        ollama_version = None
    try:
        gpu = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        gpu = None
    return {
        "ollama": ollama_version,
        "python": platform.python_version(),
        "packages": {package: metadata.version(package) for package in ("ollama", "datasets")},
        "gpu": gpu,
    }


def git_state() -> dict:
    """Return the current commit and whether the working tree has uncommitted changes."""
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=HERE, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        return {"commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain"))}
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {"commit": None, "dirty": None}


def build_manifest(
    experiment: int,
    model: str,
    model_digest: str | None,
    thinking: str,
    dataset: tuple[str, str, str],
    template: tuple[str, str, str],
    categories: tuple[str, str, str],
    params: tuple[str, str, str],
    shots: dict[str, list[dict]],
    **extra,
) -> dict:
    """Build a run manifest to save next to eval outputs.

    dataset: (name, version, revision). template, categories, params: (name, version, hash).
    The shots hash covers the example ids per category, in order.
    Pass anything else worth recording as keyword args, e.g. description.
    """
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "experiment": experiment,
        "method": METHOD,
        "model": model,
        "model_digest": model_digest,
        "thinking": thinking,
        "dataset": dict(zip(("name", "version", "revision"), dataset)),
        "template": dict(zip(("name", "version", "hash"), template)),
        "categories": dict(zip(("name", "version", "hash"), categories)),
        "params": dict(zip(("name", "version", "hash"), params)),
        "shots": {
            "per_category": len(next(iter(shots.values()))),
            "hash": short_hash({category: [row["question_id"] for row in rows] for category, rows in shots.items()}),
        },
        "git": git_state(),
        "environment": environment(),
        **extra,
    }


def generate_run_id(manifest: dict) -> str:
    """Return a run id such as gemma3-4b_1a2b3c4d: the model name plus a hash of the run's settings."""
    model = re.sub(r"[^A-Za-z0-9.]+", "-", manifest["model"])
    return f"{model}_{short_hash({field: manifest[field] for field in RUN_ID_FIELDS})}"


def ask_model(
    client: ollama.Client, model: str, prompt: str, params: dict, thinking: str, stop: list[str] | None = None
) -> dict:
    """Send the prompt as one chat message; return the answer, any thinking text and token counts.

    Thinking is set only on models that support it; the others don't accept the setting. The letter is
    read from the answer only, never from the thinking text. A loop that
    Ollama stops comes back as an empty answer with done_reason "repeat_limit".
    """
    options = generation_options(params, thinking)
    if stop:
        options["stop"] = stop
    # Rarely, Ollama sends back a broken reply: cut mid-word, with no done_reason or token counts.
    # That is Ollama's fault, not the model's, so the question is asked again.
    for _ in range(BROKEN_REPLY_ATTEMPTS):
        try:
            response = client.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                options=options,
                think=None if thinking == "not supported" else params["think"],
            )
        except ollama.ResponseError as error:
            if REPEAT_LIMIT_ERROR not in str(error):
                raise
            return {"response": None, "thinking": None, "prompt_tokens": None, "output_tokens": None, "done_reason": "repeat_limit"}
        if response.done_reason is not None:
            return {
                "response": response.message.content,
                "thinking": response.message.thinking or None,
                "prompt_tokens": response.prompt_eval_count,
                "output_tokens": response.eval_count,
                "done_reason": response.done_reason,
            }
    # Still broken: recorded as a failed request, which RETRY_FAILED can ask again later.
    raise RuntimeError(f"Ollama returned a broken reply (no done_reason) {BROKEN_REPLY_ATTEMPTS} times")


def parse_answer(
    response: str | None, patterns: list[str], finished: bool = True
) -> tuple[str | None, str | None]:
    """Read the answer letter with the official patterns, in order; return (letter, which pattern matched).

    Bold markers are removed first, as the official API script does. The method is "answer" for the
    first pattern ("the answer is (X)"), "label" for the second ("Answer: X") and "last_letter" for the
    last standalone letter A-J, which is tried only when the answer finished. (None, None) means no
    letter was found.
    """
    text = (response or "").replace("**", "")
    for method, pattern in zip(("answer", "label"), patterns):
        match = re.search(pattern, text)
        if match:
            return match.group(1), method
    if not finished:
        return None, None
    match = re.search(LAST_LETTER, text, re.DOTALL)
    if match:
        return match.group(0), "last_letter"
    return None, None


def read_answers(path: Path) -> dict[int, dict]:
    """Return the latest saved record for each question id in an answers.jsonl file."""
    if not path.exists():
        return {}
    data = path.read_bytes()
    complete = data.rfind(b"\n") + 1
    if complete < len(data):
        # A crash can leave a half-written last line. Drop it so the next append starts clean.
        os.truncate(path, complete)
    lines = data[:complete].decode("utf-8").split("\n")[:-1]
    return {record["question_id"]: record for record in map(json.loads, lines)}


def summarize_answers(records: dict[int, dict], question_ids: list[int]) -> dict:
    """Count a run's results for the given questions. Failed requests and invalid answers count as wrong.

    Answers to other questions in the same run, such as a larger sample asked earlier, are left out.
    """
    total = len(question_ids)
    asked = [records[question_id] for question_id in question_ids if question_id in records]
    correct = sum(record["prediction"] == record["correct_answer"] for record in asked)
    answered = [record for record in asked if record["error"] is None]
    return {
        "total": total,
        "asked": len(asked),
        "failed": len(asked) - len(answered),
        "invalid": sum(record["prediction"] is None for record in answered),
        "cut_off": sum(record["done_reason"] in ("length", "repeat_limit") for record in answered),
        "last_letter": sum(record["extraction"] == "last_letter" for record in answered),
        "not_asked": total - len(asked),
        "correct": correct,
        "accuracy": correct / len(asked) if asked else 0.0,
    }


def run_experiment(
    manifest: dict,
    questions: list[dict],
    make_prompt,
    params: dict,
    template: dict,
    host: str | None = None,
    retry_failed: bool = False,
) -> dict:
    """Ask every question, saving each answer as it arrives; a re-run continues where this one stopped.

    Questions are asked in the order given; use order_questions so a stopped run is an even sample.
    make_prompt turns a question row into its prompt. Results go to
    experiments/experiment_<number>/<run id>/: manifest.json and answers.jsonl, with one line per
    attempt. The same settings give the same run id, so they continue the same run; different
    settings start a new one.

    A failed request (an error, such as Ollama being down) keeps its failure and counts as wrong;
    pass retry_failed=True to ask it again. An invalid answer is the model's answer and is never
    asked again.
    """
    run_id = generate_run_id(manifest)
    folder = EXPERIMENTS_DIR / f"experiment_{manifest['experiment']}" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / "manifest.json"
    if manifest_path.exists():
        saved = json.loads(manifest_path.read_text(encoding="utf-8"))
        if saved.get("environment") != manifest["environment"]:
            print(
                f"Note: this run started with {saved.get('environment')} and continues with "
                f"{manifest['environment']}. Record this if the results are published."
            )
    else:
        temporary = manifest_path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps({**manifest, "run_id": run_id}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(manifest_path)
    answers_path = folder / "answers.jsonl"
    records = read_answers(answers_path)
    question_ids = [question["question_id"] for question in questions]

    not_asked = [question for question in questions if question["question_id"] not in records]
    failed = [
        question
        for question in questions
        if question["question_id"] in records and records[question["question_id"]]["error"] is not None
    ]
    # Replies Ollama broke (no done_reason and no error), saved before such replies were asked again.
    broken = [
        question
        for question in questions
        if question["question_id"] in records
        and records[question["question_id"]]["error"] is None
        and records[question["question_id"]]["done_reason"] is None
    ]
    to_retry = broken + (failed if retry_failed else [])
    print(
        f"Experiment {manifest['experiment']}, run {run_id}: "
        f"{len(questions) - len(not_asked) - len(failed) - len(broken)} done, "
        f"{len(not_asked)} not asked, {len(failed)} failed" + (" and will be retried" if retry_failed else "")
        + (f", {len(broken)} broken by Ollama and will be asked again." if broken else ".")
    )

    client = ollama.Client(host=host, timeout=REQUEST_TIMEOUT)
    options = generation_options(params, manifest["thinking"])
    consecutive_failures = 0
    empty_reply = {"response": None, "thinking": None, "prompt_tokens": None, "output_tokens": None, "done_reason": None}
    with open(answers_path, "a", encoding="utf-8") as answers_file:
        for position, question in enumerate(not_asked + to_retry):
            started = time.perf_counter()
            try:
                reply = ask_model(
                    client, manifest["model"], make_prompt(question), params, manifest["thinking"], template.get("stop")
                )
                error = None
            except Exception as exception:
                reply = empty_reply
                error = f"{type(exception).__name__}: {exception}"[:500]
            if (
                reply["prompt_tokens"] is not None
                and reply["prompt_tokens"] + options["num_predict"] > options["num_ctx"] - CONTEXT_MARGIN
            ):
                raise RuntimeError(
                    f"Question {question['question_id']} has a {reply['prompt_tokens']}-token prompt, so it and a "
                    f"{options['num_predict']}-token answer don't fit in {options['num_ctx']} tokens of context. "
                    "Add a params version with a larger num_ctx."
                )
            prediction, extraction = parse_answer(
                reply["response"], template["answer_patterns"], finished=reply["done_reason"] == "stop"
            )
            record = {
                "question_id": question["question_id"],
                "category": question["category"],
                "response": reply["response"],
                "thinking": reply["thinking"],
                "prediction": prediction,
                "extraction": extraction,
                "correct_answer": question["answer"],
                "options": len(question["options"]),
                "prompt_tokens": reply["prompt_tokens"],
                "output_tokens": reply["output_tokens"],
                "done_reason": reply["done_reason"],
                "error": error,
                "seconds": round(time.perf_counter() - started, 3),
            }
            answers_file.write(json.dumps(record, ensure_ascii=False) + "\n")
            answers_file.flush()
            records[question["question_id"]] = record

            summary = summarize_answers(records, question_ids)
            if (position + 1) % PROGRESS_EVERY == 0:
                print(
                    f"{summary['asked']} / {len(questions)} questions, accuracy {summary['accuracy']:.2%}, "
                    f"{summary['invalid']} invalid, {summary['cut_off']} cut off"
                )

            consecutive_failures = consecutive_failures + 1 if error else 0
            if position < len(not_asked):
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    raise RuntimeError(
                        f"Stopped after {consecutive_failures} failures in a row. Last error: {error}. "
                        "Fix the problem, then run again with retry_failed=True to ask the failed questions again."
                    )
                if summary["asked"] == MIN_ACCURACY_AFTER and summary["accuracy"] < MIN_ACCURACY:
                    raise RuntimeError(
                        f"Accuracy is {summary['accuracy']:.2%} after {summary['asked']} questions, which suggests "
                        "something is broken. Saved answers are kept; running again continues past this check."
                    )

    summary = {"run_id": run_id, **summarize_answers(records, question_ids)}
    print(f"Finished: {summary}")
    return summary


def load_experiment(experiment: int) -> dict[str, tuple[dict, list[dict]]]:
    """Return {run id: (manifest, latest record for each question)} for every run in an experiment."""
    runs = {}
    for manifest_path in sorted((EXPERIMENTS_DIR / f"experiment_{experiment}").glob("*/manifest.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        runs[manifest["run_id"]] = (
            manifest,
            list(read_answers(manifest_path.parent / "answers.jsonl").values()),
        )
    return runs
