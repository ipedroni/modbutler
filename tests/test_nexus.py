import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_butler
import gui
import nexus


class Nexus(unittest.TestCase):
    setUp = test_butler.Packages.setUp
    add = test_butler.Packages.add

    def test_url(self):
        url = nexus.BASE + "6945"
        self.assertEqual(nexus.suggestion("Equipment-EX 6945 1.3.3 2026-12-15", []), url)
        self.assertEqual(nexus.mod_id(url + "?tab=files"), "6945")
        with patch.object(nexus, "fetch", return_value={"data": {"mod": None}}) as fetch:
            for bad in ("", "https://example.com/", url.replace("2077", "2078")):
                with self.assertRaisesRegex(ValueError, "URL"):
                    nexus.lookup(bad)
            fetch.assert_not_called()
            with self.assertRaisesRegex(ValueError, "URL correta"):
                nexus.lookup(url)

    def test_automatic_and_offline(self):
        name = "Equipment-EX 6945 1.3.3 2026-12-15"
        path = self.add(name)
        paths = dict(folder=self.folder, game=self.game)
        db = self.root / "associations.sqlite3"
        response = {"data": {"mod": dict(modId=6945, name="Equipment-EX",
                    legacyModRequirementsEnabled=True, modRequirements=dict(
                        nexusRequirements=dict(nodes=[], totalCount=0), dlcRequirements=[]))}}
        with patch.object(nexus, "fetch", return_value=response) as fetch:
            scan = gui.Session(db).call("scan", paths)
            self.assertEqual(scan["mods"][0]["nexus"]["id"], "6945")
            fetch.assert_called_once_with("6945")
            path.rename(self.folder / "Renomeado.zip")
            scan = gui.Session(db).call("scan", paths)
            self.assertEqual(scan["mods"][0]["nexus"]["id"], "6945")
            fetch.assert_called_once()
        with patch.object(nexus, "TTL", 0), patch.object(nexus, "fetch", side_effect=OSError()):
            card = gui.Session(db).call("scan", paths)["mods"][0]
            self.assertEqual(card["notice"], "offline")
            self.assertEqual(card["nexus"]["id"], "6945")
        self.add("Renomeado", files={"archive/pc/mod/new.archive": "new content"})
        card = gui.Session(db).call("scan", paths)["mods"][0]
        self.assertIsNone(card["nexus"])
        self.assertEqual(card["notice"], "missing")

    def test_missing_vs_network(self):
        self.add("Example-1234-1-2-3-1234567890")
        db = self.root / "associations.sqlite3"
        paths = dict(folder=self.folder, game=self.game)
        with patch.object(nexus, "fetch", side_effect=OSError()):
            card = gui.Session(db).call("scan", paths)["mods"][0]
            self.assertEqual(card["notice"], "offline")
        with patch.object(nexus, "fetch", return_value={"data": {"mod": None}}):
            card = gui.Session(db).call("scan", paths)["mods"][0]
            self.assertEqual(card["notice"], "missing")
        with patch.object(nexus, "lookup", return_value=dict(name="Another mod", id="1234", url=nexus.BASE+"1234")):
            card = gui.Session(db).call("scan", paths)["mods"][0]
            self.assertEqual(card["notice"], "missing")

    def test_restore_folders(self):
        db = self.root / "Dados locais com espaços" / "nexus.sqlite3"
        session = gui.Session(db)
        self.assertIsNone(session.call("folders", {})["paths"])
        self.assertFalse(db.exists())
        self.add("Demo")
        paths = dict(folder=str(self.folder), game=str(self.game))
        session.call("scan", paths)
        reopened = gui.Session(db)
        saved = reopened.call("folders", {})["paths"]
        self.assertEqual(saved, paths)
        self.add("New")
        restored = reopened.call("scan", saved)
        self.assertTrue(restored["gameReady"])
        self.assertEqual(len(restored["mods"]), 2)
        moved = self.root / "Game offline"
        self.game.rename(moved)
        partial = reopened.call("scan", saved)
        self.assertTrue(partial["warning"])
        self.assertFalse(partial["gameReady"])
        self.assertEqual(len(partial["mods"]), 2)
        with self.assertRaises(ValueError):
            reopened.call("generate", dict(id=partial["id"], selection=["Demo"]))
        self.assertEqual(gui.Session(db).call("folders", {})["paths"], paths)
        moved.rename(self.game)
        self.assertTrue(reopened.call("scan", saved)["gameReady"])
        self.folder.rename(self.root / "Mods offline")
        with self.assertRaisesRegex(ValueError, "pasta dos ZIPs"):
            reopened.call("scan", saved)
        self.assertEqual(gui.Session(db).call("folders", {})["paths"], paths)
        reopened.call("forget", {})
        self.assertIsNone(gui.Session(db).call("folders", {})["paths"])

    def test_existing_cache_and_zip_only(self):
        db = self.root / "nexus.sqlite3"
        session = gui.Session(db)
        session.store.save("fixture", {"name": "cached"})
        self.assertIsNone(session.call("folders", {})["paths"])
        paths = dict(folder=str(self.folder), game="")
        session.call("scan", paths)
        self.assertEqual(gui.Session(db).call("folders", {})["paths"], paths)
        session.call("forget", {})
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(db)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM associations").fetchone()[0], 1)

    def test_verified_update(self):
        db = self.root / "history.sqlite3"
        dest = self.game / "archive/pc/mod/demo.archive"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"old")
        paths = dict(folder=self.folder, game=self.game)

        def add_version(label, content, number):
            path = self.add(label, files={"archive/pc/mod/demo.archive": content})
            nexus.Associations(db).save(gui.b.file_hash(path), dict(id=number, name="Demo",
                url=nexus.BASE + number, rows=[], partial=False))
            return path

        old = add_version("Old", b"old", "444")
        add_version("New", b"new", "444")
        session = gui.Session(db)
        scan = session.call("scan", paths)
        plan = session.call("plan", dict(id=scan["id"], selection=["New"]))
        self.assertEqual(plan["changes"], [dict(path="archive/pc/mod/demo.archive", mod="New")])
        old.unlink()
        session = gui.Session(db)
        scan = session.call("scan", paths)
        data = dict(id=scan["id"], selection=["New"])
        output = session.call("generate", data)
        with ZipFile(output["output"]) as bundle:
            self.assertEqual(bundle.read("archive/pc/mod/demo.archive"), b"new")
        self.assertEqual(dest.read_bytes(), b"old")
        dest.write_bytes(b"mod")
        with self.assertRaises(ValueError):
            session.call("generate", data)
        dest.write_bytes(b"old")
        add_version("Other", b"old", "555")
        scan = session.call("scan", paths)
        with self.assertRaises(ValueError):
            session.call("plan", dict(id=scan["id"], selection=["New"]))

    def test_session(self):
        self.add("Demo")
        self.add("Library")
        session = gui.Session(self.root / "cache.sqlite3")
        paths = dict(folder=str(self.folder), game=str(self.game))
        scan = session.call("scan", paths)

        def attach(name, number, nodes):
            nonlocal scan
            mod = dict(modId=number, name=name, legacyModRequirementsEnabled=True,
                       modRequirements=dict(dlcRequirements=[],
                       nexusRequirements=dict(nodes=nodes, totalCount=len(nodes))))
            data = dict(id=scan["id"], name=name, number=number, url=nexus.BASE+number)
            with patch.object(nexus, "fetch", return_value={"data": {"mod": mod}}):
                scan = session.call("associate", data)

        attach("Demo", "55", [dict(modId="56", gameId="3333", externalRequirement=False,
                                    notes="", modName="Library"),
                              dict(modId="57", gameId="3333", externalRequirement=False,
                                    notes="Optional", modName="Extra")])
        with self.assertRaisesRegex(ValueError, "Nexus #56"):
            session.call("generate", dict(id=scan["id"], selection=["Demo"]))
        attach("Library", "56", [])
        session = gui.Session(self.root / "cache.sqlite3")
        with patch.object(nexus, "fetch", side_effect=AssertionError("Consulta repetida")):
            scan = session.call("scan", paths)
        pending = session.call("plan", dict(id=scan["id"], selection=["Demo"]))["missing"]
        self.assertEqual(pending, [dict(parent="Demo", dependency="Nexus #56", version="*", options=["Library"])])
        output = session.call("generate", dict(id=scan["id"], selection=["Demo","Library"]))
        with ZipFile(output["output"]) as archive:
            self.assertEqual(len(archive.namelist()), 2)


if __name__ == "__main__":
    unittest.main()
