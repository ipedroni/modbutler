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


def digest(stream, size, target=None):
    sha = hashlib.sha256()
    while chunk := stream.read(1024 * 512):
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


FORMATS = (
    r"r6/config/redsuserhints/[^/]+\.toml",
    r"bin/x64/plugins/cyber_engine_tweaks/mods/appearancechangeunlocker/character-presets/(?:[^/]+/)*[^/]+\.acu\.preset",
    r"red4ext/plugins/(?P<plugin>archivexl|codeware|tweakxl|cyberwareex|inputloader)/(?P=plugin)\.dll",
    r"red4ext/plugins/(?:archivexl|codeware|tweakxl|cyberwareex|inputloader)/(?:license(?:\.txt|\.md)?|readme\.md|[^/]+\.(?:toml|yaml|yml|json|reds|pdb))",
    r"archive/pc/mod/[^/]+\.(?:archive|xl)",
    r"r6/scripts/(?:[^/]+/)*[^/]+\.reds",
    r"r6/tweaks/(?:[^/]+/)*[^/]+\.(?:yaml|yml|tweak)",
    r"r6/input/[^/]+\.xml",
    r"bin/x64/plugins/cyber_engine_tweaks/mods/[^/]+/(?:[^/]+/)*[^/]+\.(?:lua|json)",
)


def layout(items):
    paths = []
    for item in items:
        name = item.orig_filename.replace("\\", "/")
        parts = name.removesuffix("/").split("/")
        require(all(p and p[-1] not in ". " and not os.path.isreserved(p)
                    and not re.search(r'[<>:"|?*\x00-\x1f]', p) for p in parts),
                f"Caminho inválido: {name}")
        if not name.endswith("/"):
            paths.append(parts)
    roots = {p[0] for p in paths}
    wrap = len(roots) == 1 and next(iter(roots)).lower() not in {"archive", "r6", "bin", "red4ext", "engine", "mods", "plugins"}
    if wrap:
        require(next(iter(roots)).lower() not in {"optional", "options", "variants", "extras"},
                "Variante opcional. Revise o pacote.")
    return wrap



def inspect_zip(path, game):
    files = {}
    total = 0
    expansion_excess = 0
    with ZipFile(path) as archive:
        require(len(archive.filelist) <= MAX_FILES, "Entradas demais")
        wrap = layout(archive.filelist)
        for item in archive.infolist():
            name = item.orig_filename.replace("\\", "/")
            mode = stat.S_IFMT(item.external_attr >> 16)
            require(not item.flag_bits & 1 and not item.external_attr & 0x400
                    and mode in (0, stat.S_IFREG, stat.S_IFDIR)
                    and item.compress_type in (ZIP_DEFLATED, ZIP_STORED),
                    f"Entrada sem suporte: {name}")
            if name.endswith("/") and not item.file_size:
                continue
            if wrap:
                name = name.partition("/")[2]
            key = name.casefold()
            require(any(re.fullmatch(pattern, key) for pattern in FORMATS)
                    and mode != stat.S_IFDIR, f"Caminho sem suporte para o ZIP consolidado: {name}")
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
            require(item.file_size or key.endswith(".xl"), f"Arquivo vazio: {name}")
            with archive.open(item) as source:
                sha = digest(source, item.file_size)
            dest = local(game / name, missing=True) if game else None
            same = None
            if dest and dest.exists():
                same = (dest.is_file() and dest.stat().st_size == item.file_size
                        and file_hash(dest) == sha)
            files[key] = (name, item.filename, item.file_size, sha, same)
    require(files, "ZIP vazio")
    return files


def catalog(folder, game, report=print, rejected=None):
    result = {}
    for path in sorted(folder.glob("*.zip")):
        if path.name.lower().startswith("mod-butler-"):
            continue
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
            result[path.stem] = dict(path=path, sha=fingerprint, version=version,
                                     deps=deps, known="requires" in data, files=files,
                                     installed=all(f[4] for f in files.values()))
        except (ValueError, OSError, BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
            if rejected is not None:
                rejected.append({"name": path.name, "reason": str(exc)})
            else:
                report(f"Ignorado {path.name}: {exc}")
    return result


def plan(mods, selection, report=print):
    pending = [(name, "*", "seleção") for name in selection]
    checked = set()
    while pending:
        name, version, parent = pending.pop()
        mod = mods.get(name)
        require(mod and (name in selection or mod["installed"])
                and (version == "*" or version == mod["version"]),
                f"{parent} exige {name} ({version}). Selecione ou verifique o pacote compatível.")
        if name in checked:
            continue
        checked.add(name)
        if any(k.endswith(".dll") for k in mod["files"]):
            report(f"{name}: contém um plugin nativo. Confira a origem antes da extração.")
        if not mod["known"]:
            report(f"{name}: sem declaração de dependências. Verificação incompleta.")
        pending.extend((dep, ver, name) for dep, ver in mod["deps"].items())

    entries = {}
    for owner in selection:
        for key, entry in mods[owner]["files"].items():
            require(entry[4] is not False, f"Arquivo diferente no disco: {entry[0]}")
            if key in entries:
                previous, owners = entries[key]
                require(previous[2:4] == entry[2:4],
                        f"Conflito entre {owners[0]} e {owner}: {entry[0]}")
                owners.append(owner)
            else:
                entries[key] = (entry, [owner])
    require(len(entries) <= MAX_FILES and sum(e[2] for e, _ in entries.values()) <= MAX_BYTES,
            "Seleção excede o limite do pacote")
    return entries


def generate(folder, game, selection, output, preview):
    require(selection and re.fullmatch(r"mod-butler-[a-zA-Z0-9_-]+\.zip", output.name),
            "Selecione mods e use um nome como mod-butler-01.zip")
    parent = local(output.parent)
    independent(parent, game)
    require(not os.path.lexists(output), "Escolha um novo nome de saída")
    mods = catalog(folder, game)
    entries = plan(mods, selection)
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
