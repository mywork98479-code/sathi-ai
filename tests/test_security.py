from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.main import API_TOKEN, app
from backend.automation_engine import safe_workspace_path
from backend.db import add_memory, list_memories, toggle_memory_prompt
from backend.vault import redact_secrets

client = TestClient(app)
AUTH = {"x-sathi-token": API_TOKEN}


def test_api_token_and_origin_enforcement():
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/memories").status_code == 401
    assert client.get("/api/memories", headers={"x-sathi-token": "wrong"}).status_code == 401
    assert client.get("/api/memories", headers={**AUTH, "origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/memories", headers=AUTH).status_code == 200


def test_backend_approval_cannot_be_bypassed():
    # Direct calls without approval must return 403
    assert client.post("/api/coding/scaffold", json={"name": "evil", "template": "html-tailwind"}, headers=AUTH).status_code == 403
    assert client.post("/api/video/scaffold", json={"engine": "hyperframes", "title": "v"}, headers=AUTH).status_code == 403
    assert client.post("/api/screen/capture", json={}, headers=AUTH).status_code == 403
    assert client.post("/api/automation/shell", json={"command": "echo hi"}, headers=AUTH).status_code == 403

    # Action-scoped approval token allows only the exact approved action
    tok_res = client.post(
        "/api/approvals/issue",
        json={"tool": "scaffold_app", "args": {"name": "ok-app", "template": "html-tailwind"}, "scope": "once"},
        headers=AUTH,
    )
    token = tok_res.json()["approval_token"]
    ok = client.post(
        "/api/coding/scaffold",
        json={"name": "ok-app", "template": "html-tailwind", "approval_token": token},
        headers=AUTH,
    )
    assert ok.status_code == 200


def test_upload_magic_bytes_and_size_limits():
    bad_img = client.post("/api/avatar/upload", files={"file": ("fake.png", b"NOT_A_PNG", "image/png")}, headers=AUTH)
    assert bad_img.status_code == 400

    big_img = client.post("/api/avatar/upload", files={"file": ("big.png", b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 10), "image/png")}, headers=AUTH)
    assert big_img.status_code == 413

    bad_audio = client.post("/api/voice/sample", files={"file": ("fake.wav", b"NOT_WAV", "audio/wav")}, headers=AUTH)
    assert bad_audio.status_code == 400


def test_path_escape_and_secret_redaction_and_memory_toggle():
    with pytest.raises(ValueError):
        safe_workspace_path("../../outside.txt")
    assert "sk-1234567890abcdef" not in redact_secrets("Error using sk-1234567890abcdef")

    m = add_memory("Private preference")
    assert toggle_memory_prompt(m["id"]) is True
    items = {x["id"]: x for x in list_memories()}
    assert items[m["id"]]["include_in_prompt"] is False
