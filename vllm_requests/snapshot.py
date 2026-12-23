# SPDX-License-Identifier: Apache-2.0
"""Turn vLLM's in-memory request table into plain rows for the API.

The table is `AsyncLLM.output_processor.request_states`: one `RequestState`
per running request, keyed by its internal id. Rows never contain prompt
or output text.
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

PENDING = "pending"  # no output token yet: queued, or still in prefill
GENERATING = "generating"


def _output_tokens(state: Any) -> int:
    stats = getattr(state, "stats", None)
    if stats is not None:
        return int(stats.num_generation_tokens)
    detok = getattr(state, "detokenizer", None)
    if detok is not None:
        return int(detok.num_output_tokens())
    return 0


def row(state: Any, now: float) -> dict[str, Any]:
    """One request as a JSON-ready dict. `now` is wall-clock seconds."""
    stats = getattr(state, "stats", None)
    out = _output_tokens(state)
    prompt = int(state.prompt_len or 0)
    parent = getattr(state, "parent_req", None)

    age = ttft = tps = None
    preemptions = 0
    status = PENDING if out == 0 else GENERATING
    if stats is not None:
        preemptions = int(stats.num_preemptions)
        if stats.arrival_time:
            age = max(0.0, now - stats.arrival_time)
        if stats.first_token_latency:
            ttft = stats.first_token_latency
        # Both timestamps come from the engine's monotonic clock.
        span = stats.last_token_ts - stats.first_token_ts
        if out > 1 and span > 0:
            tps = (out - 1) / span

    return {
        "id": state.request_id,
        "request_id": state.external_req_id,
        "parent_id": parent.request_id if parent is not None else None,
        "status": status,
        "prompt_tokens": prompt,
        "output_tokens": out,
        "max_tokens": state.max_tokens_param,
        "cached_tokens": int(state.num_cached_tokens or 0),
        # Tokens held in the KV cache, roughly: prompt plus output so far.
        "kv_tokens": prompt + out,
        "preemptions": preemptions,
        "age_s": age,
        "ttft_s": ttft,
        "tokens_per_s": tps,
        "lora": state.lora_name,
        "temperature": state.temperature,
        "top_p": state.top_p,
    }


def snapshot(states: Iterable[Any], now: float | None = None) -> list[dict[str, Any]]:
    """Rows for every request, oldest first."""
    now = time.time() if now is None else now
    rows = [row(s, now) for s in list(states)]
    rows.sort(key=lambda r: -(r["age_s"] or 0.0))
    return rows
