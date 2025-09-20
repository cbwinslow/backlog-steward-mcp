# Deploy / Hosting

- Run the MCP server + dashboard on a small VM (Fly.io, Railway, Hetzner, Lightsail).
- Put Cloudflare Tunnel + Zero Trust in front for secure access.
- Vercel is fine for a static front-end, but MCP/dashboard are long-lived processes.

## Docker
```bash
docker build -t steward-mcp .
docker run --rm -p 8081:8081 -e STEWARD_DASH_TOKEN=secret steward-mcp steward web --host 0.0.0.0 --port 8081
```
