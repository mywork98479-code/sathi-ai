from __future__ import annotations

import shutil
from typing import Any

from .automation_engine import safe_workspace_path, write_project_file

VIDEO_ENGINES: dict[str, dict[str, Any]] = {
    "hyperframes": {
        "name": "HyperFrames (HTML/CSS -> MP4)",
        "repo": "https://github.com/heygen-com/hyperframes",
        "render_cmd": "npx hyperframes render --output out.mp4",
    },
    "remotion": {
        "name": "Remotion (React -> MP4)",
        "repo": "https://github.com/remotion-dev/remotion",
        "render_cmd": "npx remotion render src/index.ts MainVideo out.mp4",
    },
    "manim": {
        "name": "Manim (Python Explainer Animations)",
        "repo": "https://github.com/ManimCommunity/manim",
        "render_cmd": "manim -pql scene.py SathiExplainer",
    },
    "moneyprinter": {
        "name": "MoneyPrinterTurbo (Topic -> Short Video)",
        "repo": "https://github.com/harry0703/MoneyPrinterTurbo",
        "render_cmd": "mpt cli --topic \"<topic>\"",
    },
}


def check_video_prerequisites() -> dict[str, Any]:
    return {
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "node": bool(shutil.which("node")),
        "manim": bool(shutil.which("manim")),
        "engines": VIDEO_ENGINES,
    }


def scaffold_video_project(engine: str, title: str, topic: str = "") -> dict[str, Any]:
    key = engine.strip().lower()
    if key not in VIDEO_ENGINES:
        raise ValueError(f"Unsupported video engine: {engine}")

    slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in title.strip().lower()).strip("-") or f"{key}-video"
    folder = f"videos/{slug}"
    proj_dir = safe_workspace_path(folder)
    proj_dir.mkdir(parents=True, exist_ok=True)
    subject = topic.strip() or title

    if key == "hyperframes":
        write_project_file(
            f"{folder}/index.html",
            f'<!doctype html>\n<html><head><meta charset="utf-8"><title>{title}</title>'
            '<style>body{margin:0;background:#0b0d14;color:#fff;font-family:sans-serif;display:grid;place-items:center;height:100vh}'
            '@keyframes pop{from{opacity:0;transform:scale(.9)}to{opacity:1;transform:scale(1)}}'
            '.card{animation:pop 1s ease forwards;padding:40px;border-radius:24px;background:linear-gradient(135deg,#7c5cff,#35d0ba)}</style></head>'
            f'<body><div class="card"><h1>{subject}</h1><p>Rendered with HyperFrames + Sathi AI</p></div></body></html>\n',
        )
    elif key == "remotion":
        write_project_file(
            f"{folder}/src/Video.tsx",
            f'import React from "react";\nexport const MainVideo: React.FC = () => (\n'
            f'  <div style={{{{flex:1,background:"#0b0d14",color:"#fff",display:"flex",alignItems:"center",justifyContent:"center",fontSize:48}}}}>\n'
            f'    {subject}\n  </div>\n);\n',
        )
    elif key == "manim":
        write_project_file(
            f"{folder}/scene.py",
            f'from manim import *\n\nclass SathiExplainer(Scene):\n    def construct(self):\n'
            f'        title = Text("{subject}", font_size=44)\n'
            f'        self.play(Write(title))\n        self.wait(2)\n',
        )
    elif key == "moneyprinter":
        write_project_file(
            f"{folder}/job.json",
            f'{{\n  "video_subject": "{subject}",\n  "video_aspect": "9:16",\n  "voice_name": "hi-IN-SwaraNeural",\n  "subtitle_enabled": true\n}}\n',
        )

    return {
        "ok": True,
        "engine": key,
        "project_dir": str(proj_dir),
        "render_cmd": VIDEO_ENGINES[key]["render_cmd"],
    }
