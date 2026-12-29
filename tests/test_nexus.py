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
        with self.assertRaisesRegex(ValueError, "Nexus #56"):
            session.call("plan", dict(id=scan["id"], selection=["Demo"]))
        output = session.call("generate", dict(id=scan["id"], selection=["Demo","Library"]))
        with ZipFile(output["output"]) as archive:
            self.assertEqual(len(archive.namelist()), 2)


if __name__ == "__main__":
    unittest.main()
