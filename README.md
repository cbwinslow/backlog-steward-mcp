# Backlog Steward MCP (v0.4)

AI backlog steward that analyzes repos (Ollama/OpenRouter), plans issues, and files them to GitHub/Jira/GitLab/Linear.
Includes:
- MCP HTTP server
- Web dashboard (approve issues, run CrewAI deep review)
- Adapters for GitHub (Issues + Projects v2 fields), Jira, GitLab, Linear

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
# LLM
ollama pull llama3.1
export LLM_PROVIDER=ollama
export OLLAMA_MODEL=llama3.1
export OLLAMA_BASE_URL=http://localhost:11434

# Providers (set what you need)
export GITHUB_TOKEN=ghp_xxx
export GITHUB_REPO=owner/name
export GITHUB_PROJECT_ID=PVT_xxx

export JIRA_BASE_URL=https://your.atlassian.net
export JIRA_EMAIL=you@example.com
export JIRA_API_TOKEN=xxx
export JIRA_PROJECT_KEY=ENG

export GITLAB_TOKEN=glpat_xxx
export GITLAB_PROJECT_ID=123456
export GITLAB_BASE_URL=https://gitlab.com

export LINEAR_API_KEY=lin_api_xxx
export LINEAR_TEAM_ID=team_123

# Dashboard
export STEWARD_DASH_TOKEN=super-secret
steward web --host 0.0.0.0 --port 8081
# Visit http://localhost:8081
```
