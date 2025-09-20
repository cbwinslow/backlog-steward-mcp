from __future__ import annotations
import httpx, os, logging
from typing import Any, Dict, Tuple, Optional
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

class GitHubProvider:
    name = "github"
    def __init__(self, cfg: Dict[str, Any], logger: logging.Logger):
        self.logger = logger
        gh = cfg.get("github", {})
        tok = os.getenv("GITHUB_TOKEN") or gh.get("token")
        repo = os.getenv("GITHUB_REPO") or gh.get("repo")
        if not (tok and repo): raise ValueError("GitHub token/repo required")
        self.repo = repo
        self.project_id = os.getenv("GITHUB_PROJECT_ID") or gh.get("project_id")
        self.project_fields = gh.get("project_fields", {})
        self.http = httpx.Client(base_url="https://api.github.com", headers={
            "Authorization": f"Bearer {tok}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }, timeout=30.0)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,3))
    def create(self, spec) -> Tuple[str,str]:
        r = self.http.post(f"/repos/{self.repo}/issues", json={
            "title": spec.title,
            "body": spec.body + ("

**Related paths**
" + "
".join(f"- `{p}`" for p in spec.paths) if spec.paths else ""),
            "labels": spec.labels[:10]
        })
        r.raise_for_status(); js = r.json()
        return str(js["number"]), js["html_url"]

    def _gql(self, query: str, variables: Dict[str,Any]) -> Dict[str,Any]:
        r = self.http.post("/graphql", json={"query": query, "variables": variables})
        r.raise_for_status(); js = r.json()
        if "errors" in js: raise RuntimeError(f"GitHub GraphQL errors: {js['errors']}")
        return js["data"]

    def _issue_node(self, number: int) -> str:
        data = self._gql("""query($owner:String!, $name:String!, $number:Int!){
          repository(owner:$owner, name:$name){ issue(number:$number){ id } }}""", {
            "owner": self.repo.split("/")[0], "name": self.repo.split("/")[1], "number": number
        })
        return data["repository"]["issue"]["id"]

    def _project_fields_cache(self) -> Dict[str,Any]:
        if not self.project_id: return {}
        data = self._gql("""query($id:ID!){
          node(id:$id){ ... on ProjectV2 { fields(first:50){ nodes { id name dataType options { id name } } } } } }""", {"id": self.project_id})
        fields = data["node"]["fields"]["nodes"]
        return { f["name"]: f for f in fields }

    def attach_to_project(self, issue_number: str, spec) -> None:
        if not self.project_id: return
        issue_id = self._issue_node(int(issue_number))
        _ = self._gql("""mutation($projectId:ID!, $contentId:ID!){
          addProjectV2ItemById(input:{projectId:$projectId, contentId:$contentId}){ item{ id } }}""", {"projectId": self.project_id, "contentId": issue_id})
        fields = self._project_fields_cache()
        status_name = (self.project_fields.get("status_values",{}).get("todo") or "Todo")
        self._set_single_select(issue_id, fields, self.project_fields.get("status") or "Status", status_name)
        pri_map = self.project_fields.get("priority_values", {})
        pri = (spec.priority or "P3").lower(); pri_val = pri_map.get(pri, pri_map.get("p3"))
        if pri_val: self._set_single_select(issue_id, fields, self.project_fields.get("priority") or "Priority", pri_val)

    def _set_single_select(self, item_id: str, fields: Dict[str,Any], field_name: str, option_name: str) -> None:
        fld = fields.get(field_name)
        if not fld: self.logger.warning(f"Project field '{field_name}' not found"); return
        opt = next((o for o in (fld.get("options") or []) if o.get("name") == option_name), None)
        if not opt: self.logger.warning(f"Option '{option_name}' not found for field '{field_name}'"); return
        self._gql("""mutation($projectId:ID!, $itemId:ID!, $fieldId:ID!, $optionId:String!){
          updateProjectV2ItemFieldValue(input:{
            projectId:$projectId, itemId:$itemId, fieldId:$fieldId,
            value:{ singleSelectOptionId:$optionId }
          }){ clientMutationId }}""", {
            "projectId": self.project_id, "itemId": item_id, "fieldId": fld["id"], "optionId": opt["id"],
        })

    def create_pr_scaffolds(self, branch: str, base: str = "main") -> Optional[str]:
        return None
