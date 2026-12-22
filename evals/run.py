"""Measure retrieval quality per mode and fail when it drops below the thresholds."""

import argparse
import json
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import duckdb

from search import config
from search.retrieval import Mode, Retriever

HERE = Path(__file__).parent
MAX_RELEVANT = 5  # With more than k relevant documents, recall@k could never reach 1.
RECALL_K = 5
MRR_K = 10


@dataclass(frozen=True)
class Question:
    kind: str
    text: str
    relevant: frozenset[str]


def load_questions(lakehouse_db: Path = config.LAKEHOUSE_DB) -> list[Question]:
    entries = tomllib.loads((HERE / "questions.toml").read_text())["questions"]
    questions = []
    with duckdb.connect(":memory:") as db:
        db.execute(f"attach '{lakehouse_db}' as lakehouse (read_only)")
        db.execute(
            "create view encounters as select *, list_append(conditions, reason) as topics, "
            "lower(array_to_string(medications, ';')) as drugs "
            "from lakehouse.gold.gold_encounter_summary"
        )
        for entry in entries:
            rows = db.execute(
                f"select encounter_id from encounters where {entry['relevant']}"
            ).fetchall()
            if not 1 <= len(rows) <= MAX_RELEVANT:
                raise ValueError(f"{entry['text']!r} has {len(rows)} relevant encounters")
            questions.append(
                Question(entry["kind"], entry["text"], frozenset(row[0] for row in rows))
            )
    return questions


def recall_at_k(ranked: list[str], relevant: frozenset[str], k: int = RECALL_K) -> float:
    return len(relevant.intersection(ranked[:k])) / len(relevant)


def reciprocal_rank(ranked: list[str], relevant: frozenset[str], k: int = MRR_K) -> float:
    return next((1 / n for n, item in enumerate(ranked[:k], start=1) if item in relevant), 0.0)


def evaluate(questions: list[Question], retriever: Retriever) -> dict:
    details = []
    for question in questions:
        row = {"kind": question.kind, "question": question.text, "relevant": len(question.relevant)}
        for mode in Mode:
            hits = retriever.search(question.text, limit=MRR_K, mode=mode)
            ranked = [hit.encounter_id for hit in hits]
            row[mode.value] = {
                "recall_at_5": round(recall_at_k(ranked, question.relevant), 4),
                "mrr_at_10": round(reciprocal_rank(ranked, question.relevant), 4),
            }
        details.append(row)

    def average(rows: list[dict], mode: Mode) -> dict[str, float]:
        return {
            metric: round(sum(row[mode.value][metric] for row in rows) / len(rows), 3)
            for metric in ("recall_at_5", "mrr_at_10")
        }

    groups = {"all": details}
    for row in details:
        groups.setdefault(row["kind"], []).append(row)
    summary = {
        name: {"questions": len(rows), **{mode.value: average(rows, mode) for mode in Mode}}
        for name, rows in groups.items()
    }
    return {"summary": summary, "details": details}


def failures(summary: dict, thresholds: dict) -> list[str]:
    return [
        f"{mode} {metric} is {summary['all'][mode][metric]:.3f}, below {minimum:.3f}"
        for mode, metrics in thresholds.items()
        for metric, minimum in metrics.items()
        if summary["all"][mode][metric] < minimum
    ]


def markdown_table(summary: dict) -> str:
    lines = [
        "| Questions | BM25 | Dense | Hybrid |",
        "|---|---|---|---|",
    ]
    for name, group in summary.items():
        cells = " | ".join(
            f"{group[mode.value]['recall_at_5']:.3f} / {group[mode.value]['mrr_at_10']:.3f}"
            for mode in Mode
        )
        lines.append(f"| {name} ({group['questions']}) | {cells} |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=config.ROOT / "build" / "eval.json")
    args = parser.parse_args()

    retriever = Retriever()
    report = evaluate(load_questions(), retriever)
    retriever.close()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")

    print(f"recall@{RECALL_K} / MRR@{MRR_K}\n\n{markdown_table(report['summary'])}\n")
    thresholds = json.loads((HERE / "thresholds.json").read_text())
    problems = failures(report["summary"], thresholds)
    for problem in problems:
        print(f"FAIL: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
