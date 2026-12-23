# Using the plugin

vLLM loads *endpoint plugins* (add-ons that add HTTP routes) only when they
are named in the `VLLM_PLUGINS` environment variable. This plugin's name and
routes are in [`vllm_requests/plugin.py`](../vllm_requests/plugin.py).

## Turn it on

1. Put the package on the server's `PYTHONPATH`. The flake's default
   package is a directory built for that
   ([`nix/package.nix`](../nix/package.nix)).
2. Add `requests` to `VLLM_PLUGINS`. When the variable is set, vLLM loads
   only the plugins it names, so keep the names already in it.
3. Give the server an admin token: a file path in
   `VLLM_REQUESTS_TOKEN_FILE` (preferred, for example a systemd credential),
   or the token itself in `VLLM_REQUESTS_TOKEN`. Without a token the API
   answers 503 and does nothing.
4. Restart vLLM. Its log shows `Loaded endpoint plugin requests`.

## NixOS module

The flake's `nixosModules.default` does steps 1 and 3 for a vLLM systemd
service that already runs on the host. Options:
[`nix/module.nix`](../nix/module.nix).

1. Import the module and set `services.vllm-requests.enable = true`.
2. Set `tokenFile` to a file holding the token (for example a sops
   secret). The unit reads it as a systemd credential.
3. Set `unit` if the service is not called `vllm`.
4. Add `requests` to that service's `VLLM_PLUGINS`. The build fails if it
   is missing.

The service's `vllm` must be a wrapper that prefixes its own `PYTHONPATH`
(as vllm-sm70's does), so the plugin's entry is added after it.

## Rules

- Reach the routes only over a private network. Never publish them.
- Keep the token out of git, unit files and command lines. In this
  project's flake it is a sops secret.

## Use the page

1. Open `/admin/requests` on the vLLM server's port in a browser.
2. Enter the admin token once. The browser keeps it in local storage.
3. The list refreshes every second while the page is visible.
4. **Cancel** stops that request and frees its GPU memory. Its client gets
   a normal end of response with the finish reason `abort`.

A request shows `pending` until its first output token. That covers both
waiting in the queue and reading the prompt (*prefill*). *KV tokens* is
prompt plus output tokens: roughly how much of the KV cache (the GPU memory
that holds each request's context) the request uses.

## Use the API

Send `Authorization: Bearer <token>` with each call.

- `GET /admin/requests/api` lists the running requests.
- `POST /admin/requests/api/<id>/cancel` cancels one. `<id>` is the row's
  `id` field (vLLM's internal id), not `request_id`.
