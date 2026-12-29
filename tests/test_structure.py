"""Verifica o bloqueio sem tocar nos arquivos da raiz real."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Structure(unittest.TestCase):
    def test_unexpected_root_items(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'harness').mkdir()
            shutil.copy(source / 'harness/check.ps1', root / 'harness')
            shutil.copy(source / 'CONSTITUTION.md', root)
            (root / 'node_modules').mkdir()
            html = root / 'index.html'
            html.write_text('teste')
            run = subprocess.run(['pwsh', '-NoProfile', '-File', 'harness/check.ps1'],
                                 cwd=root, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            for name in (b'node_modules', b'index.html'):
                self.assertIn(name, run.stderr)
            self.assertEqual(html.read_text(), 'teste')
            self.assertTrue((root / 'node_modules').is_dir())


if __name__ == '__main__':
    unittest.main()
