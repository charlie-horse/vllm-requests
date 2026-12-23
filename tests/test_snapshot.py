# SPDX-License-Identifier: Apache-2.0
import time

from vllm_requests.snapshot import GENERATING, PENDING, snapshot


def test_new_request_is_pending(engine):
    engine.add("a", prompt_len=10, max_tokens=50)
    (r,) = snapshot(engine.output_processor.request_states.values())
    assert r["request_id"] == "a"
    assert r["id"] == "a-int"
    assert r["status"] == PENDING
    assert r["prompt_tokens"] == 10
    assert r["output_tokens"] == 0
    assert r["max_tokens"] == 50
    assert r["tokens_per_s"] is None


def test_generating_request_counts_tokens_and_speed(engine):
    engine.add("a", prompt_len=10)
    engine.step("a", 1, ts=100.0)
    engine.step("a", 4, ts=101.0)
    (r,) = snapshot(engine.output_processor.request_states.values())
    assert r["status"] == GENERATING
    assert r["output_tokens"] == 5
    assert r["kv_tokens"] == 15
    # 4 tokens after the first, over 1 s of engine time.
    assert r["tokens_per_s"] == 4.0


def test_rows_hold_no_text(engine):
    engine.add("a")
    engine.step("a", 2, ts=10.0)
    (r,) = snapshot(engine.output_processor.request_states.values())
    assert not {"prompt", "text", "prompt_token_ids"} & r.keys()


def test_oldest_first(engine):
    now = time.time()
    engine.add("new", arrival=now - 1)
    engine.add("old", arrival=now - 30)
    rows = snapshot(engine.output_processor.request_states.values(), now=now)
    assert [r["request_id"] for r in rows] == ["old", "new"]
    assert abs(rows[0]["age_s"] - 30) < 1e-6


def test_empty():
    assert snapshot([]) == []
