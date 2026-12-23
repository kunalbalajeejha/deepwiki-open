"""Embeddings computed on this machine with FastEmbed (ONNX, CPU)."""

from functools import lru_cache
from pathlib import Path

from adalflow.core.model_client import ModelClient
from adalflow.core.types import Embedding, EmbedderOutput, ModelType
from fastembed import TextEmbedding

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def split_model(path: Path, part_size: int = 45 * 1024 * 1024) -> None:
    """Write ``path`` as numbered pieces, each small enough to commit."""
    data = path.read_bytes()
    for number, start in enumerate(range(0, len(data), part_size)):
        path.with_name(f"{path.name}.part{number}").write_bytes(data[start : start + part_size])


def join_model(model_dir: Path) -> None:
    """Rebuild the model file from its committed pieces, if it is not there yet."""
    path = model_dir / "onnx" / "model.onnx"
    parts = sorted(path.parent.glob(f"{path.name}.part*"))
    if path.exists() or not parts:
        return
    partial = path.with_name(f"{path.name}.tmp")
    partial.write_bytes(b"".join(part.read_bytes() for part in parts))
    partial.replace(path)


# Cached here, not on the client: the saved index serialises the client, and a
# loaded model cannot be serialised.
@lru_cache(maxsize=1)
def load_model(name: str, model_dir: Path):
    if not model_dir.is_dir():
        raise FileNotFoundError(f"No embedding model in {model_dir}. Run: python -m api.download_models")
    join_model(model_dir)
    return TextEmbedding(name, specific_model_path=str(model_dir))


class FastEmbedClient(ModelClient):
    """Loads the model from ``model_dir`` (relative to the project) and never downloads."""

    def __init__(self, model_dir: str):
        super().__init__()
        self.model_dir = PROJECT_ROOT / model_dir

    def convert_inputs_to_api_kwargs(self, input=None, model_kwargs=None, model_type=ModelType.UNDEFINED):
        texts = [input] if isinstance(input, str) else list(input)
        return {**(model_kwargs or {}), "input": texts}

    def call(self, api_kwargs=None, model_type=ModelType.UNDEFINED):
        model = load_model(api_kwargs["model"], self.model_dir)
        return [vector.tolist() for vector in model.embed(api_kwargs["input"])]

    def parse_embedding_response(self, response) -> EmbedderOutput:
        return EmbedderOutput(data=[Embedding(embedding=v, index=i) for i, v in enumerate(response)])
