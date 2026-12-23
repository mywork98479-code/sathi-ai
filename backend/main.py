import hmac
import json
import os
import secrets
from pathlib import Path
from typing import Any
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import PORT, setup_logging
from .activity_log import init_activity_table, list_activity, log_activity, undo_activity
from .avatar_engine import delete_saved_avatar, get_saved_avatar_path, save_uploaded_avatar
from .automation_engine import run_approved_shell, scaffold_app, write_project_file
from .excel_tools import create_pivot_and_chart, save_uploaded_excel, summarize_excel
from .screen_agent import capture_screen_png, get_screen_info, perform_gui_action
from .video_tools import check_video_prerequisites, scaffold_video_project
from .jarvis_router import handle_direct_jarvis_intent
from .mcp_guard import McpGuard
from .vault import ApiKeyVault, redact_secrets
from .wake_word import check_wake_word_support
from .workflows import (
    delete_workflow,
    get_workflow,
    init_workflows_table,
    list_workflows,
    save_workflow,
    start_live_recording,
    stop_live_recording,
)
from .db import (
    DATA_DIR,
    add_memory,
    add_reminder,
    delete_memory,
    delete_reminder,
    init_db,
    list_memories,
    list_reminders,
    load_settings,
    save_settings,
    toggle_memory_prompt,
    toggle_reminder,
    update_memory,
    wipe_all_memories,
)
from .providers import stream_chat_completion
from .tools_engine import open_local_app, search_local_files, web_search
from .voice_engine import (
    VOICE_PRESETS,
    check_voicestudio_health,
    delete_voice_sample,
    save_voice_sample,
    synthesize_edge_tts,
    synthesize_openai_tts,
    synthesize_voicestudio_tts,
    transcribe_with_cloud_or_local,
)

init_db()
init_activity_table()
init_workflows_table()
setup_logging()

API_TOKEN = os.getenv("SATHI_API_TOKEN") or secrets.token_urlsafe(32)
ALLOWED_ORIGINS = {
    f"http://127.0.0.1:{PORT}",
    f"http://localhost:{PORT}",
    "http://127.0.0.1:3001",
    "http://localhost:3001",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}

app = FastAPI(title="Sathi AI (Jarvis-Her Backend)", version="2.0.0")
DIST_DIR = Path(__file__).resolve().parent.parent / "dist"
vault = ApiKeyVault(DATA_DIR / "vault.json")
mcp_guard = McpGuard(Path(__file__).resolve().parent.parent / "mcp_servers.json")


@app.middleware("http")
async def local_api_auth_middleware(request: Request, call_next):
    host_hdr = (request.headers.get("host") or "").split(":")[0].lower()
    if host_hdr and host_hdr not in ("127.0.0.1", "localhost", "testserver"):
        return JSONResponse(status_code=403, content={"error": "Host not allowed"})
    path = request.url.path
    if path.startswith("/api/"):
        origin = request.headers.get("origin", "")
        if origin and origin not in ALLOWED_ORIGINS:
            return JSONResponse(status_code=403, content={"error": "Origin not allowed"})
        if path not in ("/api/health", "/api/avatar/current"):
            token = request.headers.get("x-sathi-token", "")
            if not token or not hmac.compare_digest(token, API_TOKEN):
                return JSONResponse(status_code=401, content={"error": "Unauthorized local API request"})
    return await call_next(request)


def _resolve_provider_config(cfg: dict[str, Any]) -> dict[str, Any]:
    out = dict(cfg)
    prov = str(out.get("provider") or "gemini")
    if not str(out.get("apiKey") or "").strip():
        sec = vault.get_secret(prov)
        if sec:
            out["apiKey"] = sec["api_key"]
            if sec.get("base_url"):
                out["baseUrl"] = sec["base_url"]
            if sec.get("model"):
                out["model"] = sec["model"]
    return out


def _require_approval(server: str, tool: str, args: dict[str, Any], body: dict[str, Any]) -> None:
    guard = mcp_guard.verify_action(
        server,
        tool,
        args,
        approval_token=str(body.get("approval_token") or ""),
        approved=False,
    )
    if not guard.get("ok"):
        raise HTTPException(status_code=403, detail=guard)


class ChatMsgModel(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    config: dict[str, Any]
    messages: list[ChatMsgModel]
    systemPrompt: str = ""


class TestConnectionRequest(BaseModel):
    config: dict[str, Any]


class TtsRequest(BaseModel):
    text: str
    mode: str = "edge"
    preset: str = "swara-sweet"
    apiKey: str = ""
    baseUrl: str = "https://api.openai.com/v1"
    openaiVoice: str = "nova"
    voicestudioUrl: str = "http://127.0.0.1:7860"


class TextBody(BaseModel):
    text: str


class ToolRunRequest(BaseModel):
    tool: str
    arg: str = ""


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "service": "sathi-ai-fastapi", "version": "2.0.0"}


@app.websocket("/ws/avatar")
async def ws_avatar(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        await websocket.send_json({"state": "idle", "emotion": "caring"})
        while True:
            msg = await websocket.receive_json()
            await websocket.send_json(msg)
    except WebSocketDisconnect:
        pass


@app.get("/api/diagnostics")
def diagnostics() -> dict[str, Any]:
    vid = check_video_prerequisites()
    has_avatar = get_saved_avatar_path() is not None
    has_voice_sample = any(DATA_DIR.glob("voice_sample*"))
    return {
        "ok": True,
        "backend": "sathi-ai-fastapi",
        "data_dir": str(DATA_DIR),
        "ffmpeg": vid["ffmpeg"],
        "node": vid["node"],
        "has_custom_avatar": has_avatar,
        "has_voice_sample": has_voice_sample,
    }


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    return load_settings()


@app.post("/api/settings")
def post_settings(payload: dict[str, Any]) -> dict[str, Any]:
    return save_settings(payload)


@app.post("/api/chat")
async def chat_stream(req: ChatRequest, request: Request) -> StreamingResponse:
    resolved_cfg = _resolve_provider_config(req.config)
    capped_msgs = [{"role": m.role, "content": m.content[:8000]} for m in req.messages[-16:]]

    async def event_gen():
        try:
            async for token in stream_chat_completion(
                resolved_cfg, capped_msgs, req.systemPrompt[:8000]
            ):
                if await request.is_disconnected():
                    break
                yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'message': redact_secrets(str(exc))})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.post("/api/test-connection")
async def test_connection(req: TestConnectionRequest) -> dict[str, Any]:
    resolved_cfg = _resolve_provider_config(req.config)
    try:
        sample = ""
        async for token in stream_chat_completion(
            resolved_cfg,
            [{"role": "user", "content": 'Say "ok" in one word.'}],
            "Reply concisely.",
        ):
            sample += token
        return {"ok": True, "sample": sample.strip()[:60]}
    except Exception as exc:
        return {"ok": False, "error": redact_secrets(str(exc))}


@app.get("/api/voice/presets")
def voice_presets() -> dict[str, Any]:
    return VOICE_PRESETS


@app.get("/api/voicestudio/status")
async def voicestudio_status(url: str = "http://127.0.0.1:7860") -> dict[str, Any]:
    return await check_voicestudio_health(url)


@app.post("/api/tts")
async def tts(req: TtsRequest) -> Response:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Missing text")
    try:
        if req.mode == "openai" and req.apiKey.strip():
            audio = await synthesize_openai_tts(
                req.text, req.apiKey, req.baseUrl, req.openaiVoice
            )
        elif req.mode == "voicestudio":
            audio = await synthesize_voicestudio_tts(
                req.text, req.voicestudioUrl, req.preset
            )
        else:
            audio = await synthesize_edge_tts(req.text, req.preset)
        return Response(content=audio, media_type="audio/mpeg")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/voice/sample")
async def upload_voice_sample(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    try:
        saved = save_voice_sample(raw, Path(file.filename or "sample.wav").suffix or ".wav")
    except ValueError as exc:
        status = 413 if "exceeds" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc))
    return {"ok": True, "path": str(saved), "bytes": len(raw)}


@app.post("/api/voice/stt")
async def stt(
    file: UploadFile = File(...),
    language: str = Form("en"),
    provider: str = Form(""),
    apiKey: str = Form(""),
    baseUrl: str = Form(""),
    model: str = Form("gemini-3.5-flash-lite"),
) -> dict[str, Any]:
    raw = await file.read()
    mime = file.content_type or "audio/webm"
    sec = vault.get_secret(provider) if (provider and not apiKey.strip()) else None
    res = await transcribe_with_cloud_or_local(
        raw,
        mime_type=mime,
        provider=provider,
        api_key=apiKey or (sec["api_key"] if sec else ""),
        base_url=baseUrl or (sec.get("base_url", "") if sec else ""),
        model=model or (sec.get("model", "") if sec else "gemini-3.5-flash-lite"),
        language=language,
    )
    if res.get("error"):
        res["error"] = redact_secrets(str(res["error"]))
    return res


@app.post("/api/avatar/upload")
async def upload_avatar(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    try:
        saved = save_uploaded_avatar(raw, file.filename or "avatar.png")
    except ValueError as exc:
        status = 413 if "exceeds" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc))
    return {"ok": True, "url": "/api/avatar/current", "filename": saved.name}


@app.delete("/api/voice/sample")
def api_delete_voice_sample() -> dict[str, Any]:
    return {"ok": delete_voice_sample()}


@app.delete("/api/avatar/current")
def api_delete_avatar() -> dict[str, Any]:
    return {"ok": delete_saved_avatar()}


@app.get("/api/avatar/current")
def current_avatar():
    p = get_saved_avatar_path()
    if not p:
        raise HTTPException(status_code=404, detail="No custom avatar uploaded")
    return FileResponse(p)


@app.delete("/api/memories")
def api_wipe_memories() -> dict[str, Any]:
    count = wipe_all_memories()
    log_activity("memory_wipe", f"Wiped {count} memories", "done", "All memories cleared")
    return {"ok": True, "deleted": count}


@app.get("/api/memories")
def api_list_memories() -> list[dict[str, Any]]:
    return list_memories()


@app.post("/api/memories")
def api_add_memory(body: TextBody) -> dict[str, Any]:
    return add_memory(body.text)


@app.put("/api/memories/{mem_id}")
def api_update_memory(mem_id: str, body: TextBody) -> dict[str, Any]:
    return {"ok": update_memory(mem_id, body.text)}


@app.post("/api/memories/{mem_id}/toggle-prompt")
def api_toggle_memory_prompt(mem_id: str) -> dict[str, Any]:
    return {"ok": toggle_memory_prompt(mem_id)}


@app.delete("/api/memories/{mem_id}")
def api_delete_memory(mem_id: str) -> dict[str, Any]:
    return {"ok": delete_memory(mem_id)}


@app.get("/api/reminders")
def api_list_reminders() -> list[dict[str, Any]]:
    return list_reminders()


@app.post("/api/reminders")
def api_add_reminder(body: TextBody) -> dict[str, Any]:
    return add_reminder(body.text)


@app.post("/api/reminders/{rem_id}/toggle")
def api_toggle_reminder(rem_id: str) -> dict[str, Any]:
    return {"ok": toggle_reminder(rem_id)}


@app.delete("/api/reminders/{rem_id}")
def api_delete_reminder(rem_id: str) -> dict[str, Any]:
    return {"ok": delete_reminder(rem_id)}


@app.post("/api/web-search")
async def api_web_search(body: dict[str, Any]) -> dict[str, Any]:
    return await web_search(str(body.get("query") or ""))


@app.post("/api/jarvis/intent")
def api_jarvis_intent(body: dict[str, Any]) -> dict[str, Any]:
    text = str(body.get("text") or "")
    paused = bool(body.get("memoryPaused", False))
    res = handle_direct_jarvis_intent(text, memory_paused=paused)
    if res and res.get("handled"):
        log_activity(str(res.get("tool") or "jarvis"), text[:80], "done", res.get("reply", ""))
        return res
    return {"handled": False}


@app.post("/api/tools/run")
async def api_run_tool(req: ToolRunRequest) -> dict[str, Any]:
    if req.tool == "open_app":
        return open_local_app(req.arg)
    if req.tool == "search_files":
        return search_local_files(req.arg)
    if req.tool == "web_search":
        return await web_search(req.arg)
    return {"ok": False, "error": f"Unknown tool: {req.tool}"}


@app.get("/api/vault/keys")
def api_vault_keys() -> dict[str, Any]:
    return vault.get_masked_summary()


@app.post("/api/vault/keys")
def api_set_vault_key(body: dict[str, Any]) -> dict[str, Any]:
    try:
        return vault.set_key(
            str(body.get("provider", "")),
            str(body.get("api_key", "")),
            bool(body.get("enabled", True)),
            str(body.get("base_url", "")),
            str(body.get("model", "")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/vault/keys/{provider}")
def api_delete_vault_key(provider: str) -> dict[str, Any]:
    return {"ok": vault.delete_key(provider)}


@app.get("/api/mcp/servers")
def api_mcp_servers() -> dict[str, Any]:
    return mcp_guard.load_servers()


@app.post("/api/mcp/evaluate")
@app.post("/api/mcp/execute")
def api_mcp_evaluate(body: dict[str, Any]) -> dict[str, Any]:
    res = mcp_guard.verify_action(
        str(body.get("server") or ""),
        str(body.get("tool") or ""),
        dict(body.get("args") or {}),
        approval_token=str(body.get("approval_token") or ""),
        approved=False,
    )
    if res.get("ok"):
        res["status"] = "policy_evaluated"
        res["executed"] = False
        res["note"] = "Policy check passed; connect an external stdio/HTTP MCP server to execute."
    return res


@app.get("/api/activity")
def api_list_activity() -> list[dict[str, Any]]:
    return list_activity()


@app.post("/api/activity")
def api_log_activity(body: dict[str, Any]) -> dict[str, Any]:
    return log_activity(
        tool=str(body.get("tool") or "unknown"),
        summary=str(body.get("summary") or ""),
        status=str(body.get("status") or "done"),
        result=str(body.get("result") or ""),
        rollback_type=str(body.get("rollback_type") or ""),
        rollback_target=str(body.get("rollback_target") or ""),
    )


@app.post("/api/activity/{entry_id}/undo")
def api_undo_activity(entry_id: str) -> dict[str, Any]:
    return undo_activity(entry_id)


@app.get("/api/voice/wake-support")
def api_wake_support() -> dict[str, Any]:
    return check_wake_word_support()


@app.get("/api/workflows")
def api_list_workflows() -> list[dict[str, Any]]:
    return list_workflows()


@app.post("/api/workflows/record")
def api_record_workflow(body: dict[str, Any]) -> dict[str, Any]:
    name = str(body.get("name") or "").strip()
    steps = list(body.get("steps") or [])
    if not name:
        raise HTTPException(status_code=400, detail="Missing workflow name")
    wf = save_workflow(name, steps)
    log_activity("workflow_record", f"Saved workflow '{name}' ({len(steps)} steps)", "done", wf["id"])
    return wf


@app.post("/api/workflows/live/start")
def api_start_live_workflow() -> dict[str, Any]:
    return start_live_recording()


@app.post("/api/workflows/live/stop")
def api_stop_live_workflow(body: dict[str, Any]) -> dict[str, Any]:
    name = str(body.get("name") or "recorded-workflow").strip()
    return stop_live_recording(name)


@app.post("/api/workflows/{wf_id}/replay")
def api_replay_workflow(wf_id: str, body: dict[str, Any]) -> dict[str, Any]:
    _require_approval("workflows", "replay_workflow", {"id": wf_id}, body)
    wf = get_workflow(wf_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    dry_run = bool(body.get("dry_run", True))
    results = []
    for st in wf["steps"]:
        results.append(
            perform_gui_action(
                str(st.get("action") or "move"),
                x=int(st.get("x") or 0),
                y=int(st.get("y") or 0),
                text=str(st.get("text") or ""),
                dry_run=dry_run,
            )
        )
    log_activity("workflow_replay", f"Replayed '{wf['name']}' (dry_run={dry_run})", "done", f"{len(results)} steps")
    return {"ok": True, "workflow": wf["name"], "steps_executed": len(results), "results": results}


@app.delete("/api/workflows/{wf_id}")
def api_delete_workflow(wf_id: str) -> dict[str, Any]:
    return {"ok": delete_workflow(wf_id)}


@app.post("/api/excel/upload")
async def api_excel_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    try:
        return save_uploaded_excel(raw, file.filename or "sheet.xlsx")
    except ValueError as exc:
        status = 413 if "exceeds" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc))


@app.post("/api/excel/summarize")
def api_excel_summarize(body: dict[str, Any]) -> dict[str, Any]:
    rel_path = str(body.get("path") or "")
    sheet_name = str(body.get("sheet_name") or "")
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing path")
    try:
        return summarize_excel(rel_path, sheet_name=sheet_name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/excel/pivot")
def api_excel_pivot(body: dict[str, Any]) -> dict[str, Any]:
    rel_path = str(body.get("path") or "")
    index_col = str(body.get("index_col") or "")
    values_col = str(body.get("values_col") or "")
    sheet_name = str(body.get("sheet_name") or "")
    out_path = str(body.get("out_path") or "excel/pivot_report.xlsx")
    _require_approval("excel", "write_file", {"path": out_path}, body)
    try:
        res = create_pivot_and_chart(rel_path, index_col, values_col, out_path, sheet_name=sheet_name)
        log_activity("excel_pivot", f"Created pivot chart '{out_path}'", "done", res["output_file"], "file", res["output_file"])
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/approvals/issue")
def api_issue_approval(body: dict[str, Any]) -> dict[str, Any]:
    tool = str(body.get("tool") or "")
    args = dict(body.get("args") or {})
    scope = str(body.get("scope") or "once")
    return mcp_guard.issue_approval(tool, args, scope=scope)


@app.post("/api/coding/scaffold")
def api_coding_scaffold(body: dict[str, Any]) -> dict[str, Any]:
    name = str(body.get("name") or "sathi-app")
    template = str(body.get("template") or "html-tailwind")
    _require_approval("coding", "scaffold_app", {"name": name, "template": template}, body)
    try:
        res = scaffold_app(name, template)
        log_activity("scaffold_app", f"Built {template} app '{name}'", "done", res.get("app_dir", ""), "dir", res.get("app_dir", ""))
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/coding/write")
def api_coding_write(body: dict[str, Any]) -> dict[str, Any]:
    rel_path = str(body.get("path") or "")
    content = str(body.get("content") or "")
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing path")
    _require_approval("coding", "write_file", {"path": rel_path}, body)
    try:
        res = write_project_file(rel_path, content)
        log_activity("write_file", f"Wrote {rel_path}", "done", res.get("path", ""), "file", res.get("path", ""))
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/automation/shell")
def api_automation_shell(body: dict[str, Any]) -> dict[str, Any]:
    cmd = str(body.get("command") or "").strip()
    cwd = str(body.get("cwd") or "")
    _require_approval("pc-automation", "shell", {"command": cmd}, body)
    return run_approved_shell(cmd, cwd)


@app.get("/api/video/engines")
def api_video_engines() -> dict[str, Any]:
    return check_video_prerequisites()


@app.post("/api/video/scaffold")
def api_video_scaffold(body: dict[str, Any]) -> dict[str, Any]:
    engine = str(body.get("engine") or "hyperframes")
    title = str(body.get("title") or "sathi-video")
    topic = str(body.get("topic") or title)
    _require_approval("video", "create_video", {"engine": engine, "title": title, "topic": topic}, body)
    try:
        res = scaffold_video_project(engine, title, topic)
        log_activity("create_video", f"Created {engine} video '{title}'", "done", res.get("project_dir", ""), "dir", res.get("project_dir", ""))
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/screen/info")
def api_screen_info() -> dict[str, Any]:
    return get_screen_info()


@app.post("/api/screen/capture")
def api_screen_capture(body: dict[str, Any] | None = None) -> dict[str, Any]:
    _require_approval("screen-agent", "screen_capture", {}, body or {})
    return capture_screen_png()


@app.post("/api/screen/action")
def api_screen_action(body: dict[str, Any]) -> dict[str, Any]:
    action = str(body.get("action") or "move")
    x = int(body.get("x") or 0)
    y = int(body.get("y") or 0)
    text = str(body.get("text") or "")
    dry_run = bool(body.get("dry_run", True))
    if not dry_run:
        _require_approval("screen-agent", f"gui_{action}", {"x": x, "y": y, "text": text}, body)
    return perform_gui_action(action, x=x, y=y, text=text, dry_run=dry_run)


if (DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    index_file = DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"ok": True, "message": "Frontend not built yet. Run npm run build."}
