import asyncio
import json

from getmeajob.api import create_app
from getmeajob.mcp_server import create_mcp_server
from getmeajob.store import Store
from tests.test_store_api import OFFER, evaluation


def test_preferences_are_private_and_persist_across_api_and_mcp(tmp_path):
    db = tmp_path / "db.sqlite3"
    client = create_app(storage_path=db).test_client()
    bootstrap = client.get("/api/bootstrap").json
    headers = {"X-Local-Token": bootstrap["token"]}
    path = "/api/application-preferences"
    assert "application_preferences" not in bootstrap
    assert client.get(path).status_code == 403
    assert client.put(path, json={"instructions": "Example"}).status_code == 403
    assert client.get(path, headers=headers).json == {
        "instructions": "", "resume_path_pl": "", "resume_path_en": "",
    }
    for invalid in ([], {"instructions": False}, {"resume_path_en": "relative.pdf"}, {"extra": "x"}):
        assert client.put(path, json=invalid, headers=headers).status_code == 400

    pl_resume = str(tmp_path / "cv-pl.pdf")
    initial = {"instructions": "Preferencje użytkownika", "resume_path_pl": pl_resume}
    response = client.put(path, json=initial, headers=headers)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"

    server = create_mcp_server(db)
    en_resume = str(tmp_path / "cv-en.pdf")

    async def call_tools():
        result = await server.call_tool("update_application_preferences", {"resume_path_en": en_resume})
        assert json.loads(result[0][0].text) == {"ok": True}
        result = await server.call_tool("get_application_preferences", {})
        assert json.loads(result[0][0].text) == {**initial, "resume_path_en": en_resume}

    asyncio.run(call_tools())
    assert client.get(path, headers=headers).json == {**initial, "resume_path_en": en_resume}
    Store(db).reset_all()
    assert client.get(path, headers=headers).json == {
        "instructions": "", "resume_path_pl": "", "resume_path_en": "",
    }


def test_approved_queue_uses_language_specific_resume_and_default(tmp_path):
    store = Store(tmp_path / "db.sqlite3")
    default_resume = str(tmp_path / "default.pdf")
    pl_resume = str(tmp_path / "cv-pl.pdf")
    en_resume = str(tmp_path / "cv-en.pdf")
    store.set_resume(tmp_path / "default.pdf", "default.pdf")
    store.update_application_preferences({"resume_path_pl": pl_resume, "resume_path_en": en_resume})
    expected = {}
    for language, description, resume in (
        ("pl", "Szukamy osoby do pracy przy tworzeniu aplikacji. Wymagamy znajomości języka Python.", pl_resume),
        ("en", "We are looking for a software engineer. You will work on building and testing applications.", en_resume),
        ("unknown", "Python Vue SQL", default_resume),
    ):
        url = f"{OFFER['url']}-{language}"
        store.upsert_offer({**OFFER, "url": url, "description": description})
        offer_id = next(offer["id"] for offer in store.list_offers() if offer["url"] == url)
        store.save_evaluation(offer_id, evaluation(), "test")
        store.set_decision(offer_id, "approved")
        expected[offer_id] = (language, resume)
    store.upsert_offer(OFFER)
    result = asyncio.run(create_mcp_server(store.path).call_tool("get_approved_applications", {}))
    assert {
        item["offer"]["id"]: (item["offer"]["description_language"], item["resume_path"])
        for item in json.loads(result[0][0].text)
    } == expected
