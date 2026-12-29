"""Monta a distribuição do Windows a partir de arquivos aprovados no projeto."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / "src/frontend"
DIST = FRONT / "dist"
PY = Path(sys.executable).parent
FLAGS = dict(compression=ZIP_DEFLATED, compresslevel=6)


def runtime(archive, tmp):
    if sys.version_info[:2] != (3, 13) or sys.maxsize < 2**32 or os.name != "nt":
        raise RuntimeError("Use o Python 3.13 x64 do Windows.")
    base = "app/runtime/"
    for name in ("python.exe", "pythonw.exe", "python313.dll", "python3.dll",
                 "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        archive.write(PY / name, base + name)
    for name in ("_asyncio _bz2 _ctypes _decimal _elementtree _hashlib _lzma _multiprocessing "
                 "_overlapped _queue _socket _sqlite3 _ssl _tkinter _uuid _wmi _zoneinfo "
                 "pyexpat select unicodedata winsound").split():
        archive.write(PY / "DLLs" / (name+".pyd"), base + name+".pyd")
    for name in "libcrypto-3 libffi-8 libssl-3 sqlite3 tcl86t tk86t zlib1".split():
        archive.write(PY / "DLLs" / (name+".dll"), base + name+".dll")
    archive.writestr(base+"python313._pth", "python313.zip\n.\n")
    library = tmp / "python313.zip"
    with ZipFile(library, "w", **FLAGS) as std:
        for name in sorted(sys.stdlib_module_names - {"idlelib","ensurepip","venv","turtledemo"}):
            path = PY / "Lib" / name
            sources = path.rglob("*.py") if path.is_dir() else [path.with_suffix(".py")]
            for source in sources:
                if source.is_file() and not source.is_symlink():
                    std.write(source, source.relative_to(PY / "Lib"))
    archive.write(library, base+library.name)
    for name in ("tcl8", "tcl8.6", "tk8.6"):
        for file in (PY / "tcl" / name).rglob("*"):
            if file.is_file() and "demos" not in file.parts and not file.is_symlink():
                archive.write(file, base+file.relative_to(PY).as_posix())


def build():
    version = re.search(r"^## (v\d{3}) ", (ROOT/"CHANGELOG.md").read_text("utf-8"), re.M)[1]
    html = (DIST / "index.html").read_text("utf-8")
    if f"Mod Butler {version} " not in html:
        raise RuntimeError("Execute o build da versão atual antes de empacotar.")
    out = ROOT / "tests/results" / f"mod-butler-{version}-windows-x64.zip"
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        exe = tmp / "Mod Butler.exe"
        compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        subprocess.run([compiler, "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                        "/codepage:65001", "/reference:System.Windows.Forms.dll", "/out:"+str(exe),
                        "/win32icon:"+str(DIST/"modbutler.ico"), ROOT/"harness/launcher.cs"], check=True)
        with ZipFile(out, "w", **FLAGS) as archive:
            archive.write(exe, exe.name)
            archive.writestr("LEIA-ME.txt", (
                f"Mod Butler {version} | Windows x64\r\n\r\n"
                "Extraia tudo e abra Mod Butler.exe. Mantenha a pasta app ao lado dele.\r\n"
                "A interface abre no navegador. Use Encerrar para parar o servidor local.\r\n"
                "Teste em uma cópia do jogo. A desinstalação ainda é experimental.\r\n"
                "Preferências, histórico e cópias ficam em %LOCALAPPDATA%\\Mod Butler.\r\n"
                "A consulta de dependências usa IDs públicos do Nexus Mods.\r\n"
                "https://github.com/ipedroni/modbutler\r\n").encode("utf-8-sig"))
            for name in ("butler.py","gui.py","nexus.py","removal.py"):
                archive.write(ROOT/"src"/name, "app/src/"+name)
            for name in ["index.html","modbutler.ico",*re.findall(r'"/(assets/[\w.-]+\.(?:js|css))"',html)]:
                archive.write(DIST/name, "app/src/frontend/dist/"+name)
            archive.write(FRONT/"vendor/LICENSE", "app/licenses/coss-ui.txt")
            for package, meta in json.loads((FRONT/"package-lock.json").read_text("utf-8"))["packages"].items():
                if package and not meta.get("dev"):
                    for file in (FRONT/package).glob("LICENSE*"):
                        if file.is_file():
                            archive.write(file,"app/licenses/"+package.removeprefix("node_modules/")+"/"+file.name)
            runtime(archive, tmp)
    with ZipFile(out) as archive:
        if archive.testzip():
            raise RuntimeError("Falha na verificação do ZIP.")
    print(out)


if __name__ == "__main__":
    build()
