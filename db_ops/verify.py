"""Checks that a Qdrant collection matches the chunk jsonl files.

`mrr embed` only embeds chunk ids it has not seen, so nothing else notices when
the collection and the jsonl drift apart (a half-finished embed, or a deploy
that pulled new jsonl but skipped the embed). Each check returns a list of
problems, empty when all is well. None of them exit or raise; the app's startup
checks decide what to do with them. This module loads no models, so importing
it is cheap.

  check_counts    total points against total chunks; on a mismatch, per document
  check_config    vector names, sizes, distance, sparse modifier
  check_indexes   the payload index on sectors (only speeds up filtered searches)
"""

import logging
from collections import Counter

from qdrant_client import QdrantClient, models

from core.config import DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME
from core.sectors import SECTORS_FIELD
from extraction_ops.models import Chunk

logger = logging.getLogger(__name__)


def _count_for_document(client: QdrantClient, collection: str, document: str) -> int:
    return client.count(
        collection_name=collection,
        count_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="document", match=models.MatchValue(value=document)
                )
            ]
        ),
        exact=True,
    ).count


def check_counts(
    client: QdrantClient, collection: str, chunks: list[Chunk]
) -> list[str]:
    expected = len(chunks)
    found = client.count(collection_name=collection, exact=True).count
    if found == expected:
        return []
    problems = [
        (
            f"collection [{collection}] has [{found}] points but the chunk jsonl "
            f"has [{expected}] chunks"
        )
    ]
    accounted = 0
    for document, wanted in sorted(Counter(c.document for c in chunks).items()):
        got = _count_for_document(client, collection, document)
        accounted += got
        if got != wanted:
            problems.append(f"    [{document}]: jsonl [{wanted}] | qdrant [{got}]")
    if found > accounted:
        problems.append(
            f"    [{found - accounted}] points in qdrant belong to no document in the jsonl"
        )
    return problems


def check_config(client: QdrantClient, collection: str, dense_size: int) -> list[str]:
    info = client.get_collection(collection)
    params = info.config.params
    problems = []

    vectors = params.vectors
    dense = vectors.get(DENSE_VECTOR_NAME) if isinstance(vectors, dict) else None
    if dense is None:
        problems.append(f"no [{DENSE_VECTOR_NAME}] vector configured")
    else:
        if dense.size != dense_size:
            problems.append(
                f"[{DENSE_VECTOR_NAME}] vector size is [{dense.size}], "
                f"the embedding model gives [{dense_size}]"
            )
        if dense.distance != models.Distance.COSINE:
            problems.append(
                f"[{DENSE_VECTOR_NAME}] distance is [{dense.distance}], expected cosine"
            )

    sparse = (params.sparse_vectors or {}).get(SPARSE_VECTOR_NAME)
    if sparse is None:
        problems.append(f"no [{SPARSE_VECTOR_NAME}] sparse vector configured")
    elif sparse.modifier != models.Modifier.IDF:
        problems.append(
            f"[{SPARSE_VECTOR_NAME}] sparse modifier is [{sparse.modifier}], expected idf"
        )

    return problems


def check_indexes(client: QdrantClient, collection: str) -> list[str]:
    info = client.get_collection(collection)
    index = (info.payload_schema or {}).get(SECTORS_FIELD)
    if index is None:
        return [f"no payload index on [{SECTORS_FIELD}]"]
    if index.data_type != models.PayloadSchemaType.KEYWORD:
        return [
            f"payload index on [{SECTORS_FIELD}] is [{index.data_type}], expected keyword"
        ]
    return []
