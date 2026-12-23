# SPDX-License-Identifier: Apache-2.0
"""Bearer-token check for the plugin's API routes."""

from __future__ import annotations

import hmac
import os
from pathlib import Path

TOKEN_FILE_ENV = "VLLM_REQUESTS_TOKEN_FILE"
TOKEN_ENV = "VLLM_REQUESTS_TOKEN"


def load_token(env: dict[str, str] | None = None) -> str | None:
    """The admin token: from the file named in VLLM_REQUESTS_TOKEN_FILE,
    else from VLLM_REQUESTS_TOKEN. None when neither is set or both are empty.
    """
    env = os.environ if env is None else env
    path = env.get(TOKEN_FILE_ENV)
    if path:
        token = Path(path).read_text().strip()
    else:
        token = env.get(TOKEN_ENV, "").strip()
    return token or None


def authorized(header: str | None, token: str) -> bool:
    """True when `header` is exactly `Bearer <token>`."""
    if not header or not header.startswith("Bearer "):
        return False
    return hmac.compare_digest(header[len("Bearer "):].encode(), token.encode())
