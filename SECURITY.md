# Security Notes

- Use least-privileged tokens for providers.
- Keep `STEWARD_DASH_TOKEN` long and secret.
- Prefer GitHub/Jira OAuth for multi-user deployments (see ROADMAP).
- The local SQLite DB (`.steward.sqlite`) stores dedupe fingerprints and created IDs.
