# vllm-requests: see and cancel running vLLM requests

A vLLM endpoint plugin (`vllm_requests/`) that adds a request list, a cancel
action and a web page to vLLM's API server, packaged as a Nix flake.
`AGENTS.md` is a symlink to this file. How everything works:
[docs/README.md](docs/README.md).

## Access

- Host access (SSH, sudo) follows the flake
  repo's [CLAUDE.md](https://github.com/charlie-horse/flake/blob/main/CLAUDE.md#access).
- SSH to the hosts and GPU runs only when the user has allowed it for the
  task.
- Never put IPs, tailnet names, passwords or tokens in code, logs, docs or a
  PR.

## Changes

- All work goes on a branch and a PR to `main`; nobody merges their own PR.
- CI (`.github/workflows/ci.yml`) is the gate for merging: CPU unit tests
  against the vLLM release vllm-sm70 serves, and `nix flake check`. Run what
  it runs for the parts you changed before pushing.
- Unit tests drive vLLM's real request objects, never copies of them.

## Documentation policy

Same rules as vllm-sm70's
[CLAUDE.md](https://github.com/charlie-horse/vllm-sm70/blob/main/CLAUDE.md#documentation-policy):
docs say only how the code works now, in plain language; the code is the
source of truth; no history, plans, rationale or TODOs; a comment is at most
15 lines; docs change in the same PR as the code.
