"""Fetch the files needed to embed offline into api/models (run once, with internet).

The results are committed, so this is only needed to replace them.
"""

import os
from pathlib import Path

from huggingface_hub import snapshot_download

from api.clients.fastembed import split_model

MODELS = Path(__file__).resolve().parent / "models"

if __name__ == "__main__":
    # Plain files rather than the Hugging Face cache, whose symlinks do not copy to Windows.
    snapshot_download(
        "Xenova/jina-embeddings-v2-small-en",
        local_dir=MODELS / "jina-embeddings-v2-small-en",
        allow_patterns=["onnx/model.onnx", "*.json"],
    )
    split_model(MODELS / "jina-embeddings-v2-small-en" / "onnx" / "model.onnx")
    # The app's token counter would otherwise download its table on first use.
    os.environ["TIKTOKEN_CACHE_DIR"] = str(MODELS / "tiktoken")
    import tiktoken

    tiktoken.get_encoding("cl100k_base")
