from __future__ import annotations
import os, httpx, logging
from typing import Any, Dict, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

class LinearProvider:
    name = "linear"
    def __init__(self, cfg: Dict[str,Any], logger: logging.Logger):
        self.logger = logger
        ln = cfg.get("linear", {})
        self.token = os.getenv("LINEAR_API_KEY") or ln.get("token")
        self.team_id = os.getenv("LINEAR_TEAM_ID") or ln.get("team_id")
        if not (self.token and self.team_id): raise ValueError("Linear token/team_id required")
        self.http = httpx.Client(headers={"Authorization": self.token, "Content-Type": "application/json"}, timeout=30.0)
        self.base = "https://api.linear.app/graphql"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,3))
    def create(self, spec) -> Tuple[str,str]:
        mutation = """mutation CreateIssue($input: IssueCreateInput!) {
          issueCreate(input: $input) { success issue { id identifier url } } }"""
        body = spec.body + ("\n\n**Related paths:**\n" + "\n".join(f"- `{p}`" for p in spec.paths) if spec.paths else "")
        variables = {"input": {"teamId": self.team_id, "title": spec.title, "description": body}}
        r = self.http.post(self.base, json={"query": mutation, "variables": variables})
        r.raise_for_status(); js = r.json()
        d = js.get("data",{}).get("issueCreate",{})
        if not d.get("success"): raise RuntimeError(f"Linear error: {js}")
        issue = d["issue"]; return issue["identifier"], issue["url"]
