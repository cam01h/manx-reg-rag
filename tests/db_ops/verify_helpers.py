"""Helpers for testing db_ops.verify without a Qdrant server or embedding models."""

from dataclasses import asdict
from types import SimpleNamespace
from typing import cast

from qdrant_client import QdrantClient, models

from core.config import DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME
from core.sectors import SECTORS_FIELD
from db_ops.utils import build_point_id
from extraction_ops.models import Chunk

DIM = 8


def make_chunk(i: int, document: str = "Doc A", **overrides) -> Chunk:
    fields = {
        "chunk_id": f"{document}, Part {i} - hash{i:04d}",
        "document": document,
        "hierarchy": "primary legislation",
        "sectors": ("class_1", "class_2"),
        "headers": [f"Part {i}"],
        "body": f"body of part {i} with some words in it",
        "url": "https://example.com/doc.pdf",
        "terms_used": None,
    }
    fields.update(overrides)
    return Chunk(**fields)


def make_chunks() -> list[Chunk]:
    return [make_chunk(i, "Doc A") for i in range(4)] + [
        make_chunk(i, "Doc B") for i in range(10, 13)
    ]


def make_point(chunk: Chunk) -> models.PointStruct:
    # the checks only count points, so any valid vectors will do
    return models.PointStruct(
        id=build_point_id(chunk.chunk_id),
        vector={
            DENSE_VECTOR_NAME: [1.0] + [0.0] * (DIM - 1),
            SPARSE_VECTOR_NAME: models.SparseVector(indices=[0], values=[1.0]),
        },
        payload=asdict(chunk),
    )


def populate(client: QdrantClient, collection: str, chunks: list[Chunk]) -> None:
    """Build a collection shaped like the one db_ops/embed.py creates, and fill it."""
    client.create_collection(
        collection_name=collection,
        vectors_config={
            DENSE_VECTOR_NAME: models.VectorParams(
                size=DIM, distance=models.Distance.COSINE
            )
        },
        sparse_vectors_config={
            SPARSE_VECTOR_NAME: models.SparseVectorParams(modifier=models.Modifier.IDF)
        },
    )
    client.upsert(collection, [make_point(c) for c in chunks])


def fake_client(
    size: int = DIM,
    distance: models.Distance = models.Distance.COSINE,
    dense_name: str = DENSE_VECTOR_NAME,
    sparse_name: str | None = SPARSE_VECTOR_NAME,
    modifier: models.Modifier = models.Modifier.IDF,
    index: models.PayloadSchemaType | None = models.PayloadSchemaType.KEYWORD,
) -> QdrantClient:
    """Just enough of a client for check_config. The in-memory client has no payload indexes."""
    sparse_vectors = (
        {sparse_name: models.SparseVectorParams(modifier=modifier)}
        if sparse_name
        else None
    )
    info = SimpleNamespace(
        config=SimpleNamespace(
            params=SimpleNamespace(
                vectors={dense_name: models.VectorParams(size=size, distance=distance)},
                sparse_vectors=sparse_vectors,
            )
        ),
        payload_schema={SECTORS_FIELD: SimpleNamespace(data_type=index)}
        if index
        else {},
    )
    # only get_collection is ever called, so pyright is told to treat it as a client
    return cast(QdrantClient, SimpleNamespace(get_collection=lambda name: info))
