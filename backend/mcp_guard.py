from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HIGH_RISK_TOOLS = {"shell", "exec", "run_command", "delete_file", "remove_file", "write_file", "move_file", "send_email"}


class McpGuard:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path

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

    def evaluate_tool_call(
        self, server_name: str, tool_name: str, args: dict[str, Any], approved: bool = False
    ) -> dict[str, Any]:
        needs = self.requires_approval(server_name, tool_name)
        if needs and not approved:
            return {
                "ok": False,
                "status": "approval_required",
                "requires_approval": True,
                "server": server_name,
                "tool": tool_name,
                "args": args,
            }
        return {"ok": True, "status": "executed", "requires_approval": needs, "server": server_name, "tool": tool_name}
