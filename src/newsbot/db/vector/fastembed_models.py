"""FastEmbed adapters for the embedder and reranker protocols. Models run locally.

Every model is pinned: it is downloaded from Hugging Face at a fixed commit, only the files
FastEmbed needs, and each weight file is checked against its SHA-256 before use. FastEmbed
then loads it from that folder (`specific_model_path`) instead of fetching the latest
version itself. Loading is lazy, so constructing an adapter costs nothing until it embeds.

To move to a newer model version, look up the new commit and file hashes on Hugging Face,
review what changed, and update the pin here.
"""

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from fastembed import SparseTextEmbedding, TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from huggingface_hub import snapshot_download

from newsbot.db.vector.base import SparseVector

_TOKENIZER_FILES = (
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
)


class ModelIntegrityError(RuntimeError):
    """A downloaded model file does not match its pinned SHA-256."""


@dataclass(frozen=True)
class PinnedModel:
    name: str  # FastEmbed's model name, which selects its loading settings
    repo: str  # Hugging Face repository the files come from
    revision: str  # full commit SHA
    files: tuple[str, ...]  # download patterns, relative to the repository root
    sha256: Mapping[str, str] = field(default_factory=dict)  # weight file -> expected hash


BGE_SMALL = PinnedModel(
    name="BAAI/bge-small-en-v1.5",
    repo="Qdrant/bge-small-en-v1.5-onnx-Q",
    revision="aa8f8b060edb00e03bfdd08813a2949946c8ba55",
    files=(*_TOKENIZER_FILES, "model_optimized.onnx"),
    sha256={
        "model_optimized.onnx": "51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431"
    },
)
BGE_SMALL_DIMENSIONS = 384

BM25 = PinnedModel(
    name="Qdrant/bm25",
    repo="Qdrant/bm25",
    revision="22b8d2af71a76161e18dd432d2cee0eefa66e412",
    files=("config.json", "*.txt"),  # stop-word lists; BM25 has no model weights
)

MS_MARCO_MINILM = PinnedModel(
    name="Xenova/ms-marco-MiniLM-L-6-v2",
    repo="Xenova/ms-marco-MiniLM-L-6-v2",
    revision="a09144355adeed5f58c8ed011d209bf8ee5a1fec",
    files=(*_TOKENIZER_FILES, "onnx/model.onnx"),
    sha256={"onnx/model.onnx": "c623d0bcb99f4622beb413eaef00cfbe5db20df9f1dd982da4b4f26022881870"},
)


def fetch_pinned(model: PinnedModel, cache_dir: str | None = None) -> Path:
    """Download (or reuse from the Hugging Face cache) the pinned files and verify them."""
    folder = Path(
        snapshot_download(
            model.repo,
            revision=model.revision,
            allow_patterns=list(model.files),
            cache_dir=cache_dir,
        )
    )
    for relative_path, expected in model.sha256.items():
        actual = _sha256(folder / relative_path)
        if actual != expected:
            raise ModelIntegrityError(
                f"{model.repo}/{relative_path} has SHA-256 {actual}, expected {expected}"
            )
    return folder


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class FastEmbedDense:
    def __init__(
        self,
        pin: PinnedModel = BGE_SMALL,
        dimensions: int = BGE_SMALL_DIMENSIONS,
        cache_dir: str | None = None,
    ) -> None:
        self.pin = pin
        self.dimensions = dimensions
        self.cache_dir = cache_dir

    @cached_property
    def _model(self) -> TextEmbedding:
        path = fetch_pinned(self.pin, self.cache_dir)
        return TextEmbedding(self.pin.name, specific_model_path=str(path))

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._model.embed(list(texts))]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self._model.query_embed(text))).tolist()


class FastEmbedBM25:
    def __init__(self, pin: PinnedModel = BM25, cache_dir: str | None = None) -> None:
        self.pin = pin
        self.cache_dir = cache_dir

    @cached_property
    def _model(self) -> SparseTextEmbedding:
        path = fetch_pinned(self.pin, self.cache_dir)
        return SparseTextEmbedding(self.pin.name, specific_model_path=str(path))

    def embed_documents(self, texts: Sequence[str]) -> list[SparseVector]:
        return [_sparse(embedding) for embedding in self._model.embed(list(texts))]

    def embed_query(self, text: str) -> SparseVector:
        return _sparse(next(iter(self._model.query_embed(text))))


class FastEmbedReranker:
    def __init__(self, pin: PinnedModel = MS_MARCO_MINILM, cache_dir: str | None = None) -> None:
        self.pin = pin
        self.cache_dir = cache_dir

    @cached_property
    def _model(self) -> TextCrossEncoder:
        path = fetch_pinned(self.pin, self.cache_dir)
        return TextCrossEncoder(self.pin.name, specific_model_path=str(path))

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [float(score) for score in self._model.rerank(query, list(texts))]


def _sparse(embedding: object) -> SparseVector:
    indices = getattr(embedding, "indices")  # noqa: B009 - numpy arrays on FastEmbed's type
    values = getattr(embedding, "values")  # noqa: B009
    return SparseVector(indices=[int(i) for i in indices], values=[float(v) for v in values])
