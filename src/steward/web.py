from __future__ import annotations
import os, json, pathlib
from typing import Any, Dict, List
from fastapi import FastAPI, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from .schemas import Plan
from .orchestrator import plan_backlog, apply_backlog
from .agents import run_crewai_team
import logging

app = FastAPI(title="Backlog Steward Dashboard")
templates = Jinja2Templates(directory=str(pathlib.Path(__file__).parent/"templates"))

CFG: Dict[str,Any] = {}
LOGGER = logging.getLogger("web")
DB_PATH = ".steward.sqlite"
TOKEN = os.getenv("STEWARD_DASH_TOKEN")

async def auth(request: Request):
    if not TOKEN:
        return
    supplied = request.cookies.get("steward_token") or request.headers.get("X-Auth")
    if supplied != TOKEN:
        raise HTTPException(401, "Unauthorized")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "has_token": bool(TOKEN)})

@app.post("/login")
async def login(request: Request, token: str = Form(...)):
    if not TOKEN or token == TOKEN:
        resp = RedirectResponse("/repos", status_code=302)
        if TOKEN:
            resp.set_cookie("steward_token", token, httponly=True, samesite="Lax")
        return resp
    raise HTTPException(401, "Bad token")

REPOS: List[Dict[str,str]] = []

@app.get("/repos", response_class=HTMLResponse)
async def repos(request: Request, _:Any=Depends(auth)):
    return templates.TemplateResponse("index.html", {"request": request, "repos": REPOS, "has_token": bool(TOKEN)})

@app.post("/repos/add")
async def add_repo(request: Request, path: str = Form(...), direction: str = Form("")):
    REPOS.append({"path": path, "direction": direction})
    return RedirectResponse("/repos", status_code=302)

@app.get("/plan", response_class=HTMLResponse)
async def plan_get(request: Request, path: str, direction: str = ""):
    p = plan_backlog(CFG, path, direction, LOGGER)
    return templates.TemplateResponse("plan.html", {"request": request, "plan": p.to_json(), "path": path, "direction": direction})

@app.post("/apply", response_class=HTMLResponse)
async def apply_post(request: Request, plan_json: str = Form(...), approved: str = Form("[]"), targets: str = Form("github")):
    js = json.loads(plan_json)
    p = Plan.from_json(js)
    approved_idxs = json.loads(approved)
    if approved_idxs:
        p.issues = [p.issues[i] for i in approved_idxs if i < len(p.issues)]
    tgt = [t.strip() for t in targets.split(",") if t.strip()]
    results = apply_backlog(CFG, p, tgt, DB_PATH, LOGGER)
    return templates.TemplateResponse("apply.html", {"request": request, "results": results})

@app.post("/crewai", response_class=HTMLResponse)
async def crewai_post(request: Request, context: str = Form(...), direction: str = Form("")):
    results = run_crewai_team(context, direction)
    return templates.TemplateResponse("crewai.html", {"request": request, "output": results})

def serve(cfg: Dict[str,Any], host: str = "127.0.0.1", port: int = 8081):
    global CFG
    CFG = cfg
    import uvicorn, logging
    logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
    uvicorn.run(app, host=host, port=port)
