from __future__ import annotations
import os, httpx, logging
from typing import Any, Dict, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

class GitLabProvider:
    name = "gitlab"
    def __init__(self, cfg: Dict[str,Any], logger: logging.Logger):
        self.logger = logger
        gl = cfg.get("gitlab", {})
        self.token = os.getenv("GITLAB_TOKEN") or gl.get("token")
        self.project_id = os.getenv("GITLAB_PROJECT_ID") or gl.get("project_id")
        self.base = (os.getenv("GITLAB_BASE_URL") or gl.get("base_url") or "https://gitlab.com").rstrip("/")
        if not (self.token and self.project_id): raise ValueError("GitLab token/project_id required")
        self.http = httpx.Client(base_url=self.base, headers={"PRIVATE-TOKEN": self.token}, timeout=30.0)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,3))
    def create(self, spec) -> Tuple[str,str]:
        r = self.http.post(f"/api/v4/projects/{self.project_id}/issues", data={
            "title": spec.title,
            "description": spec.body + ("\n\n**Related paths:**\n" + "\n".join(f"- `{p}`" for p in spec.paths) if spec.paths else ""),
            "labels": ",".join(spec.labels[:10]) if spec.labels else ""
        })
        r.raise_for_status(); js = r.json()
        return str(js.get("iid")), js.get("web_url")
