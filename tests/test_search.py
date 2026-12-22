import pytest
from fastapi.testclient import TestClient

from search import config
from search.api import app
from search.retrieval import Mode, Retriever, reciprocal_rank_fusion


@pytest.fixture(scope="module")
def client():
    if not config.SEARCH_DB.exists():
        pytest.fail("Search index not found. Run `make build index` first.")
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def retriever(client):
    return app.state.retriever


def test_rrf_rewards_agreement_between_rankers():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["b", "d", "a"]], k=60)
    assert [item for item, _ in fused] == ["b", "a", "d", "c"]
    assert fused[0][1] == pytest.approx(1 / 62 + 1 / 61)


def test_rrf_breaks_ties_by_id():
    assert [item for item, _ in reciprocal_rank_fusion([["b"], ["a"]])] == ["a", "b"]


def test_index_has_every_encounter(retriever, lakehouse):
    expected = lakehouse.execute("select count(*) from gold.gold_encounter_summary").fetchone()
    assert retriever._connection.execute("select count(*) from documents").fetchone() == expected


def test_bm25_matches_numbers(retriever):
    hits = retriever.search("2009", mode=Mode.BM25)
    assert hits
    assert all("2009" in hit.summary_text for hit in hits)


def test_bm25_returns_nothing_for_unknown_words(retriever):
    assert retriever.search("zzzxqy", mode=Mode.BM25) == []


@pytest.mark.parametrize("mode", list(Mode))
def test_every_mode_finds_an_exact_condition(client, mode):
    body = {"query": "childhood asthma", "limit": 5, "mode": mode}
    response = client.post("/search", json=body)
    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 5
    assert any("asthma" in result["summary_text"].lower() for result in results)
    scores = [result["score"] for result in results]
    assert scores == sorted(scores, reverse=True)


def test_hybrid_is_the_default_and_reports_ranks(client):
    payload = client.post("/search", json={"query": "opioid pain treatment"}).json()
    assert payload["mode"] == "hybrid"
    assert all(result["ranks"] for result in payload["results"])


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"query": "   "},
        {"query": "x" * 301},
        {"query": "asthma", "limit": 0},
        {"query": "asthma", "limit": 21},
        {"query": "asthma", "mode": "magic"},
    ],
)
def test_invalid_requests_are_rejected(client, body):
    assert client.post("/search", json=body).status_code == 422


def test_query_is_data_not_sql(client):
    query = "'); drop table documents; --"
    assert client.post("/search", json={"query": query}).status_code == 200
    assert client.post("/search", json={"query": "asthma"}).json()["results"]


def test_missing_index_has_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="make build index"):
        Retriever(tmp_path / "missing.duckdb")
