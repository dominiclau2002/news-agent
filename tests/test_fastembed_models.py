"""FastEmbed adapters and model pinning, with FastEmbed and the download replaced by fakes."""

import dataclasses
import hashlib

import pytest

from newsbot.db.vector import fastembed_models as fm

WEIGHTS = b"fake onnx weights"
PIN = fm.PinnedModel(
    name="Example/model",
    repo="Example/model-onnx",
    revision="0123456789abcdef0123456789abcdef01234567",
    files=("config.json", "onnx/model.onnx"),
    sha256={"onnx/model.onnx": hashlib.sha256(WEIGHTS).hexdigest()},
)


class _Array(list):
    def tolist(self):
        return list(self)


class _Sparse:
    def __init__(self, indices, values):
        self.indices = indices
        self.values = values


class _FakeModel:
    def __init__(self, model_name, specific_model_path=None):
        self.model_name = model_name
        self.specific_model_path = specific_model_path


class FakeTextEmbedding(_FakeModel):
    def embed(self, texts):
        return [_Array([float(len(t)), 1.0]) for t in texts]

    def query_embed(self, text):
        yield _Array([0.0, float(len(text))])


class FakeSparseTextEmbedding(_FakeModel):
    def embed(self, texts):
        return [_Sparse([len(t)], [1.0]) for t in texts]

    def query_embed(self, text):
        yield _Sparse([7, 9], [0.5, 2])


class FakeCrossEncoder(_FakeModel):
    def rerank(self, query, documents):
        return [len(query) - len(d) for d in documents]


@pytest.fixture
def downloads(monkeypatch, tmp_path):
    """Fake snapshot_download: records each call and writes the pinned weight file."""
    calls = []

    def fake_snapshot_download(repo_id, *, revision, allow_patterns, cache_dir):
        calls.append(
            {"repo": repo_id, "revision": revision, "patterns": allow_patterns, "cache": cache_dir}
        )
        folder = tmp_path / repo_id.replace("/", "--") / revision
        (folder / "onnx").mkdir(parents=True, exist_ok=True)
        (folder / "onnx" / "model.onnx").write_bytes(WEIGHTS)
        (folder / "model_optimized.onnx").write_bytes(WEIGHTS)
        return str(folder)

    monkeypatch.setattr(fm, "snapshot_download", fake_snapshot_download)
    return calls


def with_fake_hashes(pin: fm.PinnedModel) -> fm.PinnedModel:
    """The same pin, but expecting the fake weights, so the hash check still runs."""
    fake = hashlib.sha256(WEIGHTS).hexdigest()
    return dataclasses.replace(pin, sha256=dict.fromkeys(pin.sha256, fake))


def test_real_pins_reject_fake_weights(downloads):
    with pytest.raises(fm.ModelIntegrityError):
        fm.FastEmbedDense().embed_query("x")


@pytest.fixture(autouse=True)
def fake_fastembed(monkeypatch):
    monkeypatch.setattr(fm, "TextEmbedding", FakeTextEmbedding)
    monkeypatch.setattr(fm, "SparseTextEmbedding", FakeSparseTextEmbedding)
    monkeypatch.setattr(fm, "TextCrossEncoder", FakeCrossEncoder)


def test_default_pins_are_full_commits_with_hashed_weights():
    for pin in (fm.BGE_SMALL, fm.BM25, fm.MS_MARCO_MINILM):
        assert len(pin.revision) == 40
        assert all(c in "0123456789abcdef" for c in pin.revision)
        for pattern in pin.files:
            if pattern.endswith(".onnx"):
                assert len(pin.sha256[pattern]) == 64


def test_fetch_downloads_only_the_pinned_commit_and_files(downloads):
    folder = fm.fetch_pinned(PIN, cache_dir="cache")
    assert (folder / "onnx" / "model.onnx").read_bytes() == WEIGHTS
    assert downloads == [
        {
            "repo": "Example/model-onnx",
            "revision": PIN.revision,
            "patterns": ["config.json", "onnx/model.onnx"],
            "cache": "cache",
        }
    ]


def test_fetch_rejects_a_file_with_the_wrong_hash(downloads):
    tampered = fm.PinnedModel(
        name=PIN.name,
        repo=PIN.repo,
        revision=PIN.revision,
        files=PIN.files,
        sha256={"onnx/model.onnx": "0" * 64},
    )
    with pytest.raises(fm.ModelIntegrityError):
        fm.fetch_pinned(tampered)


def test_dense_adapter_loads_the_pinned_folder_lazily(downloads):
    dense = fm.FastEmbedDense(pin=with_fake_hashes(fm.BGE_SMALL))
    assert downloads == []
    assert dense.dimensions == fm.BGE_SMALL_DIMENSIONS
    assert dense.embed_documents(["ab", "abc"]) == [[2.0, 1.0], [3.0, 1.0]]
    assert dense.embed_query("abcd") == [0.0, 4.0]
    assert dense._model.model_name == fm.BGE_SMALL.name
    assert dense._model.specific_model_path.endswith(fm.BGE_SMALL.revision)
    assert [call["revision"] for call in downloads] == [fm.BGE_SMALL.revision]


def test_bm25_adapter_returns_sparse_vectors(downloads):
    bm25 = fm.FastEmbedBM25(pin=with_fake_hashes(fm.BM25))
    (doc,) = bm25.embed_documents(["abc"])
    assert (doc.indices, doc.values) == ([3], [1.0])
    query = bm25.embed_query("anything")
    assert (query.indices, query.values) == ([7, 9], [0.5, 2.0])
    assert bm25._model.specific_model_path.endswith(fm.BM25.revision)


def test_reranker_adapter_returns_floats(downloads):
    reranker = fm.FastEmbedReranker(pin=with_fake_hashes(fm.MS_MARCO_MINILM))
    assert reranker.score("abcd", ["a", "abc"]) == [3.0, 1.0]
    assert reranker._model.model_name == fm.MS_MARCO_MINILM.name
    assert reranker._model.specific_model_path.endswith(fm.MS_MARCO_MINILM.revision)
