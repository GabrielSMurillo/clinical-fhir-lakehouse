from collections.abc import Iterable
from functools import lru_cache

from fastembed import TextEmbedding
from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError

from search import config


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    source = {
        "repo_id": config.MODEL_REPO,
        "revision": config.MODEL_REVISION,
        "cache_dir": config.MODEL_DIR,
    }
    try:
        path = snapshot_download(**source, local_files_only=True)
    except LocalEntryNotFoundError:
        path = snapshot_download(**source)
    # CPU only: on macOS the automatic choice may load a different model file.
    return TextEmbedding(
        config.MODEL_NAME, specific_model_path=path, providers=["CPUExecutionProvider"]
    )


def embed(texts: Iterable[str]) -> list[list[float]]:
    return [vector.tolist() for vector in _model().embed(texts, batch_size=64)]
