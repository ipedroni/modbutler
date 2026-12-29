import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import butler as b


class Packages(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.game = self.root / "Jogo"
        exe = self.game / "bin/x64/Cyberpunk2077.exe"
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"fake")
        self.folder = self.root / "Zips"
        self.folder.mkdir()
        self.out = self.root / "mod-butler-1.zip"

    def add(self, name, deps=None, files=None):
        path = self.folder / (name + ".zip")
        with ZipFile(path, "w") as z:
            for item, data in (files or {b.PREFIX + name + ".archive": name}).items():
                z.writestr(item, data)
        path.with_suffix(".json").write_text(json.dumps(dict(
            version="1", sha256=b.file_hash(path), requires=deps or {})))
        return path

    def scan(self):
        return b.catalog(self.folder, self.game)

    def framework(self, name, label=None):
        paths, _ = b.FRAMEWORKS[name]
        return self.add(label or name, files={p: "fixture" for p in paths})

    def test_tools_by_content(self):
        fixtures = {
            "CET 107 download": ["bin/x64/global.ini", "bin/x64/version.dll",
                "bin/x64/plugins/cyber_engine_tweaks.asi", "bin/x64/LICENSE-MIT",
                "bin/x64/plugins/cyber_engine_tweaks/tweakdb/usedhashes.kark",
                "bin/x64/plugins/cyber_engine_tweaks/scripts/startup.lua",
                "bin/x64/plugins/cyber_engine_tweaks/fonts/font.ttf"],
            "Wrapper 2380": ["bin/x64/winmm.dll", "red4ext/RED4ext.dll",
                "red4ext/THIRD_PARTY_LICENSES.txt", "red4ext/LICENSE.txt"],
            "Compiler 1511": ["engine/tools/scc.exe", "engine/config/base/scripts.ini"]
        }
        for name, paths in fixtures.items():
            self.add(name, files={"Game/" + path: "fixture" for path in paths})
        self.add("Mix", {"Cyber Engine Tweaks": "1"}, {
            "bin/x64/plugins/cyber_engine_tweaks/mods/Demo/init.lua": "fixture",
            "red4ext/plugins/Codeware/Codeware.dll": "fixture",
            "r6/scripts/demo.reds": "fixture"})
        mods = self.scan()
        self.assertEqual(mods["Mix"]["deps"], {"CET": "1", "RED4ext": "*", "redscript": "*"})
        for missing in fixtures:
            with self.assertRaisesRegex(ValueError, "exige"):
                b.plan(mods, ["Mix"] + [key for key in fixtures if key != missing])
        b.generate(self.folder, self.game, ["Mix", *fixtures], self.out, mods)
        with ZipFile(self.out) as z:
            self.assertEqual(len(z.namelist()), 3 + sum(map(len, fixtures.values())))
        for paths in fixtures.values():
            for path in paths:
                dest = self.game / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text("fixture")
        self.assertEqual(len(b.plan(self.scan(), ["Mix"])), 3)
        (self.game / "engine/tools/scc.exe").write_text("changed")
        with self.assertRaisesRegex(ValueError, "exige redscript"):
            b.plan(self.scan(), ["Mix"])

    def test_input_loader_bundle(self):
        files = {"r6/cache/inputContexts.xml":"<contexts/>",
                 "r6/cache/inputUserMappings.xml":"<mappings/>",
                 "engine/config/platform/pc/input_loader.ini":"[Input]"}
        self.add("Alone", files=files)
        files["red4ext/plugins/input_loader/input_loader.dll"] = "fixture"
        self.add("Input Loader", files=files)
        self.add("Unrelated", files={**files, "r6/cache/other.xml":"test"})
        self.add("Bad", files={**files, "r6/cache/inputContexts.xml":"MZfake"})
        self.framework("RED4ext")
        mods = self.scan()
        self.assertEqual(set(mods), {"Input Loader","RED4ext"})
        self.assertIn("RED4ext",mods["Input Loader"]["deps"])
        self.assertEqual(len(b.plan(mods, ["Input Loader","RED4ext"])), 6)

    def test_framework_identity(self):
        self.add("CET")
        self.add("Client", {"CET": "1"})
        with self.assertRaisesRegex(ValueError, "exige CET"):
            b.plan(self.scan(), ["Client", "CET"])
        self.framework("CET", "CET A")
        self.framework("CET", "CET B")
        with self.assertRaisesRegex(ValueError, "apenas um"):
            b.plan(self.scan(), ["Client", "CET A", "CET B"])
        self.add("Client", {"CET": "2"})
        with self.assertRaisesRegex(ValueError, "exige CET"):
            b.plan(self.scan(), ["Client", "CET A"])

    def test_reported_zip_layouts(self):
        cases = {
            "ACU": ["red4ext/plugins/ACU/acu_rs.dll"],
            "ArchiveXL": ["red4ext/plugins/ArchiveXL/ArchiveXL.dll",
                          "r6/config/redsUserHints/ArchiveXL.toml"],
            "CET": ["bin/x64/plugins/cyber_engine_tweaks/scripts/json/LICENSE",
                    "bin/x64/global.ini", "bin/x64/version.dll", "bin/x64/plugins/cyber_engine_tweaks.asi"],
            "Codeware": ["red4ext/plugins/Codeware/THIRD_PARTY_LICENSES",
                         "red4ext/plugins/Codeware/Codeware.dll"],
            "Cyberware-EX": ["r6/scripts/CyberwareEx/LICENSE", "r6/scripts/CyberwareEx/mod.reds"],
            "Equipment-EX": ["r6/scripts/EquipmentEx/LICENSE", "r6/scripts/EquipmentEx/mod.reds"],
            "redscript": ["engine/tools/scc_lib.dll", "engine/tools/scc.exe", "engine/config/base/scripts.ini"],
            "TweakXL": ["red4ext/plugins/TweakXL/THIRD_PARTY_LICENSES", "red4ext/plugins/TweakXL/TweakXL.dll"],
            "RED4ext": ["bin/x64/winmm.dll", "red4ext/RED4ext.dll"],
        }
        expected = {}
        for name, paths in cases.items():
            entries = {p: b"" if p.endswith(".toml") else b"fixture" for p in paths}
            expected.update(entries)
            self.add(name, files=entries)
        mods = self.scan()
        self.assertCountEqual(mods, cases)
        self.assertIn("RED4ext", mods["ACU"]["deps"])
        b.generate(self.folder, self.game, list(cases), self.out, mods)
        with ZipFile(self.out) as z:
            self.assertEqual({n: z.read(n) for n in z.namelist()}, expected)

    def test_restricted_auxiliary_files(self):
        for i, name in enumerate(["engine/tools/scc_lib.dll", "red4ext/plugins/ACU/other.dll",
                                  "bin/x64/plugins/cyber_engine_tweaks/scripts/json/LICENSE",
                                  "r6/config/LICENSE", "r6/scripts/demo/LICENSE.exe"]):
            self.add(str(i), files={name: "fixture"})
        self.add("Empty", files={"red4ext/plugins/ACU/acu_rs.dll": b""})
        self.add("Unknown", files={"r6/scripts/demo/a.ini": "x", "r6/scripts/demo/b.ini": "y"})
        rejected = []
        self.assertFalse(b.catalog(self.folder, self.game, rejected=rejected))
        reason = next(r["reason"] for r in rejected if r["name"] == "Unknown.zip")
        self.assertIn("a.ini", reason)
        self.assertIn("b.ini", reason)

    def test_generic_assets_and_progress(self):
        base = "bin/x64/plugins/cyber_engine_tweaks/mods/Unseen/"
        payload = {base + sub: sub for sub in (
            "assets/icon.png", "config/theme.toml", "strings/pt-BR.csv",
            "presets/new.preset", "NOTICE", "init.lua")}
        payload.update({"r6/scripts/NewName/lang/data.json": "{}",
                        "r6/scripts/NewName/core.reds": "fixture"})
        self.add("New", files=payload)
        self.framework("CET")
        self.framework("redscript")
        events = []
        mods = b.catalog(self.folder, self.game, progress=lambda *args: events.append(args))
        self.assertEqual([e[1] for e in events], [0, 1, 2, 3])
        self.assertTrue(all(e[0] == "zip" and e[2] == 3 for e in events))
        b.generate(self.folder, self.game, list(mods), self.out, mods)
        with ZipFile(self.out) as archive:
            for key, value in payload.items():
                self.assertEqual(archive.read(key).decode(), value)

    def test_generic_companions_across_roots(self):
        self.framework("redscript")
        for name in ("Nimbus", "Faróis da Cidade"):
            payload = {
                f"archive/pc/mod/{name}.json": "{}",
                f"archive/pc/mod/{name}/strings/pt.csv": "a,b",
                f"r6/scripts/{name}.toml": "enabled=true",
                f"r6/input/{name}/docs/NOTICE": "notice",
                f"r6/tweaks/{name}/defaults/preset.json": "{}",
                f"archive/pc/mod/{name}.archive": "data",
                f"r6/scripts/{name}.reds": "script",
                f"r6/input/{name}.xml": "<bindings/>",
                f"r6/tweaks/{name}.yaml": "test: 1",
            }
            self.add(name, files={"Release 1.0/Cyberpunk 2077/"+p: value for p, value in payload.items()})
        mods = self.scan()
        self.assertEqual(set(mods), {"Nimbus", "Faróis da Cidade", "redscript"})
        b.generate(self.folder, self.game, list(mods), self.out, mods)
        with ZipFile(self.out) as archive:
            for p, value in payload.items():
                self.assertEqual(archive.read(p).decode(), value)
            self.assertFalse(any(p.startswith("Release") for p in archive.namelist()))

    def test_unrelated_or_dangerous_companions(self):
        for i, path in enumerate([
            "archive/pc/mod/Other.ini", "archive/pc/mod/Other/note.txt",
            "archive/pc/mod/Test/setup.ps1", "archive/pc/mod/Test/desktop.ini",
            "archive/pc/mod/Test/file.dll.txt", "archive/pc/mod/Test/a.exe/notes.md",
            "r6/scripts/Test/config.toml", "r6/config/Test.xml", "r6/cache/Test.xml",
            "engine/config/platform/pc/Test.ini", "bin/x64/Test.dll",
        ]):
            self.add(str(i), files={"archive/pc/mod/Test.archive":"a", path:"b"})
        self.add("Fake", files={"archive/pc/mod/Test.archive":"a", "archive/pc/mod/Test.json":"MZfake"})
        self.add("Orphan", files={"archive/pc/mod/Test.json":"{}"})
        self.add("Branch", files={"Outer/A/r6/input/test.xml":"a", "Outer/B/r6/input/two.xml":"b"})
        self.add("Optional", files={"Outer/Options 1/Cyberpunk 2077/r6/input/test.xml":"a"})
        self.add("Protected", files={"Outer/engine/Extra/r6/input/test.xml":"a"})
        self.assertFalse(self.scan())

    def test_auxiliary_boundaries(self):
        for index, (name, content) in enumerate([
            ("other/config.ini", "text"), ("new/plugin.dll", "code"),
            ("new/setup.cmd", "code"), ("new/file.exe.txt", "code"),
            ("new/demo.png", "MZfake"), ("new/file.dat", "unknown"),
            ("new/main.reds/notes.md", "invalid tree"),
        ]):
            self.add(str(index), files={"r6/scripts/new/main.reds": "source",
                                       "r6/scripts/" + name: content})
        self.assertFalse(self.scan())

    def test_reported_plugin_layouts(self):
        plugins = {
            "ArchiveXL": ["Bundle/ArchiveXL.archive", "Bundle/Migration.xl",
                          "Bundle/PhotoModeScope.xl", "Bundle/Extra/OtherScope.xl"],
            "Codeware": ["Scripts/Codeware." + part + ".reds" for part in
                         ("Global", "Localization", "UI", "UI.TextInput")] + ["Scripts/Codeware.reds"],
            "TweakXL": ["Data/ExtraFlats.dat", "Data/InheritanceMap.dat",
                        "Scripts/TweakXL.Global.reds", "Scripts/TweakXL.reds"],
        }
        expected = {}
        for mod, members in plugins.items():
            root = "red4ext/plugins/" + mod + "/"
            files = {root + member: member.encode() for member in members + [mod + ".dll"]}
            self.add(mod, files=files)
            expected.update(files)
        compiler = {p: b"fixture" for p in ["engine/tools/scc.exe", "engine/tools/scc_lib.dll",
                    "engine/config/base/scripts.ini", "r6/config/cybercmd/scc.toml"]}
        self.add("redscript", files=compiler)
        expected.update(compiler)
        for tool in ("RED4ext", "CET"):
            self.framework(tool)
            expected.update({p: b"fixture" for p in b.FRAMEWORKS[tool][0]})
        mods = self.scan()
        self.assertEqual(len(mods), 6)
        with self.assertRaisesRegex(ValueError, "exige redscript"):
            b.plan(mods, ["Codeware", "RED4ext"])
        b.generate(self.folder, self.game, list(mods), self.out, mods)
        with ZipFile(self.out) as bundle:
            self.assertEqual({p: bundle.read(p) for p in bundle.namelist()}, expected)
        self.assertFalse((self.game / "red4ext").exists())
        dest = self.game / "r6/config/cybercmd/scc.toml"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "diferente"):
            b.plan(self.scan(), ["redscript"])

    def test_plugin_layout_boundaries(self):
        plugin = "red4ext/plugins/Codeware/"
        for index, path in enumerate(["Scripts/other.dll", "Data/bad.exe.dat", "Bundle/bad.exe",
                                      "Other/x.reds", "Scripts/file.dat", "../escape.reds",
                                      "Data/file.reds", "Bundle/../../x.archive"]):
            self.add(str(index), files={plugin + "Codeware.dll": "fixture", plugin + path: "x"})
        self.add("WrongOwner", files={plugin + "Codeware.dll": "fixture",
                                     "red4ext/plugins/TweakXL/Data/a.dat": "x"})
        self.add("Isolated", files={"r6/config/cybercmd/scc.toml": "x"})
        self.add("Unrelated", files={"engine/tools/scc.exe": "x",
                                    "engine/config/base/scripts.ini": "x",
                                    "r6/config/cybercmd/other.toml": "x"})
        self.assertFalse(self.scan())

    def test_unseen_plugin_names(self):
        self.framework("RED4ext")
        self.framework("redscript")
        for name, suffix in (("Solar Fields", ""), ("OtherPlugin", "_rs")):
            root = f"red4ext/plugins/{name}/"
            self.add("unrelated-" + name, files={
                root + "Bundle/resource.xl": "data",
                root + "Data/maps/index.dat": "data",
                root + "Scripts/example.reds": "source",
                root + name.lower() + suffix + ".dll": "fixture"})
        mods = self.scan()
        self.assertEqual(len(mods), 4)
        for name in ("unrelated-Solar Fields", "unrelated-OtherPlugin"):
            self.assertEqual(set(mods[name]["deps"]), {"RED4ext", "redscript"})
        b.generate(self.folder, self.game, list(mods), self.out, mods)
        with ZipFile(self.out) as z:
            self.assertIn("red4ext/plugins/OtherPlugin/otherplugin_rs.dll", z.namelist())

    def test_name_is_not_authorization(self):
        for name, path in (("ArchiveXL", "bin/x64/extra.dll"),
                           ("Codeware", "red4ext/plugins/Other/Codeware.dll"),
                           ("TweakXL", "red4ext/plugins/TweakXL/Data/extra.dll"),
                           ("Demo", "red4ext/plugins/Demo.exe/Demo.exe.dll")):
            self.add(name, files={path: "fixture"})
        self.assertFalse(self.scan())

    def test_same_folder_distinct_files(self):
        self.framework("redscript")
        self.add("A", files={"r6/scripts/A.reds": "one"})
        self.add("B", files={"r6/scripts/B.reds": "two"})
        names = ["A", "B", "redscript"]
        b.generate(self.folder, self.game, names, self.out, self.scan())
        with ZipFile(self.out) as result:
            self.assertEqual(result.read("r6/scripts/A.reds"), b"one")
            self.assertEqual(result.read("r6/scripts/B.reds"), b"two")
        self.add("B", files={"R6/Scripts/a.reds": "two"})
        with self.assertRaisesRegex(ValueError, "mesmo caminho"):
            b.plan(self.scan(), names)

    def test_cli(self):
        self.add("A")
        self.add("B")
        self.add("C")
        args = [sys.executable, "-I", "-B", b.__file__, self.folder, self.game,
                "--mods", "A", "B", "--saida", self.out]
        subprocess.run(args, check=True, capture_output=True)
        with ZipFile(self.out) as z:
            self.assertEqual(len(z.namelist()), 2)
            self.assertEqual(z.read(b.PREFIX + "A.archive"), b"A")
            self.assertFalse((self.game / "archive").exists())
            z.extractall(self.game)  # Apenas o pacote sintético criado neste teste.
        self.assertTrue(self.scan()["A"]["installed"])
        self.assertFalse(self.scan()["C"]["installed"])
        self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)

    def test_dependencies(self):
        self.add("A", {"B": "*"})
        self.add("B", {"C": "1"})
        with self.assertRaisesRegex(ValueError, "exige C"):
            b.plan(self.scan(), ["A", "B"])
        self.add("C", {"A": "*"})
        mods = self.scan()
        self.assertEqual(len(b.plan(mods, ["A", "B", "C"])), 3)
        with self.assertRaises(ValueError):
            b.plan(mods, ["A", "B"])
        dest = self.game / b.PREFIX / "C.archive"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"C")
        preview = self.scan()
        self.assertEqual(len(b.plan(preview, ["A", "B"])), 2)
        dest.write_bytes(b"D")
        with self.assertRaisesRegex(ValueError, "exige C"):
            b.generate(self.folder, self.game, ["A", "B"], self.out, preview)
        self.assertFalse(self.out.exists())
        self.add("B", {"C": "2"})
        with self.assertRaisesRegex(ValueError, "exige C"):
            b.plan(self.scan(), ["A", "B", "C"])

    def test_confirm_incomplete(self):
        self.add("A", {"B": "*"})
        self.add("B", {"C": "1", "D": "*"})
        self.add("C")
        mods = self.scan()
        missing = []
        b.plan(mods, ["A", "B"], missing=missing)
        self.assertEqual({item["dependency"] for item in missing}, {"C", "D"})
        with self.assertRaises(ValueError):
            b.generate(self.folder, self.game, ["A", "B"], self.out, mods, confirmed=missing[:1])
        self.assertFalse(self.out.exists())
        b.generate(self.folder, self.game, ["A", "B"], self.out, mods, confirmed=missing)
        with ZipFile(self.out) as archive:
            self.assertEqual(len(archive.namelist()), 2)

    def test_conflicts(self):
        self.add("A")
        self.add("B", files={b.PREFIX + "a.archive": "A"})
        self.assertEqual(len(b.plan(self.scan(), ["A", "B"])), 1)
        self.assertFalse(b.file_conflicts(self.scan(), ["A", "B"]))
        self.add("B", files={b.PREFIX + "a.archive": "B"})
        conflicts = b.file_conflicts(self.scan(), ["A", "B"])
        self.assertEqual(conflicts["A"][b.PREFIX + "A.archive"], ["B"])
        self.assertEqual(conflicts["B"][b.PREFIX + "a.archive"], ["A"])
        with self.assertRaisesRegex(ValueError, "Conflito"):
            b.plan(self.scan(), ["A", "B"])
        dest = self.game / b.PREFIX / "A.archive"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"B")
        with self.assertRaisesRegex(ValueError, "diferente"):
            b.plan(self.scan(), ["A"])

    def test_manifest(self):
        path = self.add("A")
        meta = path.with_suffix(".json")
        meta.unlink()
        mods = self.scan()
        self.assertFalse(mods["A"]["known"])
        self.assertEqual(len(b.plan(mods, ["A"])), 1)
        meta.write_text(json.dumps(dict(sha256=b.file_hash(path), requires={},
                                        optional={"Extra": "*"})))
        self.assertEqual(len(b.plan(self.scan(), ["A"])), 1)
        with self.assertRaisesRegex(ValueError, "alterado"):
            b.generate(self.folder, self.game, ["A"], self.out, mods)
        meta.write_text('{"sha256":"invalido"}')
        self.assertEqual(self.scan(), {})

    def test_mixed_layout(self):
        names = ["archive/pc/mod/neon.archive.xl", "r6/input/atalhos.xml",
                 "r6/scripts/Opções/ação.reds", "r6/tweaks/demo/test.yaml",
                 "r6/tweaks/a.yml", "r6/tweaks/b.tweak",
                 "bin/x64/plugins/cyber_engine_tweaks/mods/Demo/init.lua",
                 "bin/x64/plugins/cyber_engine_tweaks/mods/Demo/data/config.json"]
        self.add("Mixed", files={"Cyberpunk 2077/" + n: n for n in names})
        for tool in ("CET", "redscript"):
            self.framework(tool)
        b.generate(self.folder, self.game, ["Mixed", "CET", "redscript"], self.out, self.scan())
        with ZipFile(self.out) as z:
            self.assertEqual(z.namelist()[:len(names)], names)
            for name in names:
                self.assertEqual(z.read(name).decode(), name)
        self.assertFalse((self.game / "r6").exists())

    def test_ambiguous_and_unsafe(self):
        for i, path in enumerate(["r6/config/input.xml", "r6/scripts/../bad.reds",
                                  "r6/scripts/CON/a.reds", "bin/x64/plugins/mod.dll",
                                  "r6/scripts/demo./test.reds", "r6/scripts/EXAMPLE.reds",
                                  "option2/r6/input/test.xml", "r6/scripts/test.txt"]):
            self.add(str(i), files={"r6/scripts/example.reds": "a", path: "b"})
        self.add("Optional", files={"optional/r6/input/test.xml": "a"})
        self.assertFalse(self.scan())

    def test_framework_paths(self):
        paths = [
            "bin/x64/plugins/cyber_engine_tweaks/mods/AppearanceChangeUnlocker/character-presets/female/Corpo.acu.preset",
            "r6/config/redsUserHints/ArchiveXL.toml",
            "r6/config/redsUserHints/CyberwareEx.toml",
            "red4ext/plugins/ArchiveXL/ArchiveXL.dll",
            "red4ext/plugins/TweakXL/LICENSE",
            "red4ext/plugins/TweakXL/TweakXL.dll",
        ]
        self.add("Mixed", files={n: "fixture" for n in paths})
        single = "red4ext/plugins/Codeware/Codeware.dll"
        self.add("Codeware", files={single: "fixture"})
        self.add("Wrapped", files={"Bundle/" + single: "fixture"})
        self.assertIn(single.lower(), self.scan()["Wrapped"]["files"])
        with self.assertRaisesRegex(ValueError, "exige RED4ext"):
            b.plan(self.scan(), ["Codeware"])
        self.framework("RED4ext")
        b.generate(self.folder, self.game, ["Mixed", "Codeware", "RED4ext"], self.out, self.scan())
        with ZipFile(self.out) as z:
            self.assertCountEqual(z.namelist(), paths + [single] + list(b.FRAMEWORKS["RED4ext"][0]))
        self.assertFalse((self.game / "red4ext").exists())

    def test_review_whole_package(self):
        for i, name in enumerate(["bin/x64/global.ini", "bin/x64/winmm.dll",
                                  "engine/config/base/scripts.ini", "plugins/Codeware/Codeware.dll",
                                  "red4ext/plugins/Codeware/Other.dll"]):
            self.add(str(i), files={name: "fixture", b.PREFIX + "ok.archive": "fixture"})
        issues = []
        self.assertFalse(b.catalog(self.folder, self.game, rejected=issues))
        self.assertEqual(len(issues), 5)
        self.assertIn("global.ini", issues[0]["reason"])

    def test_xl_expansion(self):
        with ZipFile(self.folder / "Equipment.zip", "w", b.ZIP_DEFLATED) as z:
            z.writestr(b.PREFIX + "EquipmentEx.archive.xl", "x" * 1000000)
            z.writestr(b.PREFIX + "empty.xl", "")
        with ZipFile(self.folder / "Oversize.zip", "w", b.ZIP_DEFLATED) as z:
            for n in range(3):
                z.writestr(b.PREFIX + str(n) + ".xl", "a" * 8000000)
        self.assertEqual(list(self.scan()), ["Equipment"])

    def test_invalid(self):
        for i, name in enumerate(["../x", "bin/x64/Cyberpunk2077.exe",
                                  b.PREFIX + "con.archive", b.PREFIX + "a:b.archive"]):
            self.add(str(i), files={name: "x"})
        (self.folder / "bad.zip").write_bytes(b"invalid")
        self.add("ok")
        self.assertEqual(list(self.scan()), ["ok"])
        with self.assertRaisesRegex(ValueError, "fora do jogo"):
            b.generate(self.folder, self.game, ["ok"], self.game / self.out.name, self.scan())


if __name__ == "__main__":
    unittest.main()
