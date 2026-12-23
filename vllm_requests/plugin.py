# SPDX-License-Identifier: Apache-2.0
"""The `vllm.endpoint_plugins` entry point: routes for the request manager.

GET  /admin/requests                    the web page (holds no data itself)
GET  /admin/requests/api                every running request, as JSON
POST /admin/requests/api/{id}/cancel    abort one request by its internal id

The API routes need `Authorization: Bearer <token>` (see auth.py) and answer
503 when the server has no token configured.
"""

from __future__ import annotations

import time
from importlib.resources import files
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse

from . import __version__
from .auth import authorized, load_token
from .snapshot import snapshot

PREFIX = "/admin/requests"


def _require(request: Request) -> Any:
    """The engine client, after the token check."""
    state = request.app.state
    token = getattr(state, "vllm_requests_token", None)
    if token is None:
        raise HTTPException(503, "request manager has no token configured")
    if not authorized(request.headers.get("authorization"), token):
        raise HTTPException(401, "bad or missing token")
    engine = getattr(state, "vllm_requests_engine", None)
    if engine is None:
        raise HTTPException(503, "this server has no engine")
    return engine


def _model_name(engine: Any) -> str | None:
    cfg = getattr(engine, "model_config", None)
    name = getattr(cfg, "served_model_name", None)
    if isinstance(name, (list, tuple)):
        name = name[0] if name else None
    return name


class RequestsPlugin:
    name = "requests"
    required_tasks: tuple[str, ...] | None = ("generate",)

    def attach_router(self, app: FastAPI) -> None:
        page = files(__package__).joinpath("page.html").read_text()

        @app.get(PREFIX, include_in_schema=False)
        async def requests_page() -> HTMLResponse:
            return HTMLResponse(page, headers={"Cache-Control": "no-store"})

        @app.get(PREFIX + "/api")
        async def list_requests(request: Request) -> dict[str, Any]:
            engine = _require(request)
            states = engine.output_processor.request_states.values()
            return {
                "model": _model_name(engine),
                "time": time.time(),
                "version": __version__,
                "requests": snapshot(states),
            }

        @app.post(PREFIX + "/api/{request_id}/cancel")
        async def cancel_request(request_id: str, request: Request) -> dict[str, Any]:
            engine = _require(request)
            if request_id not in engine.output_processor.request_states:
                raise HTTPException(404, "no running request with that id")
            await engine.abort(request_id, internal=True)
            return {"cancelled": request_id}

    async def init_state(self, engine_client: Any, state: Any, args: Any) -> None:
        state.vllm_requests_engine = engine_client
        state.vllm_requests_token = load_token()
