# Checks

## Unit tests (CPU)

The tests run vLLM's real request bookkeeping with no model and no GPU.
They need the same vLLM release that vllm-sm70 serves; CI installs it
([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)).

1. Install CPU torch, the vLLM wheel and vLLM's Python requirements as CI
   does.
2. `pip install --no-deps -e .`
3. `python -m pytest -q`

`nix flake check` builds the package and checks its entry point.

## Check on a real server

Run this after a change to the routes or to how requests are read, and
after a vLLM version change.

1. Start vLLM with the plugin turned on ([usage.md](usage.md)).
2. Send a long request, for example 2000 output tokens with streaming.
3. `GET /admin/requests/api` lists it, and its `output_tokens` grows.
4. Cancel it. The stream ends with finish reason `abort`, and the list is
   empty again.
5. vLLM's `/metrics` shows `vllm:num_requests_running` back at 0 and the
   KV cache usage back at its idle value.
