"""No-dependency localhost web application; generates sample data if absent."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import argparse, json, os, threading, webbrowser
from .generate import DB,ROOT,generate
from .analytics import connect,dashboard,catalog
WEB=ROOT/"web"

class Handler(BaseHTTPRequestHandler):
    db=DB
    def response(self,status,body,ctype):
        self.send_response(status);self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.end_headers();self.wfile.write(body)
    def send_json(self,body,status=200):
        self.response(status,json.dumps(body,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")
    def do_GET(self):
        port=self.server.server_port
        if self.headers.get("Host") not in (f"127.0.0.1:{port}",f"localhost:{port}"):
            self.send_json({"error":"Localhost only."},403);return
        parsed=urlsplit(self.path)
        if parsed.path in ("/api/dashboard","/api/catalog"):
            con=connect(self.db)
            try:
                params={k:v[0] for k,v in parse_qs(parsed.query).items()}
                result=catalog(con) if parsed.path.endswith("catalog") else dashboard(con,params)
                self.send_json(result)
            except ValueError as exc:self.send_json({"error":str(exc)},400)
            finally:con.close()
            return
        files={"/":"index.html","/app.css":"app.css","/app.js":"app.js"}
        target=files.get(parsed.path)
        if not target:self.send_json({"error":"Not found."},404);return
        ct={"html":"text/html","css":"text/css","js":"application/javascript"}[target.split(".")[-1]]
        self.response(200,(WEB/target).read_bytes(),ct+"; charset=utf-8")
    def log_message(self,*args): pass
def main():
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8875);p.add_argument("--db",type=Path,default=DB);p.add_argument("--open",action="store_true");a=p.parse_args()
    if not a.db.exists(): print("Creating deterministic synthetic dataset...",generate(a.db))
    Handler.db=a.db
    server=ThreadingHTTPServer(("127.0.0.1",a.port),Handler)
    url=f"http://127.0.0.1:{server.server_port}"
    print(f"SupplyChain Pulse: {url}",flush=True)
    if a.open:threading.Thread(target=webbrowser.open,args=(url,),daemon=True).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
