import json

import pytest
from fastapi.testclient import TestClient

from jarvis import live, tools
from jarvis.server import Core, create_app


def walk(node):
    yield node
    if isinstance(node, dict):
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def test_candidates():
    assert live.candidates("auto") == live.MODELS
    assert live.candidates("models/custom-live")[0] == "custom-live"
    assert live.candidates("gemini-3.1-flash-live-preview")[0] == "gemini-3.1-flash-live-preview"


def test_declarations_are_gemini_schema():
    found = live.declarations()
    names = {item["name"] for item in found}
    assert "enable_tools" not in names
    assert len(found) == len([t for t in tools.schemas() if t["name"] != "enable_tools"])
    for node in walk(found):
        if isinstance(node, dict) and "type" in node and isinstance(node["type"], str):
            assert node["type"].isupper()
        if isinstance(node, dict):
            assert "default" not in node and "additionalProperties" not in node


def test_result_payload():
    assert live.result_payload('{"ok": 1}') == {"ok": 1}
    assert live.result_payload("[1, 2]") == {"result": [1, 2]}
    assert live.result_payload("plain") == {"result": "plain"}


@pytest.fixture
def client(cfg, store):
    return TestClient(create_app(Core(cfg, store)), base_url="http://127.0.0.1:8765", client=("127.0.0.1", 50000))


def test_live_endpoints(client):
    response = client.get("/api/live/setup")
    assert response.status_code == 400
    client.post("/api/secret", json={"name": "gemini", "value": "AIza-test"}, headers={"X-Jarvis": "1"})
    data = client.get("/api/live/setup").json()
    assert data["key"] == "AIza-test"
    assert data["models"][0] == live.MODELS[0]
    assert data["tools"] and data["system"]
    response = client.post("/api/live/tool", json={"id": "1", "name": "get_time", "args": {}}, headers={"X-Jarvis": "1"})
    assert response.status_code == 200 and "response" in response.json()
    response = client.post("/api/live/log", json={"user": "merhaba", "assistant": "Buyurun efendim"}, headers={"X-Jarvis": "1"})
    assert response.json()["ok"]
    history = json.dumps(client.get("/api/history").json(), ensure_ascii=False)
    assert "Buyurun efendim" in history
