from __future__ import annotations
import json, logging
from typing import Any, Dict
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
from .orchestrator import plan_backlog, apply_backlog, auto_clone, scaffold_prs
from .schemas import Plan as P

class Handler(BaseHTTPRequestHandler):
    cfg: Dict[str,Any] = {}
    logger = logging.getLogger("mcp")
    def _read_json(self):
        length = int(self.headers.get('Content-Length','0'))
        raw = self.rfile.read(length) if length else b"{}"
        try: return json.loads(raw.decode("utf-8"))
        except Exception: return {}
    def _send(self, code:int, obj:Dict[str,Any]):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        try:
            parsed = urlparse(self.path); data = self._read_json()
            if parsed.path == "/tools/plan_backlog":
                plan = plan_backlog(self.cfg, data.get("repo"), data.get("direction",""), self.logger)
                return self._send(200, plan.to_json())
            elif parsed.path == "/tools/apply_backlog":
                plan = P.from_json(data.get("plan", {}))
                results = apply_backlog(self.cfg, plan, data.get("targets", []), data.get("db_path", ".steward.sqlite"), self.logger)
                return self._send(200, {"results": results})
            elif parsed.path == "/tools/auto_clone":
                path = auto_clone(data.get("url"), data.get("branch"))
                return self._send(200, {"path": path})
            elif parsed.path == "/tools/scaffold_prs":
                scaffold_prs(self.cfg, self.logger); return self._send(200, {"status": "ok"})
            else:
                return self._send(404, {"error":"not found"})
        except Exception as e:
            self._send(500, {"error": str(e)})

def serve(cfg: Dict[str,Any], host: str="127.0.0.1", port: int=8080):
    Handler.cfg = cfg
    logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
    httpd = HTTPServer((host, port), Handler)
    print(f"MCP HTTP server on http://{host}:{port}"); httpd.serve_forever()
