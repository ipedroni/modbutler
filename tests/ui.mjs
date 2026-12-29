import {createRequire} from 'node:module'
const {chromium}=createRequire(new URL('../src/frontend/package.json', import.meta.url))('playwright')
import assert from 'node:assert/strict'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {resolve} from 'node:path'
import {mkdtempSync, readdirSync, readFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
const root=mkdtempSync(resolve(tmpdir(),'mod-butler-'))
const py=resolve('../../../assets/shared/python/3.13/python.exe')
const run=code=>execFileSync(py,['-I','-B','-c',code,root])
run(`import sys,zipfile,json,hashlib
from pathlib import Path
root=Path(sys.argv[1])
exe=root/'Game/bin/x64/Cyberpunk2077.exe'
exe.parent.mkdir(parents=True)
exe.touch()
folder=root/'Mods'
folder.mkdir()
with zipfile.ZipFile(folder/'Compiler 1511.zip','w') as z:
 z.writestr('engine/tools/scc.exe',b'fixture')
 z.writestr('engine/config/base/scripts.ini',b'fixture')
with zipfile.ZipFile(folder/'RED4ext.zip','w') as z:z.writestr('bin/x64/winmm.dll',b'fixture')
for name,file in [('Hotkeys','r6/scripts/Hotkeys/keys.reds'),('Input Loader','r6/input/test.xml'),('Neon','archive/pc/mod/neon.archive.xl')]:
 p=folder/(name+'.zip')
 with zipfile.ZipFile(p,'w') as z:z.writestr('Cyberpunk 2077/'+file,b'test')
 p.with_suffix('.json').write_text(json.dumps(dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),requires={'Input Loader':'*'} if name=='Hotkeys' else {})))`)
const server=spawn(py,['-I','-B','src/gui.py','--no-browser'],{stdio:['ignore','pipe','inherit']})
let browser
try{
 const url=String((await once(server.stdout,'data'))[0]).trim()
 browser=await chromium.launch({channel:'msedge',headless:true})
 const page=await browser.newPage({viewport:{width:1200,height:900}})
 page.setDefaultTimeout(6000)
 page.on('pageerror',console.error)
 await page.goto(url)
 const version=readFileSync('CHANGELOG.md','utf8').match(/^## (v[0-9]{3}) /m)[1]
 await page.locator('header b').waitFor()
 assert.equal(await page.locator('header b').innerText(), 'Mod Butler '+version)
 assert.equal(await page.title(), 'Mod Butler '+version+' · Cyberpunk 2077')
 const button=name=>page.getByRole('button',{name,exact:true})
 await page.locator('#folder').fill(resolve(root,'Mods'))
 await page.locator('#game').fill(resolve(root,'Game'))
 await button('Ler ZIPs').click()
 await page.getByText(/Fora da seleção/).click()
 await page.getByText(/winmm.dll/).waitFor()
 await page.getByText(/Fora da seleção/).click()
 const hotkeys=page.locator('.mod').filter({hasText:'Hotkeys'})
 await hotkeys.getByText('Conferir no Nexus Mods').click()
 await hotkeys.getByLabel('URL do Nexus para Hotkeys').fill('https://example.com/erro')
 await hotkeys.getByText('Consultar Nexus').click()
 await hotkeys.getByRole('alert').filter({hasText:'URL correta'}).waitFor()
 await hotkeys.getByText('Conferir no Nexus Mods').click()
 await page.getByRole('checkbox',{name:'Hotkeys'}).click()
 await page.getByText(/Hotkeys exige/).waitFor()
 assert(await button('Gerar ZIP').isDisabled())
 await button('Selecionar redscript').click()
 await button('Selecionar Input Loader').click()
 await page.locator('footer strong').filter({hasText:'4 arquivo'}).waitFor()
 await page.screenshot({path:'tests/results/selection.png'})
 await button('Gerar ZIP').click()
 await page.getByText(/ZIP pronto/).waitFor()
 assert(readdirSync(resolve(root,'Mods')).some(n=>n.startsWith('mod-butler-')))
 run(`import zipfile,sys
from pathlib import Path
root=Path(sys.argv[1])
with zipfile.ZipFile(next((root/'Mods').glob('mod-butler-*.zip'))) as z:
 assert len(z.namelist())==4
 z.extractall(root/'Game')`)
 await button('Verificar novamente').click()
 await page.getByText(/Instalado/).first().waitFor()
 await page.getByRole('tab',{name:'Desinstalar'}).click()
 await page.getByText(/Somente consulta/).waitFor()
 assert.equal(await page.locator('.mod').count(),3)
 await page.getByRole('tab',{name:'Desinstalar',selected:true}).waitFor()
 await page.screenshot({path:'tests/results/check.png',animations:'disabled'})
 await button('Encerrar').click()
 await page.getByText('Mod Butler encerrado').waitFor()
 console.log('OK: seleção, bloqueio, ZIP, verificação e consulta')
} finally {
 await browser?.close()
 server.kill()
}
