"""Build the search index from gold.gold_encounter_summary."""

import os
from pathlib import Path

import duckdb

from search import config
from search.embedder import embed


def open_index(path: Path, read_only: bool) -> duckdb.DuckDBPyConnection:
    config.EXTENSION_DIR.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(
        str(path),
        read_only=read_only,
        config={"extension_directory": str(config.EXTENSION_DIR)},
    )
    connection.execute("install fts; load fts")
    return connection


def build(source: Path = config.LAKEHOUSE_DB, target: Path = config.SEARCH_DB) -> int:
    with duckdb.connect(str(source), read_only=True) as lakehouse:
        rows = lakehouse.execute(
            "select encounter_id, patient_id, encounter_date, summary_text "
            "from gold.gold_encounter_summary order by encounter_id"
        ).fetchall()
    if not rows:
        raise SystemExit("gold.gold_encounter_summary is empty")

    embeddings = embed(row[3] for row in rows)

    # Build next to the target and swap, so a failed run never leaves a broken index.
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.unlink(missing_ok=True)
    with open_index(temporary, read_only=False) as index:
        index.execute(
            "create table documents (encounter_id varchar primary key, patient_id varchar, "
            f"encounter_date date, summary_text varchar, embedding float[{config.EMBEDDING_SIZE}])"
        )
        columns = [list(column) for column in zip(*rows, strict=True)]
        index.execute(
            "insert into documents select unnest(?), unnest(?), unnest(?), unnest(?), unnest(?)",
            [*columns, embeddings],
        )
        # The default pattern drops digits; keep them so years, doses and "A1c" can match.
        index.execute(
            "pragma create_fts_index('documents', 'encounter_id', 'summary_text', "
            "ignore = '[^a-z0-9]+')"
        )
    os.replace(temporary, target)
    return len(rows)


if __name__ == "__main__":
    print(f"Indexed {build()} encounters")
