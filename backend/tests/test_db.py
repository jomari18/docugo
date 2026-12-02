import uuid

from app import db as repo
from tests.conftest import add_doc
from tests.fakes import fake_vector

WS_A = str(uuid.uuid4())
WS_B = str(uuid.uuid4())


def test_create_and_list(db, sample_doc):
    add_doc(db, WS_A)
    docs_a = repo.list_documents(db, WS_A)
    assert [d.is_sample for d in docs_a] == [True, False]
    assert docs_a[0].expires_at is None and docs_a[1].expires_at is not None
    assert [d.name for d in repo.list_documents(db, WS_B)] == ["Sample Charter.pdf"]


def test_search_isolated(db):
    add_doc(db, WS_A, texts=("secret text of A",))
    add_doc(db, WS_B, texts=("other text of B",))
    found = repo.search_chunks(db, WS_B, fake_vector("secret text of A"), None, 10)
    assert all(e.text != "secret text of A" for e in found)
    assert [e.text for e in found] == ["other text of B"]


def test_search_filters_document_ids(db):
    doc_a = add_doc(db, WS_A, texts=("text of A",))
    add_doc(db, WS_B, texts=("text of B",))
    assert repo.search_chunks(db, WS_B, fake_vector("x"), [doc_a.id], 10) == []
    assert repo.search_chunks(db, WS_B, fake_vector("x"), [str(uuid.uuid4())], 10) == []


def test_delete_rules(db, sample_doc):
    doc = add_doc(db, WS_A)
    other = add_doc(db, WS_B)
    assert repo.delete_document(db, WS_A, doc.id) == "deleted"
    assert db.execute("select count(*) from chunks where document_id = %s", (doc.id,)).fetchone()[0] == 0
    assert repo.delete_document(db, WS_A, other.id) == "not_found"
    assert repo.delete_document(db, WS_A, sample_doc.id) == "sample"
    assert repo.delete_document(db, WS_A, "not-a-uuid") == "not_found"


def test_expired_hidden_and_cleaned(db, sample_doc):
    doc = add_doc(db, WS_A, texts=("old text",))
    db.execute("update documents set created_at = now() - interval '25 hours' where id = %s", (doc.id,))
    db.execute("update documents set created_at = now() - interval '25 hours' where id = %s", (sample_doc.id,))
    assert [d.id for d in repo.list_documents(db, WS_A)] == [sample_doc.id]
    assert all(e.document_id != doc.id for e in repo.search_chunks(db, WS_A, fake_vector("old text"), None, 10))
    assert repo.cleanup_expired(db) == 1
    assert repo.count_documents(db, WS_A) == 0
    assert len(repo.list_documents(db, WS_A)) == 1


def test_excerpt_ids_ordered(db):
    add_doc(db, WS_A, texts=("alpha one", "beta two", "gamma three"))
    found = repo.search_chunks(db, WS_A, fake_vector("beta two"), None, 3)
    assert [e.excerpt_id for e in found] == ["E1", "E2", "E3"]
    assert found[0].text == "beta two"
    assert [e.distance for e in found] == sorted(e.distance for e in found)


def test_document_filter_survives_hnsw_post_filtering(db):
    # Many close chunks in another workspace, one farther chunk in ours.
    target = fake_vector("query text")
    from app.models import Chunk

    near = [[v + 0.0001 * i for v in target] for i in range(80)]
    chunks_b = [Chunk(page=1, index=i, text=f"other {i}") for i in range(80)]
    repo.create_document(db, WS_B, "b.pdf", 1, False, chunks_b, near)
    mine = add_doc(db, WS_A, texts=("my own far text",))
    db.execute("set hnsw.ef_search = 10")
    db.execute("set enable_seqscan = off")
    found = repo.search_chunks(db, WS_A, target, None, 6)
    assert [e.document_id for e in found] == [mine.id]
