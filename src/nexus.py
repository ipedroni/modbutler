"""Consulta opcional ao Nexus Mods. URLs fornecidas nunca são acessadas diretamente."""
import http.client
import json
import re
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
PLUGINS = {"4198": "archivexl", "7780": "codeware", "4197": "tweakxl"}


def suggestion(name, provides):
    ids = [i for i, tool in TOOLS.items() if tool in provides]
    if len(ids) == 1:
        return BASE + ids[0]
    match = re.search(r"(?:^|[ -])([1-9][0-9]{0,8})[ -]v?[0-9]+(?:[.-][0-9]+)+(?:[ -]|$)", name)
    return BASE + match[1] if match else ""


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
            raise ValueError(f"Nexus indisponível (HTTP {response.status}). Confira a URL e tente novamente.")
        return json.loads(response.read(1024 * 1024))
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
        raise ValueError("Não foi possível consultar o Nexus. Confira a conexão e a URL do mod.") from exc
    finally:
        connection.close()


def lookup(url):
    number = mod_id(url)
    data = fetch(number)
    mod = (data.get("data") or {}).get("mod")
    if data.get("errors") or not mod or str(mod["modId"]) != number:
        raise ValueError("Mod não encontrado ou inacessível. Cole a URL correta e tente novamente.")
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
        if info["id"] not in TOOLS and info["id"] not in PLUGINS:
            mod["ids"].append(info["id"])
        for row in info["rows"]:
            if row["enforce"]:
                key = TOOLS.get(row["id"], "Nexus #" + row["id"])
                mod["deps"].setdefault(key, "*")
                mod["remote"][key] = row["name"]
    return mods
