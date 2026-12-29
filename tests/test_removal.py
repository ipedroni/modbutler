import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_butler
import gui
import removal
import butler as b


class RemovalTests(unittest.TestCase):
    setUp = test_butler.Packages.setUp
    add = test_butler.Packages.add

    def install(self, name, files, deps=None):
        archive = self.add(name, deps, files)
        with ZipFile(archive) as z:
            z.extractall(self.game)
        return archive

    def scan(self):
        self.session = gui.Session(self.root / "database.sqlite3")
        with patch.object(gui.nexus, "fetch", side_effect=OSError()):
            self.result = self.session.call("scan", dict(folder=str(self.folder), game=str(self.game)))
        return self.result

    def call(self, action, **kwargs):
        return self.session.call(action, dict(id=self.result["id"], **kwargs))

    def remove(self, preview):
        return self.call("remove", token=preview["token"], confirm=True)

    def test_nested_shared_restart(self):
        shared = b.PREFIX+"shared.archive"
        for name in ["A", "B"]:
            archive = self.install(name, {shared:"shared", b.PREFIX+name+".archive": name})
            dest = self.folder/name/"mods"/"same.zip"
            dest.parent.mkdir(parents=True)
            archive.rename(dest)
            archive.with_suffix(".json").rename(dest.with_suffix(".json"))
        self.scan()
        plan = self.call("preview", selection=["A/mods/same"])
        self.assertIn("B/mods/same", plan["preserve"][0]["reason"])
        with self.assertRaises(ValueError):
            self.call("remove", token=plan["token"])
        self.assertEqual(self.remove(plan), {"count":1})
        self.assertTrue((self.game/shared).exists())
        self.scan()
        self.assertEqual(self.remove(self.call("preview", selection=["B/mods/same"])), {"count":2})
        self.assertFalse((self.game/shared).exists())
        self.assertTrue((self.game/shared).parent.exists())
        for count in (2, 1):
            token = self.scan()["undo"]["id"]
            self.assertEqual(self.call("undo", token=token, confirm=True), {"count":count})
        self.assertEqual((self.game/shared).read_text(), "shared")

    def test_changed_and_unavailable(self):
        path = b.PREFIX+"common.archive"
        self.install("A", {path:"1", b.PREFIX+"A.archive":"a"})
        other = self.install("B", {path:"1"})
        self.scan()
        other.rename(self.root/"old.zip")
        self.scan()
        plan = self.call("preview",selection=["A"])
        self.assertEqual(plan["remove"], [b.PREFIX+"A.archive"])
        (self.game/b.PREFIX/"A.archive").write_text("b")
        self.assertIn("stopped", self.remove(plan))
        self.scan()
        self.assertFalse(self.call("preview",selection=["A"])["remove"])

    def test_dependency_and_backup_failure(self):
        self.install("A", {b.PREFIX+"A.archive":"a"}, {"B":"*"})
        self.install("B", {b.PREFIX+"B.archive":"b"})
        self.scan()
        self.assertTrue(self.call("preview", selection=["B"])["blockers"])
        plan = self.call("preview", selection=["A","B"])
        with patch.object(removal, "copy_verified", side_effect=OSError("disk full")):
            self.assertIn("stopped", self.remove(plan))
        self.assertTrue((self.game/b.PREFIX/"A.archive").exists())
        self.assertTrue((self.game/b.PREFIX/"B.archive").exists())

    def test_partial_and_no_overwrite(self):
        self.install("A", {b.PREFIX+"A.archive":"a", b.PREFIX+"B.archive":"b"})
        self.scan()
        plan = self.call("preview", selection=["A"])
        original = removal.retire
        def interrupt(path, item):
            if path.name == "B.archive":
                raise OSError("locked")
            original(path, item)
        with patch.object(removal, "retire", interrupt):
            self.assertIn("stopped", self.remove(plan))
        dest = self.game/b.PREFIX/"A.archive"
        self.assertFalse(dest.exists())
        dest.write_text("new")
        undo = self.scan()["undo"]
        self.assertTrue(undo["partial"])
        self.assertIn("stopped", self.call("undo", token=undo["id"], confirm=True))
        self.assertEqual(dest.read_text(), "new")

    def test_new_provider_during_removal(self):
        self.install("A", {b.PREFIX+"A.archive":"a", b.PREFIX+"B.archive":"b"})
        self.scan()
        plan = self.call("preview", selection=["A"])
        original = removal.retire
        def add_owner(path, item):
            original(path, item)
            self.add("B", files={b.PREFIX+"B.archive":"b"})
        with patch.object(removal, "retire", add_owner):
            self.assertIn("stopped", self.remove(plan))
        self.assertEqual((self.game/b.PREFIX/"B.archive").read_text(), "b")
        undo = self.scan()["undo"]
        self.assertEqual(self.call("undo", token=undo["id"], confirm=True), {"count":1})

    def test_deduplicate_and_preserve_unknown(self):
        common = b.PREFIX+"same.archive"
        self.install("A", {common:"same", "r6/config/redsUserHints/A.toml":"keep"})
        self.install("B", {common:"same"})
        generated = self.game/b.PREFIX/"other.archive"
        generated.write_text("unrelated")
        self.scan()
        plan = self.call("preview", selection=["A","B"])
        self.assertEqual(plan["remove"], [common])
        self.assertEqual(self.remove(plan), {"count":1})
        self.assertEqual(generated.read_text(), "unrelated")
        self.assertEqual((self.game/"r6/config/redsUserHints/A.toml").read_text(), "keep")

    def test_nested_manifest_and_stale_scan(self):
        self.install("A", {b.PREFIX+"A.archive":"a"}, {"B":"*"})
        archive = self.install("B", {b.PREFIX+"B.archive":"b"})
        dest = self.folder/"Libraries"/"B.zip"
        dest.parent.mkdir()
        archive.rename(dest)
        archive.with_suffix(".json").rename(dest.with_suffix(".json"))
        self.scan()
        self.assertTrue(self.call("preview", selection=["Libraries/B"])["blockers"])
        plan = self.call("preview", selection=["A"])
        self.scan()
        with self.assertRaises(ValueError):
            self.remove(plan)

    def test_conflicting_archive(self):
        key = b.PREFIX+"shared.archive"
        self.install("A", {key:"A"})
        self.add("B", files={key:"B"})
        self.scan()
        self.assertFalse(self.call("preview", selection=["A"])["remove"])
        self.assertFalse(self.call("preview", selection=["A","B"])["remove"])
        self.assertEqual((self.game/key).read_text(), "A")

    def test_linked_files_are_not_retired(self):
        key = b.PREFIX+"single.archive"
        self.install("A", {key:"A"})
        alias = self.root/"other.archive"
        alias.hardlink_to(self.game/key)
        self.scan()
        plan = self.call("preview", selection=["A"])
        self.assertEqual(plan["remove"], [])
        self.assertIn("vínculo", plan["preserve"][0]["reason"])
        self.assertEqual(alias.read_text(), "A")

    def test_corrupt_backup_and_other_installation(self):
        key = b.PREFIX+"single.archive"
        self.install("A", {key:"A"})
        self.scan()
        self.assertEqual(self.remove(self.call("preview", selection=["A"])), {"count":1})
        token = self.scan()["undo"]["id"]
        other = self.root/"other"
        exe = other/"bin/x64/Cyberpunk2077.exe"
        exe.parent.mkdir(parents=True)
        exe.touch()
        self.assertIsNone(self.session.call("scan", dict(folder=str(self.folder), game=str(other)))["undo"])
        self.scan()
        (self.root/"backups"/token/"0").write_bytes(b"changed")
        self.assertIn("stopped", self.call("undo", token=token, confirm=True))
        self.assertFalse((self.game/key).exists())
