from backend.providers import build_provider_request, extract_delta
from backend.db import init_db, add_memory, list_memories, delete_memory


def test_build_gemini_request():
    req = build_provider_request(
        {"provider": "gemini", "apiKey": "k", "model": "gemini-3.5-flash-lite"},
        [{"role": "user", "content": "Hi"}],
        "Be Sathi",
    )
    assert req["format"] == "gemini"
    assert "gemini-3.5-flash-lite:streamGenerateContent" in req["url"]
    assert req["body"]["systemInstruction"]["parts"][0]["text"] == "Be Sathi"


def test_extract_delta():
    assert extract_delta("openai", {"choices": [{"delta": {"content": "Yo"}}]}) == "Yo"
    assert extract_delta("gemini", {"candidates": [{"content": {"parts": [{"text": "Hi"}]}}]}) == "Hi"
    assert extract_delta("ollama", {"message": {"content": "Hey"}}) == "Hey"


def test_sqlite_memory_crud():
    init_db()
    item = add_memory("User likes chai")
    all_items = list_memories()
    assert any(m["id"] == item["id"] for m in all_items)
    assert delete_memory(item["id"]) is True


def test_coding_scaffold_and_path_guard(tmp_path):
    from backend.automation_engine import scaffold_app, safe_workspace_path
    import pytest

    res = scaffold_app("demo-app", "html-tailwind")
    assert res["ok"] is True
    with pytest.raises(ValueError):
        safe_workspace_path("../../outside.txt")


def test_video_scaffolder_all_engines():
    from backend.video_tools import scaffold_video_project

    for eng in ("hyperframes", "remotion", "manim", "moneyprinter"):
        res = scaffold_video_project(eng, f"test-{eng}", "AI Explainer")
        assert res["ok"] is True
        assert res["engine"] == eng


def test_screen_agent_dry_run_and_info():
    from backend.screen_agent import get_screen_info, perform_gui_action

    info = get_screen_info()
    assert info["ok"] is True
    assert info["width"] > 0 and info["height"] > 0
    dry = perform_gui_action("click", x=100, y=200, dry_run=True)
    assert dry["ok"] is True
    assert dry["mode"] == "dry_run"


def test_approval_guard_cannot_be_bypassed_and_secrets_stay_masked(tmp_path):
    from backend.mcp_guard import McpGuard
    from backend.vault import ApiKeyVault
    from backend.activity_log import log_activity, list_activity, undo_activity
    from backend.db import add_memory, list_memories, wipe_all_memories

    # 1. Tool approval cannot be bypassed
    guard = McpGuard(tmp_path / "mcp.json")
    for risky in ("shell", "delete_file", "send_email"):
        res = guard.evaluate_tool_call("pc", risky, {}, approved=False)
        assert res["ok"] is False and res["requires_approval"] is True

    # 2. Memory CRUD + wipe + Activity Undo
    m = add_memory("Temporary note")
    entry = log_activity("remember", "Saved note", "done", "ok", "memory", m["id"])
    assert any(a["id"] == entry["id"] for a in list_activity())
    undo_res = undo_activity(entry["id"])
    assert undo_res["ok"] is True
    assert not any(x["id"] == m["id"] for x in list_memories())
    wipe_all_memories()

    # 3. Secrets are masked in vault summary
    v = ApiKeyVault(tmp_path / "vault.json")
    summary = v.set_key("openai", "sk-supersecret-998877", enabled=True)
    assert "supersecret" not in str(summary)
    assert summary["masked_key"].endswith("8877")


def test_jarvis_direct_intent_router():
    from backend.jarvis_router import handle_direct_jarvis_intent

    r1 = handle_direct_jarvis_intent("yaad rakhna mujhe black coffee pasand hai")
    assert r1 is not None and r1["handled"] is True
    r2 = handle_direct_jarvis_intent("yaad rakhna secret password", memory_paused=True)
    assert r2 is None


def test_workflows_and_excel_tools():
    from backend.workflows import save_workflow, list_workflows, delete_workflow
    from backend.wake_word import check_wake_word_support
    from backend.excel_tools import summarize_excel, create_pivot_and_chart
    from backend.automation_engine import safe_workspace_path
    import openpyxl

    wf = save_workflow("open_notes", [{"action": "move", "x": 10, "y": 20}])
    assert any(w["id"] == wf["id"] for w in list_workflows())
    assert delete_workflow(wf["id"]) is True

    wk = check_wake_word_support()
    assert wk["wake_phrase"] == "hey sathi"

    xlsx_path = safe_workspace_path("excel/sample_sales.xlsx")
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Category", "Amount"])
    ws.append(["Tea", 100])
    ws.append(["Coffee", 250])
    wb.save(xlsx_path)

    summary = summarize_excel("excel/sample_sales.xlsx")
    assert summary["rows"] == 2
    assert summary["numeric_totals"]["Amount"] == 350.0

    piv = create_pivot_and_chart("excel/sample_sales.xlsx", "Category", "Amount", "excel/sample_pivot.xlsx")
    assert piv["ok"] is True and piv["groups"] == 2
