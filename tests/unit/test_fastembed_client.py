"""The local FastEmbed client: embeddings computed in-process, no service."""

import pickle

import numpy as np
import pytest
from adalflow import Embedder

from api.clients import fastembed as client_module
from api.config import CLIENT_CLASSES


class FakeTextEmbedding:
    def __init__(self, model_name, **kwargs):
        self.options = {"model_name": model_name, **kwargs}

    def embed(self, texts):
        return (np.array([len(text), 1.0], dtype=np.float32) for text in texts)


def test_embeds_texts_from_a_local_model_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(client_module, "TextEmbedding", FakeTextEmbedding)
    client = client_module.FastEmbedClient(model_dir=str(tmp_path))
    embedder = Embedder(model_client=client, model_kwargs={"model": "some/model"})

    output = embedder(input=["ab", "abcd"])

    assert output.error is None
    assert [e.embedding for e in output.data] == [[2.0, 1.0], [4.0, 1.0]]
    assert client_module.load_model("some/model", tmp_path).options == {
        "model_name": "some/model", "specific_model_path": str(tmp_path)}
    assert [e.embedding for e in embedder(input="a").data] == [[1.0, 1.0]]


def test_missing_model_folder_says_how_to_get_the_model(tmp_path):
    client = client_module.FastEmbedClient(model_dir=str(tmp_path / "absent"))

    with pytest.raises(FileNotFoundError, match="download_models"):
        client.call({"model": "some/model", "input": ["a"]})


def test_config_can_name_the_client():
    assert CLIENT_CLASSES["FastEmbedClient"] is client_module.FastEmbedClient


def test_a_loaded_model_is_left_out_of_the_saved_index(monkeypatch, tmp_path):
    """The index pickles its pipeline, and an ONNX session cannot be pickled."""

    class Unpicklable(FakeTextEmbedding):
        def __reduce__(self):
            raise TypeError("cannot pickle InferenceSession")

    monkeypatch.setattr(client_module, "TextEmbedding", Unpicklable)
    client = client_module.FastEmbedClient(model_dir=str(tmp_path))
    client.call({"model": "some/model", "input": ["ab"]})

    pickle.dumps(client.to_dict())  # what adalflow saves
    restored = pickle.loads(pickle.dumps(client))

    assert restored.call({"model": "some/model", "input": ["ab"]}) == [[2.0, 1.0]]


def test_a_model_committed_in_parts_is_joined_on_first_use(monkeypatch, tmp_path):
    """The repository holds the model in pieces small enough for GitHub."""
    monkeypatch.setattr(client_module, "TextEmbedding", FakeTextEmbedding)
    whole = tmp_path / "onnx" / "model.onnx"
    whole.parent.mkdir()
    whole.write_bytes(bytes(range(10)))
    client_module.split_model(whole, part_size=4)
    assert [p.stat().st_size for p in sorted(whole.parent.glob("*.part*"))] == [4, 4, 2]
    whole.unlink()

    client_module.load_model("some/model", tmp_path)

    assert whole.read_bytes() == bytes(range(10))
