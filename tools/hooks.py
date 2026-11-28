# receives the webhooks our tools would get (chat bot, deploy bot) and logs every delivery
import json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n)
        rec = {"t": time.time(), "path": self.path, "from": self.client_address[0],
               "headers": {k: v for k, v in self.headers.items() if k.lower().startswith("x-")},
               "sha": __import__("hashlib").sha256(body).hexdigest(), "body": body.decode(errors="replace")[:4000]}
        with open("/out/hooks.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a):
        pass
ThreadingHTTPServer(("0.0.0.0", 80), H).serve_forever()
