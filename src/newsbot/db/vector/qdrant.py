"""VectorStore on Qdrant in embedded local mode (no Qdrant server).

Each record is one point with a named dense vector ("dense", cosine) and an optional named
sparse vector ("bm25", with Qdrant's IDF modifier). Point IDs are UUIDv5 of the record key;
the key, text and metadata live in the payload.
"""

import uuid
from collections.abc import Mapping, Sequence
from pathlib import Path

from qdrant_client import QdrantClient, models

from newsbot.db.vector.base import MetadataValue, SparseVector, VectorMatch, VectorRecord

DENSE = "dense"
SPARSE = "bm25"
_KEY_NAMESPACE = uuid.UUID("6f1c7a52-3d0e-4d55-9a7e-1f6b2c8d4e90")


def _point_id(key: str) -> str:
    return str(uuid.uuid5(_KEY_NAMESPACE, key))


class QdrantVectorStore:
    def __init__(self, client: QdrantClient, collection: str, dimensions: int) -> None:
        self.client = client
        self.collection = collection
        self.dimensions = dimensions
        if not client.collection_exists(collection):
            client.create_collection(
                collection,
                vectors_config={
                    DENSE: models.VectorParams(size=dimensions, distance=models.Distance.COSINE)
                },
                sparse_vectors_config={
                    SPARSE: models.SparseVectorParams(modifier=models.Modifier.IDF)
                },
            )

    def upsert(self, records: Sequence[VectorRecord]) -> None:
        if not records:
            return
        points = []
        for record in records:
            if len(record.dense) != self.dimensions:
                raise ValueError(
                    f"dense vector has {len(record.dense)} dimensions, expected {self.dimensions}"
                )
            vector: dict[str, list[float] | models.SparseVector] = {DENSE: record.dense}
            if record.sparse is not None and record.sparse.indices:
                vector[SPARSE] = models.SparseVector(
                    indices=record.sparse.indices, values=record.sparse.values
                )
            points.append(
                models.PointStruct(
                    id=_point_id(record.key),
                    vector=vector,
                    payload={"key": record.key, "text": record.text, "meta": record.metadata},
                )
            )
        self.client.upsert(self.collection, points=points)

    def search(
        self,
        dense: Sequence[float],
        *,
        sparse: SparseVector | None = None,
        limit: int = 10,
        where: Mapping[str, MetadataValue] | None = None,
    ) -> list[VectorMatch]:
        query_filter = _filter(where)
        if sparse is None or not sparse.indices:
            result = self.client.query_points(
                self.collection,
                query=list(dense),
                using=DENSE,
                limit=limit,
                query_filter=query_filter,
                with_payload=True,
            )
        else:
            # Each branch fetches a deeper list than `limit` so fusion has something to fuse.
            depth = max(limit * 4, 20)
            result = self.client.query_points(
                self.collection,
                prefetch=[
                    models.Prefetch(
                        query=list(dense), using=DENSE, limit=depth, filter=query_filter
                    ),
                    models.Prefetch(
                        query=models.SparseVector(indices=sparse.indices, values=sparse.values),
                        using=SPARSE,
                        limit=depth,
                        filter=query_filter,
                    ),
                ],
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                limit=limit,
                with_payload=True,
            )
        return [
            VectorMatch(
                key=point.payload["key"],
                score=point.score,
                text=point.payload.get("text", ""),
                metadata=point.payload.get("meta", {}),
            )
            for point in result.points
            if point.payload is not None
        ]

    def get(self, keys: Sequence[str]) -> list[VectorRecord]:
        if not keys:
            return []
        points = self.client.retrieve(
            self.collection,
            ids=[_point_id(key) for key in keys],
            with_payload=True,
            with_vectors=True,
        )
        records = []
        for point in points:
            payload = point.payload or {}
            vectors = point.vector if isinstance(point.vector, dict) else {}
            stored_sparse = vectors.get(SPARSE)
            records.append(
                VectorRecord(
                    key=payload["key"],
                    dense=vectors[DENSE],
                    sparse=(
                        SparseVector(indices=stored_sparse.indices, values=stored_sparse.values)
                        if isinstance(stored_sparse, models.SparseVector)
                        else None
                    ),
                    text=payload.get("text", ""),
                    metadata=payload.get("meta", {}),
                )
            )
        return records

    def delete(self, keys: Sequence[str]) -> None:
        if not keys:
            return
        self.client.delete(
            self.collection,
            points_selector=models.PointIdsList(points=[_point_id(key) for key in keys]),
        )

    def count(self) -> int:
        return self.client.count(self.collection, exact=True).count


def _filter(where: Mapping[str, MetadataValue] | None) -> models.Filter | None:
    if not where:
        return None
    return models.Filter(
        must=[
            models.FieldCondition(key=f"meta.{name}", match=models.MatchValue(value=value))
            for name, value in where.items()
        ]
    )


def open_qdrant_store(path: str | Path, collection: str, dimensions: int) -> QdrantVectorStore:
    """A persistent store in a local folder. Local mode locks the folder to one process."""
    return QdrantVectorStore(QdrantClient(path=str(path)), collection, dimensions)
