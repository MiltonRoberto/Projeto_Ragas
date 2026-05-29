import os
from pathlib import Path


EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def resolver_modelo_embeddings() -> str:
    configurado = os.getenv("EMBEDDING_MODEL_PATH")
    if configurado:
        return configurado

    cache_dir = (
        Path.home()
        / ".cache"
        / "huggingface"
        / "hub"
        / "models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2"
        / "snapshots"
    )
    if cache_dir.exists():
        snapshots = sorted(
            [p for p in cache_dir.iterdir() if p.is_dir()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if snapshots:
            return str(snapshots[0])

    return EMBEDDING_MODEL_NAME
