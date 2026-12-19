import pytest
from qdrant_client import QdrantClient, models

from core.sectors import SECTORS_FIELD
from db_ops.utils import build_point_id
from db_ops.verify import check_config, check_counts, check_indexes
from tests.db_ops.verify_helpers import (
    DIM,
    FakeDense,
    FakeSparse,
    fake_client,
    make_chunk,
    make_chunks,
    make_point,
    populate,
)

COLLECTION = "test"


@pytest.fixture
def chunks():
    return make_chunks()


@pytest.fixture
def client(chunks):
    client = QdrantClient(":memory:")
    populate(client, COLLECTION, chunks)
    return client


def text(problems: list[str]) -> str:
    return "\n".join(problems)


# --- counts ---------------------------------------------------------------


def test_counts_match(client, chunks):
    assert check_counts(client, COLLECTION, chunks) == []


def test_a_missing_point_is_reported_with_the_document(client, chunks):
    client.delete(
        COLLECTION,
        models.PointIdsList(points=[build_point_id(chunks[1].chunk_id)]),
    )
    problems = text(check_counts(client, COLLECTION, chunks))
    assert "has [6] points but the chunk jsonl has [7] chunks" in problems
    assert "[Doc A]: jsonl [4] | qdrant [3]" in problems
    assert "Doc B" not in problems


def test_extra_points_that_belong_to_no_document_are_reported(client, chunks):
    client.upsert(
        COLLECTION, [make_point(make_chunk(99, "Gone Doc"), FakeDense(), FakeSparse())]
    )
    problems = text(check_counts(client, COLLECTION, chunks))
    assert "has [8] points but the chunk jsonl has [7] chunks" in problems
    assert "[1] points in qdrant belong to no document in the jsonl" in problems


# --- config ---------------------------------------------------------------


def test_good_config_passes():
    assert check_config(fake_client(), COLLECTION, DIM) == []


def test_real_collection_vectors_are_read_correctly(client):
    assert check_config(client, COLLECTION, DIM) == []


@pytest.mark.parametrize(
    "client_kwargs, expected",
    [
        ({"size": 384}, "vector size is [384], the embedding model gives [8]"),
        ({"distance": models.Distance.DOT}, "expected cosine"),
        ({"dense_name": "other"}, "no [dense] vector configured"),
        ({"sparse_name": None}, "no [bm25] sparse vector configured"),
        ({"modifier": models.Modifier.NONE}, "expected idf"),
    ],
)
def test_bad_config_is_reported(client_kwargs, expected):
    problems = text(check_config(fake_client(**client_kwargs), COLLECTION, DIM))
    assert expected in problems


def test_a_good_sectors_index_passes():
    assert check_indexes(fake_client(), COLLECTION) == []


@pytest.mark.parametrize(
    "index, expected",
    [
        (None, f"no payload index on [{SECTORS_FIELD}]"),
        (models.PayloadSchemaType.TEXT, "expected keyword"),
    ],
)
def test_a_missing_or_wrong_sectors_index_is_reported(index, expected):
    assert expected in text(check_indexes(fake_client(index=index), COLLECTION))
