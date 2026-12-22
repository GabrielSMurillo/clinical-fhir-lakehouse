import json

import pytest

from evals.run import (
    HERE,
    MAX_RELEVANT,
    failures,
    load_questions,
    markdown_table,
    recall_at_k,
    reciprocal_rank,
)
from search import config

RESULTS = json.loads((HERE / "results.json").read_text())
THRESHOLDS = json.loads((HERE / "thresholds.json").read_text())


def test_metrics():
    relevant = frozenset({"a", "b"})
    assert recall_at_k(["x", "a", "y", "z", "w", "b"], relevant) == 0.5
    assert reciprocal_rank(["x", "a", "b"], relevant) == 0.5
    assert reciprocal_rank(["x", "y"], relevant) == 0.0


def test_questions_are_unique_and_answerable(lakehouse):
    questions = load_questions()
    assert len({question.text for question in questions}) == len(questions) == 40
    assert all(1 <= len(question.relevant) <= MAX_RELEVANT for question in questions)


def test_gate_passes_on_the_committed_results():
    assert failures(RESULTS["summary"], THRESHOLDS) == []


@pytest.mark.parametrize("mode", ["bm25", "dense", "hybrid"])
@pytest.mark.parametrize("metric", ["recall_at_5", "mrr_at_10"])
def test_gate_catches_a_drop_in_any_metric(mode, metric):
    summary = json.loads(json.dumps(RESULTS["summary"]))
    summary["all"][mode][metric] -= 0.1
    assert len(failures(summary, THRESHOLDS)) == 1


def test_readme_shows_the_committed_results():
    assert markdown_table(RESULTS["summary"]) in (config.ROOT / "README.md").read_text()
