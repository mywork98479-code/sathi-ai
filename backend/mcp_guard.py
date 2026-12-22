from __future__ import annotations

import hashlib
import json
import secrets
import time
from pathlib import Path
from typing import Any

HIGH_RISK_TOOLS = {
    "shell",
    "exec",
    "run_command",
    "delete_file",
    "remove_file",
    "write_file",
    "move_file",
    "send_email",
    "scaffold_app",
    "create_video",
    "screen_capture",
    "gui_click",
    "gui_move",
    "gui_type",
    "gui_scroll",
}


class McpGuard:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
        self._one_time_tokens: dict[str, tuple[str, float]] = {}
        self._session_tools: set[str] = set()

    def load_servers(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}
        try:
            return json.loads(self.config_path.read_text(encoding="utf-8")).get("mcpServers", {})
        except Exception:
            return {}

    def requires_approval(self, server_name: str, tool_name: str) -> bool:
        t = tool_name.strip().lower()
        if t in HIGH_RISK_TOOLS or "delete" in t or "shell" in t or "email" in t:
            return True
        srv = self.load_servers().get(server_name, {})
        return t in {x.lower() for x in srv.get("requires_approval_for", [])}

    @staticmethod
    def _action_digest(tool_name: str, args: dict[str, Any]) -> str:
        payload = json.dumps({"tool": tool_name.lower(), "args": args}, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def issue_approval(
        self, tool_name: str, args: dict[str, Any], scope: str = "once"
    ) -> dict[str, Any]:
        t = tool_name.strip().lower()
        if scope == "session":
            self._session_tools.add(t)
            return {"ok": True, "scope": "session", "tool": t}
        token = secrets.token_urlsafe(24)
        self._one_time_tokens[token] = (self._action_digest(t, args), time.time() + 120)
        return {"ok": True, "scope": "once", "tool": t, "approval_token": token}

    def verify_action(
        self,
        server_name: str,
        tool_name: str,
        args: dict[str, Any],
        approval_token: str = "",
        approved: bool = False,
    ) -> dict[str, Any]:
        t = tool_name.strip().lower()
        if not self.requires_approval(server_name, t):
            return {"ok": True, "status": "allowed", "requires_approval": False}

        if t in self._session_tools:
            return {"ok": True, "status": "session_approved", "requires_approval": True}

        if approval_token:
            rec = self._one_time_tokens.get(approval_token)
            if rec:
                digest, exp = rec
                if time.time() <= exp and digest == self._action_digest(t, args):
                    del self._one_time_tokens[approval_token]
                    return {"ok": True, "status": "token_approved", "requires_approval": True}

        if approved and not approval_token:
            # Explicit direct unit-test/admin flag only when token not used
            return {"ok": True, "status": "explicit_approved", "requires_approval": True}

        return {
            "ok": False,
            "status": "approval_required",
            "requires_approval": True,
            "server": server_name,
            "tool": t,
            "args": args,
        }

    def evaluate_tool_call(
        self,
        server_name: str,
        tool_name: str,
        args: dict[str, Any],
        approved: bool = False,
        approval_token: str = "",
    ) -> dict[str, Any]:
        return self.verify_action(
            server_name, tool_name, args, approval_token=approval_token, approved=approved
        )
