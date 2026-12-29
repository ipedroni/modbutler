import {createRequire} from 'node:module'
const {chromium}=createRequire(new URL('../src/frontend/package.json', import.meta.url))('playwright')
import assert from 'node:assert/strict'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {resolve} from 'node:path'
import {mkdtempSync, readdirSync, readFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
const root=mkdtempSync(resolve(tmpdir(),'mod-butler-'))
const portable=process.env.MODBUTLER_PORTABLE
const py=portable?resolve(portable,'app/runtime/python.exe'):resolve('../../../assets/shared/python/3.13/python.exe')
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
with zipfile.ZipFile(folder/'Unknown.zip','w') as z:z.writestr('r6/config/other.toml',b'fixture')
with zipfile.ZipFile(folder/'RED4ext.zip','w') as z:z.writestr('bin/x64/winmm.dll',b'fixture')
for name,file in [('Hotkeys','r6/scripts/Hotkeys/keys.reds'),('Input Loader','r6/input/test.xml'),('Neon '+('Long title '*10)+'Extra','archive/pc/mod/neon.archive.xl')]:
 p=folder/(name+'.zip')
 with zipfile.ZipFile(p,'w') as z:
  z.writestr('Cyberpunk 2077/'+file,b'test')
  if name.startswith('Neon'):
   z.writestr('Cyberpunk 2077/archive/pc/mod/neon.archive',b'test')
   z.writestr('Cyberpunk 2077/r6/scripts/Neon/main.reds',b'test')
 p.with_suffix('.json').write_text(json.dumps(dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),requires={'Input Loader':'*'} if name=='Hotkeys' else ({'Dependency '+str(i):'*' for i in range(8)} if name.startswith('Neon') else {}))))`)
const fixtureServer=`import runpy,sys
sys.path.insert(0,'src')
import nexus,butler,time
original_hash=butler.file_hash
def slow_hash(path):
 if path.name=="Hotkeys.zip": time.sleep(0.65)
 return original_hash(path)
butler.file_hash=slow_hash
def fixture(number):
 time.sleep(0.75)
 nodes=[dict(modId='1511',gameId='3333',externalRequirement=False,notes='requires at least version 0.5.0',modName='redscript')] if number=='111' else []
 return {'data':{'mod':{'modId':number,'name':{'1511':'redscript','111':'Hotkeys'}[number],
 'legacyModRequirementsEnabled':True,'modRequirements':{'nexusRequirements':{'nodes':nodes,'totalCount':len(nodes)},'dlcRequirements':[]}}}}
nexus.fetch=fixture
runpy.run_path('src/gui.py',run_name='__main__')`
const server=spawn(py,['-I','-B','-c',fixtureServer,'--no-browser'],{cwd:portable?resolve(portable,'app'):undefined,stdio:['ignore','pipe','inherit'],env:{...process.env,LOCALAPPDATA:root}})
let browser
try{
 const url=String((await once(server.stdout,'data'))[0]).trim()
 browser=await chromium.launch({channel:'msedge',headless:true,ignoreDefaultArgs:['--hide-scrollbars']})
 const page=await browser.newPage({viewport:{width:1200,height:900}})
 page.setDefaultTimeout(6000)
 page.on('pageerror',console.error)
 await page.goto(url)
 const version=readFileSync('CHANGELOG.md','utf8').match(/^## (v[0-9]{3}) /m)[1]
 await page.locator('header b').waitFor()
 assert.equal(await page.locator('header b').innerText(), 'Mod Butler '+version)
 assert.equal(await page.title(), 'Mod Butler '+version+' · Cyberpunk 2077')
 const button=name=>page.getByRole('button',{name,exact:true})
 const theme=page.getByRole('switch',{name:'Tema escuro'})
 assert.equal(await theme.isChecked(),false)
 assert.equal((await page.request.get(new URL('/modbutler.ico',url).href)).status(),200)
 for(const dark of [false,true]){
   assert.equal(await theme.isChecked(),dark)
   const close=button('Encerrar')
   await page.mouse.move(0,0)
   await page.waitForTimeout(220)
   const before=await close.evaluate(el=>getComputedStyle(el).backgroundColor)
   await close.hover()
   await page.waitForTimeout(220)
   const colors=el=>{
     const style=getComputedStyle(el)
     return [style.backgroundColor,style.color,style.borderTopColor]
   }
   const hovered=await close.evaluate(colors)
   assert.notEqual(hovered[0],before)
   const reference=button('Escolher pasta dos mods')
   await reference.hover()
   await page.waitForTimeout(220)
   assert.deepEqual(hovered,await reference.evaluate(colors))
   if(!dark){
     await Promise.all([page.waitForResponse(r=>r.url().endsWith('/theme')),theme.click()])
     await page.reload()
   }
 }
 await theme.click()
 await page.mouse.move(0,0)
 assert(await button('Gerar ZIP').isDisabled())
 await page.locator('#folder').fill(resolve(root,'Mods'))
 await page.locator('#game').fill(resolve(root,'Game'))
 await button('Ler ZIPs').click()
 const progress=page.getByRole('progressbar')
 await page.getByText('1 de 2 · Lendo ZIPs').waitFor()
 assert(await button('Gerar ZIP').isDisabled())
 assert.equal(await progress.getAttribute('aria-valuemax'),'6')
 await page.getByText('2 de 2 · Verificando requisitos').waitFor()
 await page.getByText(/Consulta ao Nexus · Compiler/).waitFor()
 await page.getByText('Leitura em andamento').waitFor()
 assert.equal(await page.getByText('Aguardando leitura').count(),0)
 await page.screenshot({path:'tests/results/progress.png'})
 await progress.waitFor({state:'detached'})
 async function checkGrid(width,columns){
   await page.setViewportSize({width,height:900})
   assert(await page.locator('header .row').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
   const cards=await page.locator('.mod').evaluateAll(nodes=>nodes.map(n=>{
     const box=n.getBoundingClientRect(), body=n
     return [box.x,box.width,box.height,body.scrollWidth<=body.clientWidth+1]
   }))
   assert.equal(cards.length,4)
   assert.equal(new Set(cards.map(c=>c[0])).size,columns)
   assert.equal(new Set(cards.map(c=>c[1])).size,1)
   assert.equal(new Set(cards.map(c=>c[2])).size,1)
   assert(cards.every(c=>c[3]))
   assert(await page.locator('.verify').evaluate(row=>{
     const [forget,check]=Array.from(row.querySelectorAll('button'),b=>b.getBoundingClientRect())
     return forget.top===check.top && check.left>=forget.right && check.left-forget.right<12 &&
       Math.abs(row.getBoundingClientRect().right-check.right)<1
   }))
 }
 await checkGrid(390,1)
 await checkGrid(820,2)
 await checkGrid(1200,3)
 await page.locator('.mod').filter({hasText:'redscript'}).filter({hasText:'Sem dependências obrigatórias'}).first().waitFor()
 const longCard=page.locator('.mod').filter({hasText:'Neon Long title'})
 const dialog=page.getByRole('dialog')
 async function closeDetails(){
   await page.keyboard.press('Escape')
   await dialog.waitFor({state:'detached'})
 }
 await longCard.getByText('Ver pendências').click()
 assert.equal(await dialog.getByText('Como identificamos').count(),0)
 const scroll=dialog.locator('[data-slot=scroll-area-viewport]')
 await scroll.evaluate(node=>node.scrollTop=node.scrollHeight)
 assert(await scroll.evaluate(node=>node.scrollTop>0))
 const thumb=dialog.locator('[data-orientation=vertical]>[data-slot=scroll-area-thumb]')
 await thumb.waitFor()
 async function checkThumb(area){
   const viewport=area.locator(':scope > [data-slot=scroll-area-viewport]')
   const handle=area.locator(':scope > [data-orientation=vertical] > [data-slot=scroll-area-thumb]')
   for(const fraction of [0,0.5,1]){
     await viewport.evaluate((el,f)=>{el.scrollTop=(el.scrollHeight-el.clientHeight)*f},fraction)
     const bounds=await handle.evaluate(async el=>{
       await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
       const bar=el.getBoundingClientRect(), track=el.parentElement.getBoundingClientRect()
       const root=el.parentElement.parentElement.getBoundingClientRect()
       return {top:bar.top-track.top,bottom:track.bottom-bar.bottom,
               inside:bar.top>=root.top-1&&bar.bottom<=root.bottom+1}
     })
     assert(bounds.inside&&bounds.top>=-1&&bounds.bottom>=-1,
            'Barra fora da área: '+JSON.stringify(bounds))
     if(fraction===0)assert(Math.abs(bounds.top)<=1)
     if(fraction===1)assert(Math.abs(bounds.bottom)<=1)
   }
 }
 await checkThumb(dialog.locator('.mod-body'))
 assert.equal(await dialog.locator('details').count(),0)
 assert.deepEqual(await dialog.locator('.file-group h4').allTextContents(),['archive','r6'])
 assert.deepEqual(await dialog.locator('.file-group li>strong').allTextContents(),['pc','mod','scripts','Neon'])
 assert.deepEqual(await dialog.locator('.file-group>ul>li>ul>li>ul>li>span').allTextContents(),['neon.archive','neon.archive.xl','main.reds'])
 assert.equal(await dialog.locator('.file-group li svg.lucide-corner-down-right').count(),7)
 assert.equal(await thumb.evaluate(node=>getComputedStyle(node).width),'5px')
 await closeDetails()
 for(const width of [1200,390]){
   await page.setViewportSize({width,height:650})
   await checkThumb(page.locator('.library-scroll'))
   assert(await page.locator('.library-scroll > [data-orientation=vertical]').evaluate(track=>{
     const rect=track.getBoundingClientRect()
     const viewport=track.parentElement.querySelector('[data-slot=scroll-area-viewport]')
     return rect.top===0 && rect.bottom===innerHeight &&
       document.documentElement.clientWidth===innerWidth && document.documentElement.scrollHeight===innerHeight &&
       getComputedStyle(viewport).scrollbarWidth==='none'
   }))
 }
 await page.setViewportSize({width:1200,height:900})
 await page.locator('.library-scroll > [data-slot=scroll-area-viewport]').evaluate(node=>node.scrollTop=0)
 await page.getByText(/Fora da seleção/).click()
 await page.getByText(/winmm.dll/).waitFor()
 await page.getByText('Ver caminhos e motivos').click()
 await page.getByText(/other.toml/).waitFor()
 await page.getByText(/Fora da seleção/).click()
 const hotkeys=dialog
 const hotcard=page.locator('.mod').filter({hasText:'Hotkeys'})
 await page.getByText('redscript',{exact:true}).waitFor()
 await hotcard.getByText('Ver pendências').click()
 assert.equal(await page.getByLabel('URL do Nexus para Compiler 1511').count(),0)
 await hotkeys.getByLabel('URL do Nexus para Hotkeys').fill('https://example.com/erro')
 await hotkeys.getByText('Salvar URL').click()
 await hotkeys.getByRole('alert').filter({hasText:'URL correta'}).waitFor()
 await hotkeys.getByLabel('URL do Nexus para Hotkeys').fill('https://www.nexusmods.com/cyberpunk2077/mods/111')
 await hotkeys.getByText('Salvar URL').click()
 await hotkeys.getByRole('link',{name:/Hotkeys no Nexus/}).waitFor()
 assert.equal(await hotkeys.locator('[data-slot=scroll-area-content] > .nexus:first-child').count(),1)
 assert.doesNotMatch(await hotkeys.innerText(),/SHA-256|[a-f0-9]{64}|Confira no Nexus se precisa|requires at least/i)
 await hotkeys.getByRole('button',{name:'Selecionar redscript'}).waitFor()
 assert.equal(await hotkeys.locator('.nexus p').count(),0)
 await hotkeys.getByRole('button',{name:'Trocar página do Nexus'}).click()
 await hotkeys.getByText(/sem alterar seus arquivos/).waitFor()
 await hotkeys.getByRole('button',{name:'Cancelar'}).click()
 assert.equal(await hotkeys.getByLabel('URL do Nexus para Hotkeys').count(),0)
 await page.reload()
 await hotcard.getByText('Ver pendências').waitFor()
 assert.equal(await page.locator('#folder').inputValue(),resolve(root,'Mods'))
 assert.equal(await page.locator('#game').inputValue(),resolve(root,'Game'))
 await page.getByRole('checkbox',{name:'Hotkeys'}).click()
 await button('Gerar ZIP').click()
 await dialog.getByText('Faltam dependências').waitFor()
 assert.equal(await dialog.locator('.dep').count(),2)
 await button('Voltar à seleção').click()
 assert(!readdirSync(resolve(root,'Mods')).some(n=>n.startsWith('mod-butler-')))
 await page.setViewportSize({width:390,height:650})
 await button('Gerar ZIP').click()
 await button('Gerar ZIP mesmo assim').waitFor()
 assert(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth+1))
 await button('Gerar ZIP mesmo assim').click()
 await page.getByText(/ZIP pronto/).waitFor()
 run(`import zipfile,sys
from pathlib import Path
root=Path(sys.argv[1])
bundle, = (root/'Mods').glob('mod-butler-*.zip')
with zipfile.ZipFile(bundle) as z:
 assert z.namelist()==['r6/scripts/Hotkeys/keys.reds']
bundle.rename(root/'partial.zip')`)
 await page.setViewportSize({width:1200,height:900})
 await button('Gerar ZIP').click()
 await dialog.getByText('Faltam dependências').waitFor()
 await button('Incluir redscript no ZIP').click()
 await button('Incluir Input Loader no ZIP').click()
 await dialog.getByText('Dependências atendidas').waitFor()
 await closeDetails()
 await page.locator('footer strong').filter({hasText:'4 arquivo'}).waitFor()
 await page.locator('.gridmods').evaluate(el=>el.scrollIntoView({block:'center'}))
 await page.locator('.gridmods').screenshot({path:'tests/results/cards.png',animations:'disabled'})
 await page.screenshot({path:'tests/results/selection.png'})
 assert(await button('Gerar ZIP').isEnabled())
 await button('Gerar ZIP').click()
 assert(await button('Gerar ZIP').isDisabled())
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
 await button('Revisar retirada').waitFor()
 assert(await button('Revisar retirada').isDisabled())
 assert.equal(await page.locator('.mod').count(),3)
 await page.getByRole('tab',{name:'Desinstalar',selected:true}).waitFor()
 await page.locator('.gridmods').evaluate(el=>el.scrollIntoView({block:'center'}))
 await page.locator('.gridmods').screenshot({path:'tests/results/installed.png',animations:'disabled'})
 await page.screenshot({path:'tests/results/check.png',animations:'disabled'})
 await page.getByRole('checkbox',{name:'Input Loader'}).click()
 await button('Revisar retirada').click()
 await dialog.getByText(/Hotkeys precisa de Input Loader/).waitFor()
 assert(await button('Confirmar retirada').isDisabled())
 await button('Cancelar').click()
 await button('Limpar seleção').click()
 await page.getByRole('checkbox',{name:'Hotkeys'}).click()
 await button('Revisar retirada').click()
 await dialog.getByText('r6/scripts/Hotkeys/keys.reds').waitFor()
 await button('Confirmar retirada').click()
 await page.getByText('Arquivos retirados · 1').waitFor({timeout:20000})
 assert.equal(await page.locator('.mod').count(),2)
 await button('Desfazer retirada').click()
 await button('Restaurar arquivos').click()
 await page.getByText('Arquivos restaurados · 1').waitFor({timeout:20000})
 assert.equal(await page.locator('.mod').count(),3)
 await page.getByRole('tab',{name:'Instalar',exact:true}).click()
 run(`import sys,zipfile
from pathlib import Path
with zipfile.ZipFile(Path(sys.argv[1])/'Mods/Compiler 1511.zip','w') as z:
 z.writestr('engine/tools/scc.exe',b'updated')
 z.writestr('engine/config/base/scripts.ini',b'fixture')`)
 await button('Verificar novamente').click()
 await page.getByText(/Versão diferente/).waitFor()
 await page.getByRole('checkbox',{name:'Compiler 1511'}).click()
 await page.getByText(/Arquivos que mudam/).waitFor()
 assert(await button('Gerar ZIP').isEnabled())
 await button('Limpar seleção').click()
 run(`import sys,zipfile
from pathlib import Path
folder=Path(sys.argv[1])/'Mods/Extras/UI'
folder.mkdir(parents=True)
with zipfile.ZipFile(folder/'Other.zip','w') as z:
 z.writestr('r6/scripts/Hotkeys/keys.reds',b'other')`)
 await button('Verificar novamente').click()
 await page.getByRole('checkbox',{name:'Extras/UI/Other'}).waitFor()
 await page.getByLabel('Buscar mods').fill('Extras')
 assert.equal(await page.locator('.mod').count(),1)
 assert.equal(await page.locator('.mod label strong').innerText(),'Other')
 await page.getByRole('checkbox',{name:'Extras/UI/Other'}).click()
 await page.getByLabel('Buscar mods').fill('')
 await page.getByRole('checkbox',{name:'Hotkeys'}).click()
 await hotcard.getByText('Ver conflito').click()
 await dialog.locator('.file-group.conflict .file-conflict .alert').filter({hasText:'Conflito com Extras/UI/Other'}).waitFor()
 await closeDetails()
 assert(await button('Gerar ZIP').isDisabled())
 await page.locator('.mod').filter({hasText:'Other'}).getByText('Ver conflito').click()
 await dialog.locator('.file-group.conflict .file-conflict .alert').filter({hasText:'Conflito com Hotkeys'}).waitFor()
 await closeDetails()
 await page.getByRole('checkbox',{name:'Other'}).click()
 await button('Gerar ZIP').waitFor()
 await hotcard.getByText('Ver conflito').waitFor({state:'detached'})
 await button('Esquecer pastas').click()
 await page.waitForFunction(()=>document.querySelector('#folder').value==='')
 await page.reload()
 await page.locator('#folder:enabled').waitFor()
 assert.equal(await page.locator('#game').inputValue(),'')
 assert.equal(await page.locator('#folder').inputValue(),'')
 await button('Encerrar').click()
 await page.getByText('Mod Butler encerrado').waitFor()
 console.log('OK: seleção, bloqueio, ZIP, verificação e consulta')
} finally {
 await browser?.close()
 server.kill()
}
