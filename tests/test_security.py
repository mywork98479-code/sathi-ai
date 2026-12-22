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


def test_raw_approved_boolean_rejected_and_ssrf_blocked():
    from backend.providers import build_provider_request

    # Sending approved=True without an action-scoped approval_token MUST still be 403
    r = client.post(
        "/api/automation/shell",
        json={"command": "echo bypass", "approved": True},
        headers=AUTH,
    )
    assert r.status_code == 403

    # /api/mcp/evaluate is honest (does not execute external MCP servers)
    ev = client.post("/api/mcp/evaluate", json={"server": "fs", "tool": "read_file"}, headers=AUTH)
    assert ev.status_code == 200
    assert ev.json()["status"] == "policy_evaluated"
    assert ev.json()["executed"] is False

    # SSRF baseUrl validation
    with pytest.raises(ValueError):
        build_provider_request({"provider": "openai", "baseUrl": "http://169.254.169.254/latest"}, [])


def test_shell_blocks_powershell_remove_item_and_gui_type_requires_text():
    from backend.automation_engine import run_approved_shell
    from backend.screen_agent import perform_gui_action

    blocked = run_approved_shell("Remove-Item -Recurse -Force ./workspace")
    assert blocked["ok"] is False
    assert "destructive" in blocked["error"].lower()

    empty_type = perform_gui_action("type", text="", dry_run=False)
    assert empty_type["ok"] is False
    dry_type = perform_gui_action("type", text="Namaste", dry_run=True)
    assert dry_type["ok"] is True and dry_type["text"] == "Namaste"


def test_excel_upload_sheet_selection_and_workflow_replay_guard():
    import io
    import openpyxl

    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Jan"
    ws1.append(["Item", "Qty"])
    ws1.append(["Pen", 5])
    ws2 = wb.create_sheet("Feb")
    ws2.append(["Item", "Qty"])
    ws2.append(["Book", 12])
    buf = io.BytesIO()
    wb.save(buf)

    up = client.post(
        "/api/excel/upload",
        files={"file": ("sales.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=AUTH,
    )
    assert up.status_code == 200
    rel = up.json()["rel_path"]

    summ = client.post("/api/excel/summarize", json={"path": rel, "sheet_name": "Feb"}, headers=AUTH)
    assert summ.status_code == 200
    data = summ.json()
    assert data["sheets"] == ["Jan", "Feb"]
    assert data["numeric_totals"]["Qty"] == 12.0
    assert "natural_summary" in data and "1 rows" in data["natural_summary"]

    # Workflow replay must require approval
    wf = client.post("/api/workflows/record", json={"name": "t1", "steps": [{"action": "move", "x": 1, "y": 2}]}, headers=AUTH).json()
    assert client.post(f"/api/workflows/{wf['id']}/replay", json={}, headers=AUTH).status_code == 403
