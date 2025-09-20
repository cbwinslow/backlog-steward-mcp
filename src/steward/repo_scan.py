from __future__ import annotations
import os, pathlib, textwrap
from typing import List

IGNORES = {".git", ".venv", "node_modules", "dist", "build", "__pycache__", ".mypy_cache", ".ruff_cache"}

BACKLOG_SYSTEM = """You are a senior software project lead. Convert repository signals into a prioritized backlog.
Return STRICT JSON only (no commentary):
{
  "issues": [ { "title":"...", "body":"...", "labels":[], "priority":"P1|P2|P3", "paths":[], "severity":"low|medium|high|critical", "assignee":null, "meta":{} } ]
}
Guidelines: actionable titles, rationale in body, acceptance criteria, related files. Max 800 tokens per body.
"""

def list_repo_files(root: str) -> List[pathlib.Path]:
    files = []
    for r, dirs, fns in os.walk(root):
        dirs[:] = [d for d in dirs if d not in IGNORES]
        for fn in fns:
            p = pathlib.Path(r)/fn
            if p.suffix.lower() in {".py",".ts",".tsx",".js",".jsx",".go",".rs",".java",".c",".cpp",".yaml",".yml",".toml",".json",".md",".ini",".cfg",".sql",".dockerfile",".sh"} or fn.lower()=="dockerfile":
                files.append(p)
    return files

def sample_contents(paths: List[pathlib.Path], limit_bytes: int=180_000) -> str:
    buf, size = [], 0
    prioritized = sorted(paths, key=lambda p: (len(p.parts), p.name.lower()))
    for p in prioritized:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        snippet = text[:2000]
        entry = f"\n--- file: {p} ---\n{snippet}\n"
        if size + len(entry) > limit_bytes:
            break
        buf.append(entry); size += len(entry)
    return "".join(buf)

def build_user_prompt(direction: str, sample_block: str) -> str:
    return textwrap.dedent(f"""
    Direction: {direction or "stability first; fix tests, CI, docs, security; then perf"}
    Repo sample (truncated):
    {sample_block}
    Produce the backlog JSON now.
    """)
