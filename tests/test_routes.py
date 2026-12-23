# SPDX-License-Identifier: Apache-2.0
import asyncio
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.datastructures import State

from vllm_requests.plugin import RequestsPlugin

AUTH = {"Authorization": "Bearer t0ken"}


def make_client(engine, token="t0ken", monkeypatch=None):
    plugin = RequestsPlugin()
    app = FastAPI()
    plugin.attach_router(app)
    if token is None:
        monkeypatch.delenv("VLLM_REQUESTS_TOKEN", raising=False)
    else:
        monkeypatch.setenv("VLLM_REQUESTS_TOKEN", token)
    monkeypatch.delenv("VLLM_REQUESTS_TOKEN_FILE", raising=False)
    asyncio.run(plugin.init_state(engine, app.state, SimpleNamespace()))
    return TestClient(app)


def test_page_is_public_and_static(engine, monkeypatch):
    c = make_client(engine, monkeypatch=monkeypatch)
    r = c.get("/admin/requests")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "<title>vLLM requests</title>" in r.text


def test_list_needs_token(engine, monkeypatch):
    c = make_client(engine, monkeypatch=monkeypatch)
    assert c.get("/admin/requests/api").status_code == 401
    assert c.get("/admin/requests/api", headers={"Authorization": "Bearer x"}).status_code == 401


def test_no_token_configured_refuses(engine, monkeypatch):
    c = make_client(engine, token=None, monkeypatch=monkeypatch)
    assert c.get("/admin/requests/api", headers=AUTH).status_code == 503
    assert c.post("/admin/requests/api/a-int/cancel", headers=AUTH).status_code == 503


def test_list(engine, monkeypatch):
    engine.add("a")
    engine.step("a", 3, ts=5.0)
    c = make_client(engine, monkeypatch=monkeypatch)
    body = c.get("/admin/requests/api", headers=AUTH).json()
    assert [r["request_id"] for r in body["requests"]] == ["a"]
    assert body["requests"][0]["output_tokens"] == 3


def test_cancel_aborts_and_removes(engine, monkeypatch):
    engine.add("a")
    engine.add("b")
    c = make_client(engine, monkeypatch=monkeypatch)
    r = c.post("/admin/requests/api/a-int/cancel", headers=AUTH)
    assert r.status_code == 200
    assert engine.aborted == ["a-int"]
    ids = [x["id"] for x in c.get("/admin/requests/api", headers=AUTH).json()["requests"]]
    assert ids == ["b-int"]


def test_cancel_unknown_is_404(engine, monkeypatch):
    c = make_client(engine, monkeypatch=monkeypatch)
    assert c.post("/admin/requests/api/nope/cancel", headers=AUTH).status_code == 404
    assert engine.aborted == []


def test_cancel_needs_token(engine, monkeypatch):
    engine.add("a")
    c = make_client(engine, monkeypatch=monkeypatch)
    assert c.post("/admin/requests/api/a-int/cancel").status_code == 401
    assert engine.aborted == []


def test_no_engine_is_503(monkeypatch):
    c = make_client(None, monkeypatch=monkeypatch)
    assert c.get("/admin/requests/api", headers=AUTH).status_code == 503
