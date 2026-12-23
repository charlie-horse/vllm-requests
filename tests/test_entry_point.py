# SPDX-License-Identifier: Apache-2.0
"""vLLM itself finds and gates the plugin through its entry point."""

from vllm.plugins import load_endpoint_plugins

from vllm_requests.plugin import RequestsPlugin


def test_loaded_when_allowlisted(monkeypatch):
    monkeypatch.setenv("VLLM_PLUGINS", "requests")
    plugins = load_endpoint_plugins(("generate",))
    assert [type(p) for p in plugins] == [RequestsPlugin]


def test_not_loaded_without_allowlist(monkeypatch):
    monkeypatch.delenv("VLLM_PLUGINS", raising=False)
    assert load_endpoint_plugins(("generate",)) == []


def test_skipped_on_pooling_servers(monkeypatch):
    monkeypatch.setenv("VLLM_PLUGINS", "requests")
    assert load_endpoint_plugins(("embed",)) == []
