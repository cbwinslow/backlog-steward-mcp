# Config Overview

- `steward.yml` (optional) can hold the same env vars shown in README.
- GitHub project fields mapping is supported:
```yaml
github:
  project_id: PVT_...
  project_fields:
    status: "Status"
    priority: "Priority"
    status_values: { todo: "Todo", in_progress: "In Progress", done: "Done" }
    priority_values: { p1: "P1", p2: "P2", p3: "P3" }
```
