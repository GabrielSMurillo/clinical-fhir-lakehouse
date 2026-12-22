from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path

import duckdb

from search import config
from search.embedder import embed
from search.index import open_index


class Mode(StrEnum):
    BM25 = "bm25"
    DENSE = "dense"
    HYBRID = "hybrid"


@dataclass(frozen=True)
class Hit:
    encounter_id: str
    patient_id: str
    encounter_date: date
    summary_text: str
    score: float
    ranks: dict[str, int] = field(default_factory=dict)


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[str]], k: int = config.RRF_K
) -> list[tuple[str, float]]:
    """Score each id by the sum of 1 / (k + rank). Ties are broken by id."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


class Retriever:
    def __init__(self, path: Path = config.SEARCH_DB):
        if not path.exists():
            raise FileNotFoundError(f"{path} not found. Run `make build index` first.")
        self._connection: duckdb.DuckDBPyConnection = open_index(path, read_only=True)

    def close(self) -> None:
        self._connection.close()

    def search(self, query: str, limit: int = 5, mode: Mode = Mode.HYBRID) -> list[Hit]:
        cursor = self._connection.cursor()  # One cursor per call keeps threads apart.
        depth = max(limit, config.CANDIDATES)
        rankings: dict[str, list[tuple[str, float]]] = {}
        if mode in (Mode.BM25, Mode.HYBRID):
            rankings["bm25"] = self._bm25(cursor, query, depth)
        if mode in (Mode.DENSE, Mode.HYBRID):
            rankings["dense"] = self._dense(cursor, query, depth)

        if mode is Mode.HYBRID:
            scored = reciprocal_rank_fusion([[i for i, _ in r] for r in rankings.values()])
        else:
            scored = rankings[mode.value]
        return self._hits(cursor, scored[:limit], rankings)

    @staticmethod
    def _bm25(cursor, query: str, limit: int) -> list[tuple[str, float]]:
        return cursor.execute(
            """
            select encounter_id, score
            from (
                select encounter_id, fts_main_documents.match_bm25(encounter_id, ?) as score
                from documents
            )
            where score is not null
            order by score desc, encounter_id
            limit ?
            """,
            [query, limit],
        ).fetchall()

    @staticmethod
    def _dense(cursor, query: str, limit: int) -> list[tuple[str, float]]:
        # Exact search: fast enough at this size, and needs no experimental vector index.
        return cursor.execute(
            f"""
            select encounter_id,
                array_cosine_similarity(embedding, ?::float[{config.EMBEDDING_SIZE}]) as score
            from documents
            order by score desc, encounter_id
            limit ?
            """,
            [embed([query])[0], limit],
        ).fetchall()

    @staticmethod
    def _hits(cursor, scored, rankings) -> list[Hit]:
        ranks = {
            name: {item: rank for rank, (item, _) in enumerate(ranking, start=1)}
            for name, ranking in rankings.items()
        }
        rows = cursor.execute(
            "select encounter_id, patient_id, encounter_date, summary_text "
            "from documents where list_contains(?, encounter_id)",
            [[item for item, _ in scored]],
        ).fetchall()
        documents = {row[0]: row for row in rows}
        return [
            Hit(
                *documents[item],
                score=score,
                ranks={n: r[item] for n, r in ranks.items() if item in r},
            )
            for item, score in scored
        ]
