from __future__ import annotations
import argparse, json, logging, pathlib, yaml
from typing import Any, Dict
from .orchestrator import plan_backlog, apply_backlog
from .schemas import Plan
from .mcp_server import serve as mcp_serve
from .web import serve as web_serve

def load_cfg(path: str|None) -> Dict[str,Any]:
    if not path: return {}
    p = pathlib.Path(path)
    if not p.exists(): raise FileNotFoundError(path)
    import yaml as _yaml
    with p.open("r", encoding="utf-8") as f:
        return _yaml.safe_load(f) or {}

def main():
    ap = argparse.ArgumentParser(prog="steward", description="Backlog Steward MCP")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("plan", help="Analyze repo and output backlog plan JSON")
    sp.add_argument("--repo", required=True)
    sp.add_argument("--direction", default="")
    sp.add_argument("--config")
    sp.add_argument("--out", default="plan.json")

    sa = sub.add_parser("apply", help="Apply a plan to providers")
    sa.add_argument("--plan", required=True)
    sa.add_argument("--targets", nargs="+", required=True, choices=["github","jira","gitlab","linear"])
    sa.add_argument("--config")
    sa.add_argument("--db", default=".steward.sqlite")
    sa.add_argument("--dry-run", action="store_true")

    sm = sub.add_parser("mcp", help="Run MCP HTTP server")
    sm.add_argument("--config")
    sm.add_argument("--host", default="127.0.0.1")
    sm.add_argument("--port", type=int, default=8080)

    sw = sub.add_parser("web", help="Run Web Dashboard")
    sw.add_argument("--config")
    sw.add_argument("--host", default="127.0.0.1")
    sw.add_argument("--port", type=int, default=8081)

    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
    cfg = load_cfg(args.config)

    if args.cmd == "plan":
        plan = plan_backlog(cfg, args.repo, args.direction, logging.getLogger("plan"))
        with open(args.out, "w", encoding="utf-8") as f: json.dump(plan.to_json(), f, indent=2)
        print(f"Wrote {args.out}")
    elif args.cmd == "apply":
        with open(args.plan, "r", encoding="utf-8") as f: js = json.load(f)
        plan = Plan.from_json(js)
        if args.dry_run:
            print(json.dumps(plan.to_json(), indent=2)); print("[dry-run] Skipping provider creation")
        else:
            results = apply_backlog(cfg, plan, args.targets, args.db, logging.getLogger("apply"))
            print(json.dumps({"results": results}, indent=2))
    elif args.cmd == "mcp":
        mcp_serve(cfg, args.host, args.port)
    elif args.cmd == "web":
        web_serve(cfg, args.host, args.port)
