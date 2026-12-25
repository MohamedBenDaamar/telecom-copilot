import json
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.catalogue import ROOT
from app.main import create_app
from app.retrieval.index import passages


def test_public_catalogue_is_complete_and_each_link_resolves_to_an_indexed_description():
    docs = json.loads((ROOT / "twilio.json").read_text())["documents"]
    chunks = {c["id"]: c["payload"] for c in passages(docs, 256)}
    with TestClient(create_app((AsyncMock(), AsyncMock()))) as client:
        cards = client.get("/api/v1/catalogue").json()
        assert len(client.get("/api/v1/examples").json()) == 4
    assert len(cards) == len({c["code"] for c in cards}) == 34
    assert len({c["category"] for c in cards}) == 6
    for card in cards:
        p = chunks[card["passage_id"]]
        assert card["content"] and card["title"] and card["scope"]
        assert card["excerpt"] == p["content"]
        assert p["section"] == "Description" and p["offset"] == 0
        assert all(card[k] == p[k] for k in ("category", "code", "source"))


def test_snapshot_alone_controls_addition_and_removal():
    from app.catalogue import build_catalogue, snapshot

    item = {
        **snapshot()[0],
        "code": "39991",
        "title": "39991: Temporary subject",
        "source": "https://www.twilio.com/docs/api/errors/39991",
        "sections": [{"section": "Description", "content": "New source."}],
    }
    cards = build_catalogue([*snapshot(), item])
    assert cards["39991"]["content"] == "New source."
    assert cards["39991"]["title"] == "Temporary subject"
    assert "39991" not in build_catalogue(snapshot())
