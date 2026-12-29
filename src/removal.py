"""Retirada reversível de arquivos verificados em pastas exclusivas de mods."""
import json
import os
import secrets
import stat
from contextlib import closing, contextmanager

import butler as b


SCOPES = (b.PREFIX, "r6/scripts/", "r6/tweaks/", "r6/input/", b.CET_MODS, "red4ext/plugins/")


def library_state(folder):
    # Detecta novos provedores e mudanças de manifesto entre retiradas.
    state = {}
    for archive in b.packages(folder):
        for path in (archive, archive.with_suffix(".json")):
            try:
                info = b.local(path).stat()
            except FileNotFoundError:
                continue
            state[path] = (info.st_ino, info.st_size, info.st_mtime_ns)
    return state


def target(root, name):
    parts = name.split("/")
    b.require(name.casefold().startswith(SCOPES) and all(
        part and part[-1] not in " ." and not os.path.isreserved(part)
        and "\\" not in part and ":" not in part for part in parts), "Destino protegido.")
    return b.local(root.joinpath(*parts), missing=True)


def regular(path):
    info = b.local(path).lstat()
    b.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Arquivo não exclusivo: {path}")
    return info


def copy_verified(source, dest, item):
    regular(source)
    b.local(dest, missing=True)
    with source.open("rb") as src, dest.open("xb") as dst:
        b.require(b.digest(src, item["size"], dst) == item["sha"], "O arquivo mudou durante a cópia.")
        dst.flush()
        os.fsync(dst.fileno())
    regular(dest)
    b.require(b.file_hash(dest) == item["sha"], "A cópia não pôde ser verificada.")


def retire(path, item):
    # O handle exclusivo vincula a última leitura e a retirada ao mesmo arquivo no Windows.
    import ctypes
    import msvcrt
    from ctypes import wintypes as w
    regular(path)
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    create = api.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    handle = create(str(path), 0x80000000 | 0x10000, 0, None, 3, 0x00200000, None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except Exception:
        api.CloseHandle(w.HANDLE(handle))
        raise
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        b.require(info.st_nlink == 1 and stat.S_ISREG(info.st_mode)
                  and (info.st_dev, info.st_ino) == tuple(item["identity"])
                  and b.digest(stream, item["size"]) == item["sha"],
                  f"Arquivo alterado: {path}")
        delete = w.BOOL(True)
        if not api.SetFileInformationByHandle(w.HANDLE(handle), 4, ctypes.byref(delete), ctypes.sizeof(delete)):
            raise ctypes.WinError(ctypes.get_last_error())


class Removal:
    def __init__(self, store, game, folder):
        self.completed = 0
        self.store, self.game, self.folder = store, game, folder
        self.root = os.path.normcase(str(game.resolve()))
        self.backups = store.path.parent / "backups"
        self.validate()
        self.identity = self.game.stat().st_ino
        with self.db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS removals(
                id TEXT PRIMARY KEY, root TEXT, device TEXT, state TEXT, plan TEXT, progress INTEGER)""")
            db.execute("""CREATE TABLE IF NOT EXISTS inventory(
                root TEXT, archive TEXT, name TEXT, deps TEXT, active INTEGER, PRIMARY KEY(root,archive))""")

    def validate(self):
        b.local(self.store.path, missing=True)
        b.local(self.backups, missing=True)
        b.independent(self.backups, self.game)
        b.independent(self.backups, self.folder)
        b.independent(self.folder, self.backups)
        b.independent(self.game, self.backups)
        b.independent(self.folder, self.game)
        b.require(b.local(self.game / "bin/x64/Cyberpunk2077.exe").is_file(), "Jogo não encontrado.")

    @contextmanager
    def db(self):
        with closing(self.store.connect()) as db, db:
            yield db

    def record(self, mods):
        with self.db() as db:
            for name, mod in mods.items():
                if mod["installed"]:
                    db.execute("INSERT OR REPLACE INTO inventory VALUES(?,?,?,?,1)",
                               (self.root, mod["sha"], name, json.dumps(mod["deps"])))
            return {row[0] for row in db.execute(
                "SELECT archive FROM inventory WHERE root=? AND active=0", (self.root,))}

    def latest(self):
        with self.db() as db:
            row = db.execute("""SELECT id,state,plan,progress FROM removals
                WHERE root=? AND device=? AND progress>0 AND state!='restored'
                ORDER BY rowid DESC LIMIT 1""", (self.root, str(self.identity))).fetchone()
        if row:
            return dict(id=row[0], partial=row[1] != "done", names=json.loads(row[2])["names"])

    def plan(self, mods, selection):
        self.validate()
        b.require(self.game.stat().st_ino == self.identity, "A pasta do jogo mudou.")
        chosen = set(selection)
        b.require(chosen and chosen <= mods.keys(), "Selecione mods verificados.")
        with self.db() as db:
            inventory = {sha: (name, json.loads(deps), active) for sha, name, deps, active in
                         db.execute("SELECT archive,name,deps,active FROM inventory WHERE root=?", (self.root,))}
            history = list(db.execute("SELECT archive,path FROM verified_files WHERE root=?", (self.root,)))
        inactive = {sha for sha, (_, _, active) in inventory.items() if not active}
        archives = {mods[name]["sha"] for name in chosen}
        b.require(not archives & inactive, "Esse mod já foi retirado. Verifique as pastas.")
        owners, entries, blockers = {}, {}, []
        kept = {}
        known = {mod["sha"] for mod in mods.values()}
        for sha, key in history:
            if sha not in known and sha not in inactive:
                owners.setdefault(key, set()).add(inventory.get(sha, ("outro pacote verificado",))[0])
        remaining = []
        for name, mod in mods.items():
            if mod["sha"] in inactive:
                continue
            if name not in chosen:
                if any(f[4] is True for f in mod["files"].values()):
                    remaining.append((name, mod["deps"]))
                for key in mod["files"]:
                    owners.setdefault(key, set()).add(name)
                continue
            for key, entry in mod["files"].items():
                if entry[4] is None:
                    continue
                if entry[4] is False:
                    kept[key] = "Arquivo alterado ou versão diferente"
                entries.setdefault(key, entry)
        for sha, (name, deps, active) in inventory.items():
            if active and sha not in known:
                remaining.append((name, deps))
        for name, deps in remaining:
            for dep, version in deps.items():
                providers = set(b.candidates(mods, dep, version))
                if providers & chosen and not any(mods[p]["installed"] for p in providers - chosen):
                    blockers.append(f"{name} precisa de {', '.join(sorted(providers & chosen))}.")
        remove, preserve = [], []
        for key, (path, _, size, sha, _) in sorted(entries.items()):
            reason = kept.get(key)
            if key in owners:
                reason = "Também pertence a " + ", ".join(sorted(owners[key]))
            elif not key.startswith(SCOPES):
                reason = "Área protegida do jogo"
            if not reason:
                dest = target(self.game, path)
                info = dest.lstat()
                if info.st_nlink != 1 or not stat.S_ISREG(info.st_mode):
                    reason = "Arquivo com vínculo ou origem incerta"
            if reason:
                preserve.append(dict(path=path, reason=reason))
            else:
                remove.append(dict(path=path, size=size, sha=sha, identity=[info.st_dev, info.st_ino]))
        return dict(names=sorted(chosen), archives=sorted(archives), remove=remove,
                    preserve=preserve, blockers=sorted(set(blockers)))

    def execute(self, plan, recheck):
        b.require(plan["remove"] and not plan["blockers"], "Não há retirada autorizada.")
        b.require(recheck() == plan, "A prévia mudou. Verifique novamente.")
        operation = secrets.token_hex(16)
        directory = self.backups / operation
        with self.db() as db:
            db.execute("INSERT INTO removals VALUES(?,?,?,?,?,0)",
                       (operation, self.root, str(self.identity), "copying", json.dumps(plan)))
        directory.mkdir(parents=True)
        for index, item in enumerate(plan["remove"]):
            copy_verified(target(self.game, item["path"]), directory / str(index), item)
        with self.db() as db:
            generation = db.execute("PRAGMA data_version").fetchone()
            library = library_state(self.folder)
            b.require(recheck() == plan, "A prévia mudou. Nenhum arquivo foi retirado.")
            for index, item in enumerate(plan["remove"]):
                self.validate()
                backup = directory / str(index)
                regular(backup)
                b.require(b.file_hash(backup) == item["sha"], "Cópia de recuperação alterada.")
                b.require(library_state(self.folder) == library and self.game.stat().st_ino == self.identity,
                          "A biblioteca ou a pasta do jogo mudou.")
                db.execute("UPDATE removals SET state='removing',progress=? WHERE id=?", (index+1, operation))
                db.commit()
                db.execute("BEGIN IMMEDIATE")
                b.require(db.execute("PRAGMA data_version").fetchone() == generation,
                          "O histórico de instalações mudou.")
                retire(target(self.game, item["path"]), item)
                self.completed += 1
                db.commit()
            db.execute("UPDATE removals SET state='done' WHERE id=?", (operation,))
            db.executemany("UPDATE inventory SET active=0 WHERE root=? AND archive=?",
                           [(self.root, sha) for sha in plan["archives"]])
        return len(plan["remove"])

    def undo(self, operation):
        self.validate()
        latest = self.latest()
        b.require(self.game.stat().st_ino == self.identity and latest and latest["id"] == operation
                  and len(operation)==32 and all(c in "0123456789abcdef" for c in operation),
                  "Recuperação inválida para esta instalação.")
        with self.db() as db:
            raw, count = db.execute("SELECT plan,progress FROM removals WHERE id=?", (operation,)).fetchone()
            db.execute("UPDATE removals SET state='restoring' WHERE id=?", (operation,))
        plan = json.loads(raw)
        restored = 0
        for index, item in enumerate(plan["remove"][:count]):
            dest = target(self.game, item["path"])
            if dest.exists():
                regular(dest)
                b.require(b.file_hash(dest) == item["sha"], f"Arquivo diferente preservado: {dest}")
                continue
            backup = self.backups / operation / str(index)
            regular(backup)
            b.require(b.file_hash(backup) == item["sha"], "Cópia de recuperação alterada.")
            temp = dest.with_name(".modbutler-" + secrets.token_hex(16))
            copy_verified(backup, temp, item)
            # No Windows, rename falha se outro arquivo apareceu no destino.
            temp.rename(target(self.game, item["path"]))
            restored += 1
            self.completed += 1
        with self.db() as db:
            db.execute("UPDATE removals SET state='restored' WHERE id=?", (operation,))
            db.executemany("UPDATE inventory SET active=1 WHERE root=? AND archive=?",
                           [(self.root, sha) for sha in plan["archives"]])
        return restored
