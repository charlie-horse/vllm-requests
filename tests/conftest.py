# SPDX-License-Identifier: Apache-2.0
"""Fixtures that drive vLLM's real OutputProcessor on CPU (no model, no GPU)."""

from __future__ import annotations

import time

import pytest
from vllm import SamplingParams
from vllm.v1.engine import (
    EngineCoreEvent,
    EngineCoreEventType,
    EngineCoreOutput,
    EngineCoreRequest,
)
from vllm.v1.engine.output_processor import OutputProcessor, RequestOutputCollector
from vllm.v1.metrics.stats import IterationStats
from vllm.sampling_params import RequestOutputKind


class Engine:
    """Stand-in for AsyncLLM: the real OutputProcessor plus `abort`."""

    def __init__(self) -> None:
        self.output_processor = OutputProcessor(None, collect_stats=True)
        self.aborted: list[str] = []

    def add(self, req_id: str, prompt_len: int = 8, max_tokens: int = 64,
            arrival: float | None = None) -> None:
        request = EngineCoreRequest(
            request_id=req_id + "-int",
            external_req_id=req_id,
            prompt_token_ids=list(range(prompt_len)),
            mm_features=None,
            sampling_params=SamplingParams(
                max_tokens=max_tokens, detokenize=False,
                output_kind=RequestOutputKind.DELTA,
            ),
            pooling_params=None,
            arrival_time=time.time() if arrival is None else arrival,
            lora_request=None,
            cache_salt=None,
            data_parallel_rank=None,
        )
        queue = RequestOutputCollector(RequestOutputKind.DELTA, request.request_id)
        self.output_processor.add_request(request, None, queue=queue)

    def step(self, req_id: str, tokens: int, ts: float) -> None:
        """The engine sends `tokens` new tokens for `req_id` at monotonic `ts`."""
        events = [
            EngineCoreEvent(type=EngineCoreEventType.QUEUED, timestamp=ts - 1),
            EngineCoreEvent(type=EngineCoreEventType.SCHEDULED, timestamp=ts - 0.5),
        ]
        out = EngineCoreOutput(
            request_id=req_id + "-int", new_token_ids=[1] * tokens, events=events,
        )
        self.output_processor.process_outputs(
            [out], engine_core_timestamp=ts, iteration_stats=IterationStats(),
        )

    async def abort(self, request_id: str, internal: bool = False) -> None:
        self.output_processor.abort_requests([request_id], internal)
        self.aborted.append(request_id)


@pytest.fixture
def engine() -> Engine:
    return Engine()
