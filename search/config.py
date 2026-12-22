import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAKEHOUSE_DB = Path(os.environ.get("LAKEHOUSE_DB", ROOT / "build" / "lakehouse.duckdb"))
SEARCH_DB = Path(os.environ.get("SEARCH_DB", ROOT / "build" / "search.duckdb"))
MODEL_DIR = Path(os.environ.get("MODEL_DIR", ROOT / ".models"))
EXTENSION_DIR = ROOT / ".tools" / "duckdb_extensions"

# Quantized ONNX build of BAAI/bge-small-en-v1.5, pinned so results stay reproducible.
MODEL_NAME = "BAAI/bge-small-en-v1.5"
MODEL_REPO = "Qdrant/bge-small-en-v1.5-onnx-Q"
MODEL_REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
EMBEDDING_SIZE = 384

RRF_K = 60  # Constant from the original RRF paper (Cormack et al., 2009).
CANDIDATES = 50  # Results taken from each ranker before fusion.
