from __future__ import annotations
import os, base64, httpx, logging
from typing import Any, Dict, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

class JiraProvider:
    name = "jira"
    def __init__(self, cfg: Dict[str,Any], logger: logging.Logger):
        self.logger = logger
        jc = cfg.get("jira", {})
        self.base = os.getenv("JIRA_BASE_URL") or jc.get("base_url")
        self.email = os.getenv("JIRA_EMAIL") or jc.get("email")
        self.token = os.getenv("JIRA_API_TOKEN") or jc.get("token")
        self.project_key = os.getenv("JIRA_PROJECT_KEY") or jc.get("project_key")
        if not (self.base and self.email and self.token and self.project_key):
            raise ValueError("Jira base_url/email/token/project_key required")
        auth = base64.b64encode(f"{self.email}:{self.token}".encode()).decode()
        self.http = httpx.Client(base_url=self.base, headers={
            "Authorization": f"Basic {auth}", "Accept": "application/json", "Content-Type": "application/json"
        }, timeout=30.0)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,3))
    def create(self, spec) -> Tuple[str,str]:
        r = self.http.post("/rest/api/3/issue", json={
            "fields": {
                "project": {"key": self.project_key},
                "summary": spec.title,
                "issuetype": {"name": "Task"},
                "description": spec.body + ("\n\nRelated paths:\n" + "\n".join(f"- {p}" for p in spec.paths) if spec.paths else ""),
                "labels": spec.labels[:10]
            }
        })
        r.raise_for_status(); js = r.json()
        key = js.get("key"); url = self.base.rstrip("/") + f"/browse/{key}"
        return key, url
