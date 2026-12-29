from pathlib import Path
import hashlib
import zipfile

root = Path(__file__).resolve().parents[1]
source = root / '../../../assets/shared/design-systems/coss-ui/coss-ui-main.zip'
if hashlib.sha256(source.read_bytes()).hexdigest() != '4b904840945c0753fc5022d6fcd8337279e8d7e16fdf34b8c66d62495a9b0bed':
    raise ValueError("Revise a versão local da coss ui")
files = ['lib/utils.ts', 'styles/globals.css', 'LICENSE']
files += ['components/' + name + '.tsx' for name in
          'button card input tabs checkbox spinner segmented-control progress scroll-area dialog switch'.split()]
with zipfile.ZipFile(source) as z:
    for file in files:
        target = root / 'src/frontend/vendor' / file
        target.parent.mkdir(parents=True, exist_ok=True)
        prefix = 'ui-main/' if file == 'LICENSE' else 'ui-main/packages/ui/src/'
        target.write_bytes(z.read(prefix + file))
