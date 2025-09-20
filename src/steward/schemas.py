from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
import hashlib, json

@dataclass
class IssueSpec:
    title: str
    body: str
    labels: List[str]
    priority: Optional[str]
    paths: List[str]
    severity: Optional[str]
    assignee: Optional[str]
    meta: Dict[str, Any]
    def fingerprint(self) -> str:
        material = json.dumps(
            {"t": self.title, "b": self.body, "l": sorted(self.labels), "p": sorted(self.paths)},
            sort_keys=True
        ).encode("utf-8")
        return hashlib.sha256(material).hexdigest()[:16]

@dataclass
class Plan:
    issues: List[IssueSpec]
    @staticmethod
    def from_json(js: Dict[str, Any]) -> "Plan":
        items = [IssueSpec(
            title=i.get("title","").strip()[:256],
            body=i.get("body","").strip(),
            labels=list({*(i.get("labels") or [])}),
            priority=i.get("priority"),
            paths=[str(p) for p in (i.get("paths") or [])][:50],
            severity=i.get("severity"),
            assignee=i.get("assignee"),
            meta=i.get("meta") or {}
        ) for i in js.get("issues", [])]
        return Plan(items)
    def to_json(self) -> Dict[str, Any]:
        return {"issues": [asdict(i) for i in self.issues]}
