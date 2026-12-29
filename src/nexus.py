"""Consulta automática ao Nexus Mods. URLs fornecidas nunca são acessadas diretamente."""
import http.client
import json
import re
import sqlite3
import time
from contextlib import closing
from urllib.parse import urlsplit

GAME = "3333"
BASE = "https://www.nexusmods.com/cyberpunk2077/mods/"
QUERY = """query ModButler($id: ID!) {
  mod(gameId: 3333, modId: $id) {
    modId name legacyModRequirementsEnabled
    modRequirements {
      nexusRequirements(count: 50) {
        totalCount nodes { modId gameId modName notes externalRequirement }
      }
      dlcRequirements { gameExpansion { name } notes }
    }
  }
}"""
TOOLS = {"107": "CET", "2380": "RED4ext", "1511": "redscript"}
PLUGINS = {"4198": "archivexl", "7780": "codeware", "4197": "tweakxl", "4575": "input_loader"}


class NotFound(ValueError):
    pass


def suggestion(name, provides):
    ids = [i for i, tool in TOOLS.items() if tool in provides]
    if len(ids) == 1:
        return BASE + ids[0]
    if ids:
        return ""
    # Nomes do Nexus e de gerenciadores. Nunca interpretar a data como ID.
    pattern = r"[ _-]([1-9][0-9]{0,8})[ _-]v?[0-9]+(?:[.-][0-9]+)+(?:[ _-]|$)"
    matches = re.findall(pattern, name, re.I)
    return BASE + matches[0] if len(matches) == 1 else ""


def mod_id(url):
    parsed = urlsplit(url.strip())
    match = re.fullmatch(r"/cyberpunk2077/mods/([1-9][0-9]{0,8})/?", parsed.path)
    if parsed.scheme != "https" or parsed.netloc.lower() not in ("www.nexusmods.com", "nexusmods.com") or not match:
        raise ValueError("Cole a URL correta da página do mod de Cyberpunk 2077 no Nexus Mods.")
    return match[1]


def fetch(number):
    connection = http.client.HTTPSConnection("api.nexusmods.com", timeout=9)
    try:
        payload = json.dumps({"query": QUERY, "variables": {"id": number}})
        connection.request("POST", "/v2/graphql", payload,
                           {"Content-Type": "application/json", "User-Agent": "ModButler/1"})
        response = connection.getresponse()
        if response.status == 429:
            raise ValueError("O Nexus limitou as consultas. Aguarde e tente novamente.")
        if response.status != 200:
            raise ValueError(f"Nexus indisponível (HTTP {response.status}). Tente novamente mais tarde.")
        return json.loads(response.read(1024 * 1024))
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
        raise ValueError("Não foi possível consultar o Nexus. Confira a conexão e tente novamente.") from exc
    finally:
        connection.close()


def lookup(url):
    number = mod_id(url)
    data = fetch(number)
    mod = (data.get("data") or {}).get("mod")
    if data.get("errors"):
        messages = " ".join(str(e.get("message", "")) for e in data["errors"])
        if not re.search(r"not found|could not find|does not exist", messages, re.I):
            raise ValueError("O Nexus não conseguiu responder. Tente novamente mais tarde.")
    if not mod or str(mod["modId"]) != number:
        raise NotFound("Mod não encontrado. Cole a URL correta do Nexus Mods.")
    requirements = mod["modRequirements"]
    page = requirements["nexusRequirements"]
    rows = []
    for item in page["nodes"]:
        local = not item["externalRequirement"] and str(item["gameId"]) == GAME
        notes = (item["notes"] or "").strip()
        rows.append(dict(name=item["modName"], notes=notes,
                         id=str(item["modId"]) if local else None,
                         enforce=bool(mod["legacyModRequirementsEnabled"] and local and not notes)))
    for item in requirements["dlcRequirements"]:
        rows.append(dict(name=item["gameExpansion"]["name"], notes=item["notes"], id=None, enforce=False))
    return dict(id=number, name=mod["name"], url=BASE + number, rows=rows,
                partial=not mod["legacyModRequirementsEnabled"] or page["totalCount"] != len(page["nodes"]))


def enrich(mods, confirmed):
    for mod in mods.values():
        info = confirmed.get(mod["sha"])
        mod["nexus"] = info
        mod["remote"] = {}
        mod["ids"] = [i for i, tool in TOOLS.items() if tool in mod["provides"]]
        for i, plugin in PLUGINS.items():
            if f"red4ext/plugins/{plugin}/{plugin}.dll" in mod["files"]:
                mod["ids"].append(i)
        if not info:
            continue
        if not info["partial"]:
            mod["known"] = True
        if info["id"] not in TOOLS and info["id"] not in PLUGINS:
            mod["ids"].append(info["id"])
        for row in info["rows"]:
            if row["enforce"]:
                key = TOOLS.get(row["id"], "Nexus #" + row["id"])
                mod["deps"].setdefault(key, "*")
                mod["remote"][key] = row["name"]
    return mods

TTL = 24 * 60 * 60


def guess(name, mod):
    ids = [i for i, tool in TOOLS.items() if tool in mod["provides"]]
    ids.extend(i for i, plugin in PLUGINS.items()
               if f"red4ext/plugins/{plugin}/{plugin}.dll" in mod["files"])
    if ids:
        return BASE + ids[0] if len(ids) == 1 else ""
    return suggestion(name.rsplit("/", 1)[-1], [])


def compatible(name, mod, info):
    if any(tool in mod["provides"] for tool in TOOLS.values()) or any(
            f"red4ext/plugins/{p}/{p}.dll" in mod["files"] for p in PLUGINS.values()):
        return guess(name, mod) == info["url"]
    # Um ID extraído de um nome só é suficiente com evidência no título.
    def compact(value):
        return re.sub(r"[\W_]+", "", value.casefold())
    prefix = re.split(r"[ _-]" + info["id"] + r"[ _-]", name.rsplit("/", 1)[-1], maxsplit=1)[0]
    title, label = compact(info["name"]), compact(prefix)
    return bool(title and label and (title == label or
                (min(len(label), len(title)) >= 4 and (title in label or label in title))))


def identity(mod):
    ids = set(mod.get("ids", []))
    return next(iter(ids)) if len(ids) == 1 else ""


class Associations:
    def __init__(self, path):
        self.path = path

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=3)
        db.execute("""CREATE TABLE IF NOT EXISTS associations(
                   sha TEXT PRIMARY KEY, info TEXT NOT NULL, updated INTEGER NOT NULL)""")
        return db

    def verified_files(self, root, mods, record):
        # Conserva as provas por instalação mesmo se o ZIP antigo sair da biblioteca.
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS verified_files(
                root TEXT NOT NULL, archive TEXT NOT NULL, owner TEXT NOT NULL,
                path TEXT NOT NULL, size INTEGER NOT NULL, digest TEXT NOT NULL,
                PRIMARY KEY(root, archive, path))""")
            if record:
                for mod in mods.values():
                    if not mod["installed"]:
                        continue
                    owner = identity(mod)
                    db.execute("DELETE FROM verified_files WHERE root=? AND archive=?", (root, mod["sha"]))
                    db.executemany("INSERT INTO verified_files VALUES(?,?,?,?,?,?)",
                        ((root, mod["sha"], owner, key, entry[2], entry[3])
                         for key, entry in mod["files"].items()))
            result = {}
            for path, size, digest, owner in db.execute(
                    "SELECT path,size,digest,owner FROM verified_files WHERE root=?", (root,)):
                result.setdefault((path, size, digest), set()).add(owner)
            return result

    def theme(self, value=None):
        if value is None and not self.path.exists():
            return "light"
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS appearance(id INTEGER PRIMARY KEY, theme TEXT)")
            if value in ("light", "dark"):
                db.execute("INSERT OR REPLACE INTO appearance VALUES(1,?)", (value,))
            row = db.execute("SELECT theme FROM appearance WHERE id=1").fetchone()
            return "dark" if row == ("dark",) else "light"

    def folders(self):
        if not self.path.exists():
            return None
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name = ?", ("folders",)).fetchone():
                return None
            row = db.execute("SELECT folder, game FROM folders WHERE id=1").fetchone()
            return dict(folder=row[0], game=row[1]) if row else None

    def save_folders(self, folder, game):
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS folders(
                       id INTEGER PRIMARY KEY CHECK(id=1), folder TEXT NOT NULL, game TEXT NOT NULL)""")
            if folder is None:
                db.execute("DELETE FROM folders WHERE id=1")
            else:
                db.execute("INSERT OR REPLACE INTO folders VALUES(1,?,?)",
                           (str(folder), str(game) if game else ""))

    def save(self, sha, info):
        with closing(self.connect()) as db, db:
            db.execute("INSERT OR REPLACE INTO associations VALUES(?,?,?)",
                       (sha, json.dumps(info), int(time.time())))

    def resolve(self, mods, progress=None):
        current, notices, cache = {}, {}, {}
        with closing(self.connect()) as db:
            for sha in {m["sha"] for m in mods.values()}:
                row = db.execute("SELECT info, updated FROM associations WHERE sha=?", (sha,)).fetchone()
                if row:
                    cache[sha] = (json.loads(row[0]), row[1])
        results = {}
        unavailable = False
        for index, (name, mod) in enumerate(mods.items()):
            sha = mod["sha"]
            if progress:
                progress("check", index, len(mods), name)
            if sha in current:
                continue
            previous, stamp = cache.get(sha, (None, 0))
            if previous:
                current[sha] = previous
                if 0 <= time.time() - stamp < TTL:
                    if progress:
                        progress("cache", index, len(mods), name)
                    continue
            url = previous["url"] if previous else guess(name, mod)
            if not url:
                notices[sha] = "missing"
                continue
            if url not in results:
                if unavailable:
                    notices[sha] = "offline"
                    continue
                try:
                    if progress:
                        progress("nexus", index, len(mods), name)
                    results[url] = lookup(url)
                except NotFound:
                    results[url] = None
                except (ValueError, KeyError, TypeError, AttributeError, OSError):
                    unavailable = True
                    notices[sha] = "offline"
                    continue
            info = results[url]
            if not info or (not previous and not compatible(name, mod, info)):
                notices[sha] = "missing"
                continue
            self.save(sha, info)
            current[sha] = info
            notices.pop(sha, None)
        if progress:
            progress("check", len(mods), len(mods), "")
        return current, notices
