"""Interface local do Mod Butler."""
import json
import secrets
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import butler as b

DIST = Path(__file__).resolve().parent / "frontend" / "dist"
TOKEN = secrets.token_urlsafe(32)


def choose():
    import tkinter as tk
    from tkinter import filedialog
    window = tk.Tk()
    window.withdraw()
    window.attributes("-topmost", True)
    try:
        return filedialog.askdirectory(parent=window, mustexist=True)
    finally:
        window.destroy()


class Session:
    def __init__(self):
        self.mods = {}
        self.id = None

    def call(self, action, data):
        if action == "choose":
            return {"path": choose()}
        if action == "scan":
            self.id = None
            folder = b.local(data["folder"])
            b.require(folder.is_dir(), "Escolha a pasta dos ZIPs.")
            game = b.local(data["game"]) if data["game"] else None
            if game:
                b.require(b.local(game / "bin/x64/Cyberpunk2077.exe", True).is_file(),
                          "Escolha a pasta que contém bin/x64/Cyberpunk2077.exe.")
                b.independent(folder, game)
            issues = []
            mods = b.catalog(folder, game, rejected=issues)
            self.mods, self.folder, self.game = mods, folder, game
            self.id = secrets.token_hex(12)
            cards = []
            for name, mod in mods.items():
                files = list(mod["files"].values())
                cards.append(dict(name=name, sha=mod["sha"], version=mod["version"], deps=mod["deps"],
                                  known=mod["known"], installed=mod["installed"],
                                  provides=mod["provides"], evidence=mod["evidence"],
                                  options={dep: list(b.candidates(mods, dep, version))
                                           for dep, version in mod["deps"].items()},
                                  changed=any(f[4] is False for f in files),
                                  found=sum(f[4] is not None for f in files),
                                  files=[f[0] for f in files], size=sum(f[2] for f in files)))
            return dict(id=self.id, mods=cards, issues=issues)
        b.require(self.id and data["id"] == self.id, "Verifique as pastas novamente.")
        selection = data["selection"]
        warnings = []
        entries = b.plan(self.mods, selection, warnings.append)
        if action == "plan":
            return dict(count=len(entries), warnings=warnings)
        b.require(action == "generate" and self.game, "Escolha a pasta do jogo.")
        output = self.folder / datetime.now().strftime("mod-butler-%Y%m%d-%H%M%S.zip")
        b.generate(self.folder, self.game, selection, output, self.mods)
        return {"output": str(output)}


class Handler(BaseHTTPRequestHandler):
    def respond(self, content, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.send_error(403)
        if self.path == "/":
            return self.respond((DIST / "index.html").read_bytes().replace(
                b"__TOKEN__", TOKEN.encode()), "text/html; charset=utf-8")
        if b.re.fullmatch(r"/assets/[\w.-]+\.(js|css)", self.path):
            asset = DIST / self.path[1:]
            if asset.is_file():
                return self.respond(asset.read_bytes(),
                                    "text/css" if asset.suffix == ".css" else "text/javascript")
        self.send_error(404)

    def do_POST(self):
        if (self.headers.get("Host") != self.server.host or
                self.headers.get("Origin") != "http://" + self.server.host or
                self.headers.get("X-Butler") != TOKEN):
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            b.require(0 < length <= 128000, "Pedido inválido.")
            result = self.server.session.call(self.path[1:], json.loads(self.rfile.read(length)))
        except Exception as exc:
            result = {"error": str(exc)}
        self.respond(json.dumps(result).encode(), "application/json")


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        server.session = Session()
        url = "http://" + server.host
        print(url, flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        server.serve_forever()
