import sys
from types import SimpleNamespace

from app.services import embedding_service


def test_local_model_load_retries_after_transient_failure(monkeypatch):
    attempts = 0

    class TextEmbedding:
        def __init__(self, model_name):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise RuntimeError("temporary model download failure")
            self.model_name = model_name

    monkeypatch.setattr(embedding_service, "_model", None)
    monkeypatch.setenv("USE_LOCAL_EMBEDDINGS", "true")
    monkeypatch.setitem(sys.modules, "fastembed", SimpleNamespace(TextEmbedding=TextEmbedding))

    assert embedding_service.get_embedding_model() is None
    model = embedding_service.get_embedding_model()

    assert isinstance(model, TextEmbedding)
    assert attempts == 2
