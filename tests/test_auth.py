# SPDX-License-Identifier: Apache-2.0
from vllm_requests.auth import authorized, load_token


def test_token_from_file_wins(tmp_path):
    f = tmp_path / "token"
    f.write_text("from-file\n")
    env = {"VLLM_REQUESTS_TOKEN_FILE": str(f), "VLLM_REQUESTS_TOKEN": "from-env"}
    assert load_token(env) == "from-file"


def test_token_from_env():
    assert load_token({"VLLM_REQUESTS_TOKEN": " t "}) == "t"


def test_no_token():
    assert load_token({}) is None
    assert load_token({"VLLM_REQUESTS_TOKEN": "  "}) is None


def test_authorized():
    assert authorized("Bearer s3cret", "s3cret")
    assert not authorized("Bearer wrong", "s3cret")
    assert not authorized("s3cret", "s3cret")
    assert not authorized(None, "s3cret")
    assert not authorized("Bearer ", "s3cret")
