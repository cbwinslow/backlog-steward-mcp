from __future__ import annotations
import os, json, sqlite3, subprocess, tempfile, logging
from typing import Any, Dict, List
from .schemas import Plan
from .llm_providers import LLMBase, OpenRouterLLM, OllamaLLM
from .repo_scan import list_repo_files, sample_contents, build_user_prompt, BACKLOG_SYSTEM
from .adapters import GitHubProvider, JiraProvider, GitLabProvider, LinearProvider

class State:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS items(
            fp TEXT PRIMARY KEY, provider TEXT NOT NULL, external_id TEXT NOT NULL, url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        self.conn.commit()
    def seen(self, fp: str, provider: str):
        r = self.conn.execute("SELECT external_id, url FROM items WHERE fp=? AND provider=?", (fp, provider)).fetchone()
        return (r[0], r[1]) if r else None
    def mark(self, fp: str, provider: str, external_id: str, url: str):
        self.conn.execute("INSERT OR REPLACE INTO items(fp, provider, external_id, url) VALUES(?,?,?,?)", (fp, provider, external_id, url))
        self.conn.commit()

def build_llm(cfg: Dict[str,Any]) -> LLMBase:
    provider = (os.getenv("LLM_PROVIDER") or cfg.get("llm",{}).get("provider") or "ollama").lower()
    if provider == "openrouter":
        key = os.getenv("OPENROUTER_API_KEY") or cfg.get("llm",{}).get("openrouter_api_key")
        model = os.getenv("OPENROUTER_MODEL") or cfg.get("llm",{}).get("model") or "huggingfaceh4/zephyr-7b-beta"
        if not key: raise ValueError("OPENROUTER_API_KEY required for provider=openrouter")
        return OpenRouterLLM(model, key)
    else:
        model = os.getenv("OLLAMA_MODEL") or cfg.get("llm",{}).get("model") or "llama3.1"
        base  = os.getenv("OLLAMA_BASE_URL") or cfg.get("llm",{}).get("base_url") or "http://localhost:11434"
        return OllamaLLM(model, base)

def build_providers(cfg: Dict[str,Any], targets: List[str], logger: logging.Logger):
    out = []
    for t in targets:
        t = t.lower()
        if t == "github": out.append(GitHubProvider(cfg, logger))
        elif t == "jira": out.append(JiraProvider(cfg, logger))
        elif t == "gitlab": out.append(GitLabProvider(cfg, logger))
        elif t == "linear": out.append(LinearProvider(cfg, logger))
        else: raise ValueError(f"Unsupported provider: {t}")
    return out

def plan_backlog(cfg: Dict[str,Any], repo: str, direction: str, logger: logging.Logger) -> Plan:
    llm = build_llm(cfg)
    files = list_repo_files(repo)
    logger.info(f"Discovered {len(files)} candidate files")
    sample = sample_contents(files)
    prompt = build_user_prompt(direction, sample)
    raw = llm.plan(BACKLOG_SYSTEM, prompt)
    payload = raw
    try:
        import re; m = re.search(r"\{.*\}\s*$", raw, re.S)
        if m: payload = m.group(0)
        js = json.loads(payload)
    except Exception as e:
        logger.error(f"LLM JSON parse failed: {e}\nRaw head: {raw[:400]}")
        js = {"issues": []}
    return Plan.from_json(js)

def apply_backlog(cfg: Dict[str,Any], plan: Plan, targets: List[str], db_path: str, logger: logging.Logger):
    state = State(db_path)
    providers = build_providers(cfg, targets, logger)
    results = []
    for spec in plan.issues:
        fp = spec.fingerprint()
        for p in providers:
            seen = state.seen(fp, p.name)
            if seen:
                logger.info(f"[{p.name}] exists id={seen[0]} for '{spec.title}'")
                results.append({"provider": p.name, "id": seen[0], "url": seen[1], "status": "exists"}); continue
            try:
                ext, url = p.create(spec)
                state.mark(fp, p.name, ext, url)
                if hasattr(p, "attach_to_project"):
                    try: p.attach_to_project(ext, spec)
                    except Exception as e: logger.warning(f"[{p.name}] project attach warn: {e}")
                results.append({"provider": p.name, "id": ext, "url": url, "status": "created"})
            except Exception as e:
                logger.error(f"[{p.name}] create failed: {e}")
                results.append({"provider": p.name, "error": str(e), "status": "failed"})
    return results

def auto_clone(url: str, branch: str|None = None) -> str:
    workdir = tempfile.mkdtemp(prefix="steward_")
    subprocess.run(["git", "clone", "--depth", "1", url, workdir], check=True)
    if branch: subprocess.run(["git", "-C", workdir, "checkout", branch], check=True)
    return workdir

def scaffold_prs(cfg: Dict[str,Any], logger: logging.Logger) -> None:
    try:
        from .adapters.github import GitHubProvider
        gh = GitHubProvider(cfg, logger); gh.create_pr_scaffolds(branch="steward/scaffolds")
    except Exception as e:
        logger.warning(f"PR scaffolds not created: {e}")
