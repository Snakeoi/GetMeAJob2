import sqlite3

import pytest

from getmeajob.api import create_app
from getmeajob.store import Store
from tests.test_store_api import OFFER


@pytest.fixture
def comments_app(tmp_path):
    store = Store(tmp_path / "db.sqlite3")
    store.upsert_offer(OFFER)
    first = store.list_offers()[0]["id"]
    store.upsert_offer({**OFFER, "url": OFFER["url"] + "-other"})
    second = next(o["id"] for o in store.list_offers() if o["id"] != first)
    client = create_app(storage_path=store.path).test_client()
    headers = {"X-Local-Token": client.get("/api/bootstrap").json["token"]}
    return store, client, headers, first, second


def test_comments_lifecycle_is_scoped_and_preserves_submission(comments_app):
    store, client, headers, first, second = comments_app
    endpoint = f"/api/offers/{first}/comments"
    store.set_decision(first, "approved")
    store.mark_submitted(first, "Potwierdzenie", "Notatka wysłania")
    application = store.applications()[0]
    response = client.post(endpoint, json={"body": "  Rozmowa\n<script>alert(1)</script>  "}, headers=headers)
    assert response.status_code == 201
    original = response.json
    assert original["body"] == "Rozmowa\n<script>alert(1)</script>"
    assert original["created_at"] == original["updated_at"]
    comment_id = original["id"]
    newer = client.post(endpoint, json={"body": "Drugi komentarz"}, headers=headers).json
    assert [c["id"] for c in client.get(endpoint).json] == [newer["id"], comment_id]
    assert client.get(f"/api/offers/{second}/comments").json == []
    foreign_endpoint = f"/api/offers/{second}/comments/{comment_id}"
    assert client.patch(foreign_endpoint, json={"body": "Błąd"}, headers=headers).status_code == 400
    assert client.delete(foreign_endpoint, headers=headers).status_code == 400
    edited = client.patch(f"{endpoint}/{comment_id}", json={"body": "Poprawiona notatka"}, headers=headers)
    assert edited.status_code == 200
    assert edited.json["created_at"] == original["created_at"]
    assert edited.json["updated_at"] >= original["updated_at"]
    assert edited.json["body"] == "Poprawiona notatka"
    for stage in ("recruitment", "failed", "submitted"):
        store.set_application_stage(first, stage)
        assert Store(store.path).list_comments(first)[1] == edited.json
    store.upsert_offer({**OFFER, "description": "Zmieniony opis"})
    assert len(store.list_comments(first)) == 2
    assert store.applications()[0] == application
    assert client.delete(f"{endpoint}/{comment_id}", headers=headers).status_code == 200
    assert client.get(endpoint).json == [newer]
    assert client.delete(f"{endpoint}/{comment_id}", headers=headers).status_code == 400


@pytest.mark.parametrize("body", [None, "", "   ", 123, [], {}, "x" * 10001])
def test_invalid_comments_are_rejected(comments_app, body):
    store, client, headers, first, _ = comments_app
    endpoint = f"/api/offers/{first}/comments"
    assert client.post(endpoint, json={"body": body}, headers=headers).status_code == 400
    assert store.list_comments(first) == []


def test_comment_mutations_require_token_and_existing_offer(comments_app):
    store, client, headers, first, _ = comments_app
    endpoint = f"/api/offers/{first}/comments"
    assert client.post(endpoint, json={"body": "Test"}).status_code == 403
    comment = store.save_comment(first, "Test")
    for method in ("patch", "delete"):
        assert getattr(client, method)(f"{endpoint}/{comment['id']}", json={"body": "Changed"}).status_code == 403
    assert client.get("/api/offers/missing/comments").status_code == 400
    assert client.post("/api/offers/missing/comments", json={"body": "Test"}, headers=headers).status_code == 400
    assert client.post(endpoint, json=[], headers=headers).status_code == 400
    assert store.list_comments(first) == [comment]


def test_existing_database_gains_comments_and_reset_backs_them_up(comments_app):
    store, _, _, first, _ = comments_app
    # Simulate an installation created before comments existed.
    with sqlite3.connect(store.path) as conn:
        conn.execute("DROP TABLE offer_comments")
    migrated = Store(store.path)
    assert migrated.get_offer(first)["title"] == OFFER["title"]
    comment = migrated.save_comment(first, "Do zachowania w kopii")
    backup = migrated.reset_all()
    assert migrated.list_offers() == []
    with migrated.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM offer_comments").fetchone()[0] == 0
    assert Store(backup).list_comments(first) == [comment]
