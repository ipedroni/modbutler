"""Mod Butler - planejamento local e geração de pacotes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import zlib
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED

MAX_FILES = 4096
MAX_BYTES = 2 * 1024**3
PREFIX = "archive/pc/mod/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local(path, missing=False):
    path = Path(path)
    require(".." not in path.parts and not str(path).startswith(("\\", "//")),
            f"Caminho local inválido: {path}")
    require(not path.drive or path.is_absolute(), f"Unidade sem raiz: {path}")
    path = path.absolute()
    for part in [*reversed(path.parents), path]:
        try:
            info = part.lstat()
        except FileNotFoundError:
            if missing:
                return path
            raise
        require(not stat.S_ISLNK(info.st_mode) and
                not getattr(info, "st_file_attributes", 0) & 0x400,
                f"Link ou junção: {part}")
    return path


def independent(path, root):
    require(not path.is_relative_to(root) and not path.resolve().is_relative_to(root.resolve()),
            f"Escolha um local fora do jogo: {path}")


def digest(stream, size, target=None, *, data_only=False):
    sha = hashlib.sha256()
    while chunk := stream.read(1024 * 512):
        if data_only:
            require(not chunk.startswith(b"MZ"), "Um arquivo de dados tem cabeçalho de executável do Windows.")
            data_only = False
        size -= len(chunk)
        require(size >= 0, "Tamanho excedido")
        sha.update(chunk)
        if target is not None:
            target.write(chunk)
    require(size == 0, "Leitura incompleta")
    return sha.hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return digest(stream, os.fstat(stream.fileno()).st_size)


HINT = r"r6/config/redsuserhints/[^/]+\.toml"
CET_MODS = "bin/x64/plugins/cyber_engine_tweaks/mods/"
PLUGIN_ROOT = "red4ext/plugins/"
# Apenas raízes próprias de mods. Não inferir posse em áreas mistas do jogo.
LOOSE_ENTRIES = {
    PREFIX: {"archive", "xl"},
    "r6/scripts/": {"reds"},
    "r6/tweaks/": {"yaml", "yml", "tweak"},
    "r6/input/": {"xml"},
}
MOD_ROOTS = (*LOOSE_ENTRIES, CET_MODS, PLUGIN_ROOT)
NATIVE_PLUGIN = r"red4ext/plugins/(?P<plugin>[^/]+)/(?P=plugin)(?:_rs)?\.dll"
INPUT_LOADER_FILES = {
    "r6/cache/inputcontexts.xml",
    "r6/cache/inputusermappings.xml",
    "engine/config/platform/pc/input_loader.ini",
}
PRIMARY = (
    HINT,
    r"archive/pc/mod/[^/]+\.(?:archive|xl)",
    r"r6/scripts/(?:[^/]+/)*[^/]+\.reds",
    r"r6/tweaks/(?:[^/]+/)*[^/]+\.(?:yaml|yml|tweak)",
    r"r6/input/[^/]+\.xml",
    CET_MODS + r"[^/]+/(?:[^/]+/)*[^/]+\.(?:lua|json)",
    CET_MODS + r"[^/]+/character-presets/(?:[^/]+/)*[^/]+\.acu\.preset",
)
# Uma pasta só ganha suporte a complementos se o mesmo ZIP trouxer a entrada principal.
SCOPES = (
    (CET_MODS, r"init\.lua"),
    ("r6/scripts/", r"(?:[^/]+/)*[^/]+\.reds"),
    ("r6/tweaks/", r"(?:[^/]+/)*[^/]+\.(?:tweak|ya?ml)"),
    (PLUGIN_ROOT, r"[^/]+\.dll"),
)
LICENSE = r"(?:licen[cs]e|copying|notice|authors|credits|third[_-]?party[_-]?licen[cs]es?)(?:\.md|\.txt)?"
DATA_TYPES = frozenset("txt md json jsonc yaml yml toml ini cfg xml csv tsv preset png jpg jpeg webp dds ttf otf".split())
ACTIVE_SUFFIX = re.compile(r"\.(?:exe|dll|asi|bat|cmd|ps1|vbs|js|lnk|scr|msi|com|hta|reg|url|lua|reds)(?:\.|$)")


def data_owners(keys):
    """Indexa os pontos de entrada antes de classificar os complementos do ZIP."""
    folders, stems = set(), set()
    for key in keys:
        parent, _, leaf = key.rpartition("/")
        stem, _, ext = leaf.rpartition(".")
        if (stem and not stem.startswith(".") and not ACTIVE_SUFFIX.search(stem)
                and ext in LOOSE_ENTRIES.get(parent + "/", ())):
            # Exemplo: X.archive permite X.json e X/lang/pt.csv, nunca Y.json.
            stems.add(parent + "/" + stem)
        for prefix, entry in SCOPES:
            if not key.startswith(prefix):
                continue
            name, _, rest = key[len(prefix):].partition("/")
            if prefix == PLUGIN_ROOT and not re.fullmatch(NATIVE_PLUGIN, key):
                continue
            if re.fullmatch(entry, rest):
                folders.add(prefix + name)
    return folders, stems


PLUGIN_CONTENT = {
    "bundle": frozenset({"archive", "xl"}),
    "scripts": frozenset({"reds"}),
    "data": frozenset({"dat"}),
}


def classify(key, owners, extra):
    folders, stems = owners
    if key in INPUT_LOADER_FILES:
        return "data" if folders.intersection({"red4ext/plugins/input_loader", "red4ext/plugins/inputloader"}) else "outside"
    if ACTIVE_SUFFIX.search(key.rsplit("/", 1)[-1].rsplit(".", 1)[0]):
        return "blocked"
    if re.fullmatch(NATIVE_PLUGIN, key):
        folder = key.split("/")[2]
        return "blocked" if folder.startswith(".") or ACTIVE_SUFFIX.search(folder) else "primary"
    if any(re.fullmatch(pattern, key) for pattern in (*PRIMARY, *extra)):
        return "primary"
    leaf = key.rsplit("/", 1)[-1]
    if leaf in {"desktop.ini", "autorun.inf"}:
        return "blocked"
    ext = leaf.rpartition(".")[2]
    data = re.fullmatch(LICENSE, leaf) or ("." in leaf and ext in DATA_TYPES)
    if data and key.rpartition(".")[0] in stems:
        return "data"
    for prefix in MOD_ROOTS:
        if not key.startswith(prefix):
            continue
        name, _, rest = key[len(prefix):].partition("/")
        owner = prefix + name
        if not rest or (owner not in folders and owner not in stems):
            return "unowned"
        if any(ACTIVE_SUFFIX.search(part) for part in rest.split("/")[:-1]):
            return "blocked"
        if prefix == PLUGIN_ROOT:
            section, _, relative = rest.partition("/")
            stem, _, suffix = leaf.rpartition(".")
            if relative and stem and suffix in PLUGIN_CONTENT.get(section, ()):
                return "data"
        if ACTIVE_SUFFIX.search(leaf):
            return "blocked"
        if data:
            return "data"
        if prefix == PLUGIN_ROOT and leaf.endswith(".pdb"):
            return "data"
        return "blocked"
    return "outside"


def check_tree(keys):
    for key in keys:
        parts = key.split("/")
        for n in range(1, len(parts)):
            require("/".join(parts[:n]) not in keys,
                    f"Um arquivo também aparece como pasta: {key}")


# Conjuntos mínimos de identificação. A estrutura não autentica os binários.
FRAMEWORKS = {
    "CET": (
        {"bin/x64/version.dll", "bin/x64/plugins/cyber_engine_tweaks.asi", "bin/x64/global.ini"},
        (r"bin/x64/license(?:-exception|-mit)?",
         rf"bin/x64/plugins/cyber_engine_tweaks/scripts/(?:[^/]+/)*{LICENSE}",
         r"bin/x64/plugins/cyber_engine_tweaks\.pdb",
         r"bin/x64/plugins/cyber_engine_tweaks/(?:thirdparty_licenses|tweakdb/(?:usedhashes|tweakdbstr)\.kark)",
         r"bin/x64/plugins/cyber_engine_tweaks/(?:fonts|scripts)/(?:[^/]+/)*[^/]+\.(?:lua|ttf|otf|txt|json|md)")),
    "RED4ext": (
        {"bin/x64/winmm.dll", "red4ext/red4ext.dll"},
        (r"red4ext/(?:license\.txt|third_party_licenses\.txt|red4ext\.pdb)",
         r"bin/x64/(?:winmm|red4ext\.loader)\.pdb")),
    "redscript": (
        {"engine/tools/scc.exe", "engine/config/base/scripts.ini"},
        (r"engine/tools/scc\.pdb", r"engine/tools/scc_lib\.dll", r"r6/config/cybercmd/scc\.toml")),
}
ALIASES = {name.lower(): name for name in FRAMEWORKS}
ALIASES.update({"cyber engine tweaks": "CET", "cyber_engine_tweaks": "CET"})


def framework_info(keys):
    provided = []
    extra = []
    for name, (required, patterns) in FRAMEWORKS.items():
        if required.intersection(keys):
            missing = sorted(required.difference(keys))
            require(not missing, f"{name} incompleto. Confira {', '.join(sorted(required))}.")
            provided.append(name)
            extra.extend(patterns)
            extra.extend(map(re.escape, required))
    return provided, extra


def requirements(files, declared):
    deps = {}
    for key, version in declared.items():
        name = ALIASES.get(key.casefold(), key)
        require(name not in deps or deps[name] == version, f"Requisitos divergentes para {name}")
        deps[name] = version
    evidence = {}
    for key, item in files.items():
        if key.endswith(".reds") and key.startswith(("r6/scripts/", "red4ext/plugins/")):
            evidence["redscript"] = item[0]
        if key.startswith("red4ext/plugins/") and key.endswith(".dll"):
            evidence["RED4ext"] = item[0]
        if re.fullmatch(r"bin/x64/plugins/cyber_engine_tweaks/mods/[^/]+/init\.lua", key):
            evidence["CET"] = item[0]
    for name in evidence:
        deps.setdefault(name, "*")
    return deps, evidence


def candidates(mods, name, version):
    for key, mod in mods.items():
        matches = name in mod["provides"] if name in FRAMEWORKS else key == name or key.rsplit("/", 1)[-1] == name
        if name.startswith("Nexus #"):
            matches = name[7:] in mod.get("ids", [])
        if matches and (version == "*" or version == mod["version"]):
            yield key


def layout(items):
    paths = []
    for item in items:
        name = item.orig_filename.replace("\\", "/")
        parts = name.removesuffix("/").split("/")
        require(len(parts) <= 64 and len(name) <= 4096, "Caminho longo ou profundo demais.")
        require(all(p and p[-1] not in ". " and not os.path.isreserved(p)
                    and not re.search(r'[<>:"|?*\x00-\x1f]', p) for p in parts),
                f"Caminho inválido: {name}")
        if not name.endswith("/"):
            paths.append(parts)
    # Remova somente níveis comuns a todas as entradas antes da raiz do jogo.
    depth = 0
    for level in zip(*paths):
        root = level[0].casefold()
        if len(set(level)) != 1 or root in {"archive", "r6", "bin", "red4ext", "engine", "mods", "plugins"}:
            break
        if any(len(p) == depth + 1 for p in paths):
            break
        require(not re.match(r"^(?:optional|options?|variants?|extras?|fomod)(?:[\W_0-9]|$)", root),
                "Variante opcional. Revise o pacote.")
        depth += 1
    return depth



def inspect_zip(path, game):
    files = {}
    total = 0
    expansion_excess = 0
    with ZipFile(path) as archive:
        require(len(archive.filelist) <= MAX_FILES, "Entradas demais")
        depth = layout(archive.filelist)
        names = [item.orig_filename.replace("\\", "/") for item in archive.filelist]
        names = [n.split("/", depth)[-1] if not n.endswith("/") else n for n in names]
        keys = {n.casefold() for n in names if not n.endswith("/")}
        _, extra = framework_info(keys)
        check_tree(keys)
        owners = data_owners(keys)
        if INPUT_LOADER_FILES.intersection(keys):
            require(INPUT_LOADER_FILES <= keys and any(
                f"red4ext/plugins/{plugin}/{plugin}.dll" in keys for plugin in ("input_loader", "inputloader")),
                "Input Loader incompleto. Use o ZIP com o plugin, os dois XMLs de cache e o arquivo INI.")
        unsupported = {}
        for item, name in zip(archive.infolist(), names, strict=True):
            mode = stat.S_IFMT(item.external_attr >> 16)
            require(not item.flag_bits & 1 and not item.external_attr & 0x400
                    and mode in (0, stat.S_IFREG, stat.S_IFDIR)
                    and item.compress_type in (ZIP_DEFLATED, ZIP_STORED),
                    f"Entrada sem suporte: {name}")
            if name.endswith("/") and not item.file_size:
                continue
            key = name.casefold()
            kind = classify(key, owners, extra)
            if mode == stat.S_IFDIR or kind not in ("primary", "data"):
                reason = {"outside": "destino não autorizado", "unowned": "sem entrada principal compatível na pasta",
                          "blocked": "tipo de arquivo não autorizado"}.get(kind, "pasta inválida")
                unsupported.setdefault(reason, []).append(name)
                continue
            require(key not in files, f"Caminho duplicado: {name}")
            total += item.file_size
            require(total <= MAX_BYTES, "O ZIP ultrapassa 2 GiB após a extração.")
            # Pequenos textos repetitivos podem superar 200:1. Limite a exceção por ZIP.
            excess = max(0, item.file_size - 200 * item.compress_size)
            if key.endswith(".xl"):
                expansion_excess += excess
                require(expansion_excess <= 16 * 1024**2,
                        f"Expansão acima do limite para ArchiveXL: {name}")
            else:
                require(not excess, f"Expansão acima do limite de 200 vezes: {name}")
            require(item.file_size or key.endswith(".xl") or re.fullmatch(HINT, key),
                    f"O arquivo está vazio e não pode ser incluído: {name}")
            with archive.open(item) as source:
                sha = digest(source, item.file_size, data_only=kind == "data")
            dest = local(game / name, missing=True) if game else None
            same = None
            if dest and dest.exists():
                same = (dest.is_file() and dest.stat().st_size == item.file_size
                        and file_hash(dest) == sha)
            files[key] = (name, item.filename, item.file_size, sha, same)
    if unsupported:
        groups = []
        for reason, names in unsupported.items():
            lines = [f"{reason.capitalize()} ({len(names)})", *names[:50]]
            if len(names) > 50:
                lines.append(f"Mais {len(names) - 50} caminhos com o mesmo motivo.")
            groups.append("\n".join(lines))
        raise ValueError("\n\n".join(groups))
    require(files, "ZIP vazio")
    return files


def packages(folder):
    pending = [folder]
    while pending:
        directory = local(pending.pop())
        with os.scandir(directory) as entries:
            for item in entries:
                if item.is_symlink() or item.is_junction():
                    continue
                if item.is_dir(follow_symlinks=False):
                    pending.append(Path(item.path))
                elif item.name.lower().endswith(".zip") and not item.name.lower().startswith("mod-butler-"):
                    yield Path(item.path)


def catalog(folder, game, report=print, rejected=None, progress=None):
    result = {}
    paths = sorted(packages(folder))
    for index, path in enumerate(paths):
        relative = path.relative_to(folder).as_posix()
        if progress:
            progress("zip", index, len(paths), path.name)
        try:
            local(path)
            fingerprint = file_hash(path)
            meta = local(path.with_suffix(".json"), missing=True)
            data = {}
            if meta.exists():
                require(meta.stat().st_size <= 65536, "Manifesto grande demais")
                data = json.loads(meta.read_text(encoding="utf-8-sig"))
                require(isinstance(data, dict) and data.get("sha256") == fingerprint,
                        "Manifesto não corresponde ao ZIP")
                require(set(data) <= {"sha256", "version", "requires", "optional"},
                        "Campo de manifesto desconhecido")
            version = data.get("version")
            deps = data.get("requires", {})
            require((version is None or type(version) is str and version.strip())
                    and isinstance(deps, dict)
                    and all(k.strip() and type(v) is str and v.strip() for k, v in deps.items()),
                    "Versão ou requisitos inválidos")
            files = inspect_zip(path, game)
            provides, _ = framework_info(files.keys())
            deps, evidence = requirements(files, deps)
            result[relative[:-4]] = dict(path=path, sha=fingerprint, version=version,
                                     provides=provides, evidence=evidence,
                                     deps=deps, known="requires" in data, files=files,
                                     installed=all(f[4] for f in files.values()))
        except (ValueError, OSError, BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
            if rejected is not None:
                rejected.append({"name": relative, "reason": str(exc)})
            else:
                report(f"Ignorado {path.name}: {exc}")
    if progress:
        progress("zip", len(paths), len(paths), "")
    return result


def file_conflicts(mods, selection):
    paths = {}
    for owner in selection:
        for key, entry in mods[owner]["files"].items():
            paths.setdefault(key, []).append((owner, entry))
    conflicts = {}
    def mark(owner, entry, other):
        conflicts.setdefault(owner, {}).setdefault(entry[0], set()).add(other)
    for key, items in paths.items():
        ancestors = key.split("/")
        for owner, entry in items:
            for other, previous in items:
                if entry[2:4] != previous[2:4]:
                    mark(owner, entry, other)
            for n in range(1, len(ancestors)):
                for other, previous in paths.get("/".join(ancestors[:n]), ()):
                    mark(owner, entry, other)
                    mark(other, previous, owner)
    return {owner: {path: sorted(names) for path, names in files.items()}
            for owner, files in conflicts.items()}


def plan(mods, selection, report=print, *, missing=None):
    for framework in FRAMEWORKS:
        providers = [k for k in candidates(mods, framework, "*") if k in selection]
        require(len(providers) <= 1, f"Selecione apenas um pacote de {framework}.")
    pending = [(name, "*", None) for name in selection]
    checked = set()
    while pending:
        name, version, parent = pending.pop()
        if parent is not None:
            options = list(candidates(mods, name, version))
            selected = [k for k in options if k in selection]
            available = selected or [k for k in options if mods[k]["installed"]]
            if not available and missing is not None:
                missing.append(dict(parent=parent, dependency=name, version=version, options=options))
                continue
            require(available, f"{parent} exige {name} ({version}). Selecione ou verifique o pacote compatível.")
            require(len(available) == 1, f"Escolha qual pacote fornece {name}.")
            name = available[0]
        mod = mods.get(name)
        require(mod and (name in selection or mod["installed"])
                and (version == "*" or version == mod["version"]),
                f"{parent} exige {name} ({version}). Selecione ou verifique o pacote compatível.")
        if name in checked:
            continue
        checked.add(name)
        if any(k.endswith((".dll", ".exe", ".asi")) for k in mod["files"]):
            report(f"{name}: contém um plugin nativo. Confira a origem antes da extração.")
        if not mod["known"]:
            report(f"{name}: sem declaração de dependências. Verificação incompleta.")
        pending.extend((dep, ver, name) for dep, ver in mod["deps"].items())

    entries = {}
    for owner in selection:
        for key, entry in mods[owner]["files"].items():
            require(entry[4] is not False or key in mods[owner].get("updates", {}),
                    f"Arquivo diferente no disco: {entry[0]}. Não foi possível confirmar a origem exclusiva. Confira o ZIP instalado e a página do Nexus.")
            if key in entries:
                previous, owners = entries[key]
                require(previous[2:4] == entry[2:4],
                        f"Conflito: {owners[0]} e {owner} usam o mesmo caminho com conteúdos diferentes: {entry[0]}. Selecione apenas um deles.")
                owners.append(owner)
            else:
                entries[key] = (entry, [owner])
    check_tree(entries)
    require(len(entries) <= MAX_FILES and sum(e[2] for e, _ in entries.values()) <= MAX_BYTES,
            "Seleção excede o limite do pacote")
    return entries


def generate(folder, game, selection, output, preview, enrich=None, *, confirmed=None):
    require(selection and re.fullmatch(r"mod-butler-[a-zA-Z0-9_-]+\.zip", output.name),
            "Selecione mods e use um nome como mod-butler-01.zip")
    parent = local(output.parent)
    independent(parent, game)
    require(not os.path.lexists(output), "Escolha um novo nome de saída")
    mods = catalog(folder, game)
    if enrich:
        mods = enrich(mods)
    missing = [] if confirmed else None
    entries = plan(mods, selection, missing=missing)
    if confirmed:
        require(missing == confirmed, "As dependências mudaram. Confira a seleção novamente.")
    require(mods == preview,
            "Catálogo alterado. Confira a seleção novamente.")
    with tempfile.NamedTemporaryFile(dir=parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with ZipFile(temp, "w", ZIP_STORED) as bundle:
            for owner in dict.fromkeys(selection):
                with ZipFile(mods[owner]["path"]) as source:
                    for entry, owners in entries.values():
                        if owners[0] == owner:
                            name, member, size, sha, _ = entry
                            with source.open(member) as src, bundle.open(name, "w") as dst:
                                require(digest(src, size, dst) == sha, f"Origem alterada: {name}")
        os.link(temp, output)  # Publicação exclusiva, sem substituir arquivo existente.
    finally:
        temp.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("jogo", type=Path)
    parser.add_argument("--mods", nargs="+", default=[])
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    try:
        folder, game = local(args.downloads), local(args.jogo)
        independent(folder, game)
        require(folder.is_dir() and local(game / "bin/x64/Cyberpunk2077.exe").is_file(),
                "Confira as pastas dos ZIPs e do jogo")
        mods = catalog(folder, game)
        if not mods:
            print("Nenhum ZIP compatível encontrado.")
        for name, mod in mods.items():
            status = "Instalado" if mod["installed"] else "Instalação não confirmada"
            print(name, status, mod["sha"], mod["deps"] if mod["known"] else "Requisitos desconhecidos")
        entries = plan(mods, args.mods)
        for entry, owners in entries.values():
            print(entry[0], ", ".join(owners))
        if args.saida:
            generate(folder, game, args.mods, local(args.saida, missing=True), mods)
            print("ZIP pronto. Confira o destino antes da extração manual. Pule arquivos existentes.")
    except (OSError, ValueError, BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
