"""Interface local do Mod Butler."""
import json
import secrets
import os
import sqlite3
import subprocess
import time
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import butler as b
import nexus
from removal import Removal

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
    def __init__(self, database=None):
        self.mods = {}
        self.confirmed = {}
        self.store = nexus.Associations(database or Path(os.environ["LOCALAPPDATA"]) / "Mod Butler" / "nexus.sqlite3")
        self.id = None
        self.preview = None

    def removal_plan(self, selection):
        mods = self.prepare(b.catalog(self.folder, self.game), self.game)
        b.require(mods == self.mods, "O jogo ou os ZIPs mudaram. Verifique as pastas novamente.")
        return self.removal.plan(mods, selection)

    def prepare(self, mods, game, record=False):
        nexus.enrich(mods, self.confirmed)
        if not game:
            return mods
        previous = self.store.verified_files(os.path.normcase(str(game.resolve())), mods, record)
        for mod in mods.values():
            for key, entry in mod["files"].items():
                if entry[4] is True:
                    previous.setdefault((key, entry[2], entry[3]), set()).add(nexus.identity(mod))
        for mod in mods.values():
            owner = nexus.identity(mod)
            mod["updates"] = {}
            if not owner:
                continue
            for key, entry in mod["files"].items():
                if entry[4] is not False:
                    continue
                dest = b.local(game / entry[0])
                if not dest.is_file() or dest.stat().st_nlink != 1:
                    continue
                fingerprint = (key, dest.stat().st_size, b.file_hash(dest))
                if previous.get(fingerprint) == {owner}:
                    mod["updates"][key] = fingerprint
        return mods

    def call(self, action, data, progress=None):
        if action == "theme":
            b.local(self.store.path, missing=True)
            return dict(theme=self.store.theme(data["theme"]))
        if action in ("folders", "forget"):
            database = b.local(self.store.path, missing=True)
            if action == "forget":
                if database.exists():
                    self.store.save_folders(None, None)
                self.id = None
                self.mods = {}
                return {}
            return {"paths": self.store.folders()}
        if action == "choose":
            return {"path": choose()}
        if action == "scan":
            self.id = None
            self.preview = None
            b.require(str(data["folder"]).strip(), "Escolha a pasta dos ZIPs.")
            try:
                folder = b.local(data["folder"])
                with os.scandir(folder) as listing:
                    next(listing, None)
            except (OSError, ValueError) as exc:
                raise ValueError("Não consegui abrir a pasta dos ZIPs. Reconecte a unidade ou escolha outra pasta.") from exc
            database = b.local(self.store.path, missing=True)
            b.independent(database, folder)
            game = None
            warning = ""
            if data["game"]:
                try:
                    root = b.local(data["game"])
                    b.require(b.local(root / "bin/x64/Cyberpunk2077.exe", True).is_file(),
                              "Jogo não encontrado.")
                except (OSError, ValueError):
                    warning = ("Não consegui verificar o jogo. Você pode consultar os ZIPs. "
                               "Reconecte a unidade ou escolha a pasta que contém bin/x64/Cyberpunk2077.exe.")
                else:
                    b.independent(folder, root)
                    b.independent(database, root)
                    game = root
            issues = []
            mods = b.catalog(folder, game, rejected=issues, progress=progress)
            try:
                self.confirmed, notices = self.store.resolve(mods, progress)
                if not warning:
                    self.store.save_folders(folder, game)
            except (OSError, sqlite3.Error, json.JSONDecodeError) as exc:
                raise ValueError("Não foi possível acessar o histórico do Nexus. Confira o acesso à pasta local do Mod Butler.") from exc
            self.mods, self.folder, self.game = self.prepare(mods, game, record=True), folder, game
            self.removal = Removal(self.store, game, folder) if game else None
            inactive = self.removal.record(mods) if game else set()
            self.id = secrets.token_hex(12)
            cards = []
            for name, mod in mods.items():
                files = list(mod["files"].values())
                cards.append(dict(name=name, retired=mod["sha"] in inactive, sha=mod["sha"], version=mod["version"], deps=mod["deps"],
                                  known=mod["known"], installed=mod["installed"],
                                  notice=notices.get(mod["sha"]),
                                  nexus=mod["nexus"], remote=mod["remote"],
                                  provides=mod["provides"], evidence=mod["evidence"],
                                  options={dep: list(b.candidates(mods, dep, version))
                                           for dep, version in mod["deps"].items()},
                                  changed=any(f[4] is False for k,f in mod["files"].items() if k not in mod.get("updates", {})),
                                  update=bool(mod.get("updates")),
                                  found=sum(f[4] is not None for f in files),
                                  files=[f[0] for f in files], size=sum(f[2] for f in files)))
            self.paths = dict(folder=str(folder), game=str(game or data["game"] or ""))
            return dict(id=self.id, mods=cards, issues=issues, paths=self.paths,
                        gameReady=bool(game), warning=warning, undo=self.removal.latest() if game else None)
        b.require(self.id and data["id"] == self.id, "Verifique as pastas novamente.")
        if action in ("preview", "remove", "undo"):
            b.require(self.game and self.removal, "Verifique a pasta do jogo.")
            if action == "preview":
                self.preview = None
                plan = self.removal_plan(data["selection"])
                token = secrets.token_hex(16)
                self.preview = token, plan
                return dict(token=token, names=plan["names"], blockers=plan["blockers"],
                            preserve=plan["preserve"], remove=[f["path"] for f in plan["remove"]])
            b.require(data.get("confirm") is True, "Confirme a operação.")
            if action == "remove":
                b.require(self.preview and data["token"] == self.preview[0], "Revise a retirada novamente.")
                _, plan = self.preview
            self.preview = self.id = None
            try:
                if action == "undo":
                    return dict(count=self.removal.undo(data["token"]))
                return dict(count=self.removal.execute(plan, lambda: self.removal_plan(plan["names"])))
            except (OSError, ValueError, sqlite3.Error) as exc:
                return dict(stopped=str(exc), count=self.removal.completed)
        if action == "associate":
            mod = self.mods[data["name"]]
            info = nexus.lookup(data["url"])
            b.require(b.file_hash(b.local(mod["path"])) == mod["sha"],
                      "O ZIP mudou. Verifique as pastas novamente.")
            self.store.save(mod["sha"], info)
            return self.call("scan", self.paths, progress)
        selection = data["selection"]
        if action == "plan":
            conflicts = b.file_conflicts(self.mods, selection)
            if conflicts:
                first = next(iter(conflicts))
                other = next(iter(conflicts[first].values()))[0]
                return dict(count=0, warnings=[], conflicts=conflicts,
                            conflictMessage=f"Conflito entre {first} e {other}. Selecione apenas um deles.")
        warnings = []
        missing = []
        entries = b.plan(self.mods, selection, warnings.append, missing=missing)
        if action == "plan":
            changes = [dict(path=entry[0], mod=owners[0]) for entry, owners in entries.values()
                       if entry[4] is False]
            return dict(count=len(entries), warnings=warnings, changes=changes, missing=missing)
        b.require(action == "generate" and self.game, "Escolha a pasta do jogo.")
        if missing:
            b.require(data.get("confirmed") == missing,
                      f"{missing[0]['parent']} exige {missing[0]['dependency']}. Confira as dependências.")
        output = self.folder / datetime.now().strftime("mod-butler-%Y%m%d-%H%M%S.zip")
        b.generate(self.folder, self.game, selection, output, self.mods,
                   enrich=lambda mods: self.prepare(mods, self.game), confirmed=missing)
        return {"output": str(output)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        if sys.stderr is not None:
            super().log_message(*args)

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
            try:
                b.local(self.server.session.store.path, missing=True)
                theme = self.server.session.store.theme()
            except (OSError, ValueError, sqlite3.Error):
                theme = "light"
            return self.respond((DIST / "index.html").read_bytes().replace(
                b"__TOKEN__", TOKEN.encode()).replace(b"__THEME__", theme.encode()), "text/html; charset=utf-8")
        if self.path == "/modbutler.ico":
            return self.respond((DIST / "modbutler.ico").read_bytes(), "image/x-icon")
        if b.re.fullmatch(r"/assets/[\w.-]+\.(js|css)", self.path):
            asset = DIST / self.path[1:]
            if asset.is_file():
                return self.respond(asset.read_bytes(),
                                    "text/css" if asset.suffix == ".css" else "text/javascript")
        self.send_error(404)

    def stream_scan(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()

        def emit(record):
            self.wfile.write((json.dumps(record) + "\n").encode())
            self.wfile.flush()

        def progress(stage, done, total, name):
            emit({"progress": dict(stage=stage, done=done, total=total, name=name)})

        try:
            try:
                result = self.server.session.call(self.path[1:], data, progress)
            except ConnectionError:
                return
            except Exception as exc:
                emit({"error": str(exc)})
                return
            emit({"result": result})
        except ConnectionError:
            pass
        finally:
            self.server.last = time.monotonic()

    def do_POST(self):
        if (self.headers.get("Host") != self.server.host or
                self.headers.get("Origin") != "http://" + self.server.host or
                self.headers.get("X-Butler") != TOKEN):
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            b.require(0 < length <= 128000, "Pedido inválido.")
            data = json.loads(self.rfile.read(length))
            if self.path in ("/scan", "/associate") and self.headers.get("Accept") == "application/x-ndjson":
                return self.stream_scan(data)
            if self.path in ("/close", "/ping"):
                self.server.closing = self.path == "/close"
                result = {}
            else:
                result = self.server.session.call(self.path[1:], data)
        except Exception as exc:
            result = {"error": str(exc)}
        self.server.last = time.monotonic()
        self.respond(json.dumps(result).encode(), "application/json")


def launch():
    # O processo visível aguarda o endereço do servidor antes de abrir o navegador.
    child = subprocess.Popen([str(Path(sys.executable).with_name("pythonw.exe")),
                              "-I", "-B", __file__, "--background"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True)
    with child.stdout:
        url = child.stdout.readline().strip()
    if not url.startswith("http://127.0.0.1:") or not webbrowser.open(url):
        child.terminate()
        raise RuntimeError("Não foi possível abrir o navegador.")


if __name__ == "__main__":
    if "--launch" in sys.argv:
        launch()
        sys.exit(0)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        server.session = Session()
        if "--check" in sys.argv:
            import tkinter
            import ssl
            import ctypes
            window = tkinter.Tk()
            window.withdraw()
            window.destroy()
            ssl.create_default_context()
            b.require((DIST / "index.html").is_file(), "Interface ausente.")
            sys.exit(0)
        url = "http://" + server.host
        print(url, flush=True)
        if "--no-browser" not in sys.argv and "--background" not in sys.argv:
            webbrowser.open(url)
        server.timeout = 2
        server.closing = False
        server.last = time.monotonic()
        while not server.closing and time.monotonic() - server.last < 600:
            server.handle_request()
