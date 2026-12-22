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
