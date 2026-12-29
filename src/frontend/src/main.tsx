import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Button} from '@coss/ui/components/button'
import {Card} from '@coss/ui/components/card'
import {Input} from '@coss/ui/components/input'
import {Checkbox} from '@coss/ui/components/checkbox'
import {Tabs,TabsList,TabsTab,TabsPanel} from '@coss/ui/components/tabs'
import {Box,FolderOpen,Gamepad2,RefreshCw,Search,PackageOpen,FileArchive,Layers3,ShieldCheck,TriangleAlert} from 'lucide-react'
import '../vendor/styles/globals.css'
import './style.css'

declare const __APP_VERSION__: string

type Mod = {name:string;sha:string;version:string|null;deps:Record<string,string>;known:boolean;installed:boolean;changed:boolean;found:number;files:string[];size:number}
type Scan = {id:string;mods:Mod[];issues:{name:string;reason:string}[]}
type Plan = {count:number;warnings:string[];error?:string}
async function request<T>(action:string,data:object):Promise<T>{
  const res=await fetch('/'+action,{method:'POST',headers:{'X-Butler':document.querySelector<HTMLMetaElement>('meta[name=butler]')!.content,'Content-Type':'application/json'},body:JSON.stringify(data)})
  if(!res.ok) throw Error('Reabra o Mod Butler e tente novamente.')
  const result=await res.json()
  if(result.error) throw Error(result.error)
  return result
}
function App(){
  const [paths,setPaths]=useState({folder:'',game:''})
  const [scan,setScan]=useState<Scan>()
  const [time,setTime]=useState('')
  const [selection,select]=useState<string[]>([])
  const [plan,setPlan]=useState<Plan>()
  const [busy,setBusy]=useState('')
  const [error,setError]=useState('')
  const [output,setOutput]=useState('')
  const [tab,setTab]=useState('install')
  const [query,search]=useState('')
  const install=tab==='install'
  const mods=scan?.mods??[]
  const review=(scan?.issues??[]).filter(i=>(i.name+" "+i.reason).toLowerCase().includes(query.toLowerCase()))
  const visible=mods.filter(m=>(install||m.found)&&[m.name,...m.files].some(t=>t.toLowerCase().includes(query.toLowerCase())))
  const hidden=selection.filter(n=>!visible.some(m=>m.name===n)).length
  function change(next:string[]){
    select(next);setPlan(undefined);setError('');setOutput('')
  }
  function edit(next:typeof paths){
    setPaths(next);setScan(undefined);change([]);search('')
  }
  async function run(message:string,task:()=>Promise<void>){
    setBusy(message);setError('');setOutput('')
    try{await task()}catch(e){setError((e as Error).message)}finally{setBusy('')}
  }
  async function read(next:typeof paths){
    setScan(undefined);change([])
    const result=await request<Scan>('scan',next)
    setScan(result);setTime(new Date().toLocaleTimeString('pt-BR'))
  }
  function browse(key:keyof typeof paths){
    run('Escolha uma pasta no Windows',async()=>{
      const {path}=await request<{path:string}>('choose',{})
      if(path){
        const next={...paths,[key]:path}
        edit(next)
        if(next.folder){setBusy('Lendo ZIPs…');await read(next)}
      }
    })
  }
  useEffect(()=>{
    if(!scan||!selection.length)return
    let active=true
    request<Plan>('plan',{id:scan.id,selection}).then(p=>{if(active)setPlan(p)})
      .catch(e=>{if(active)setPlan({count:0,warnings:[],error:e.message})})
    return ()=>{active=false}
  },[selection,scan])
  function generate(){
    run('Conferindo os arquivos e criando o ZIP…',async()=>{
      const result=await request<{output:string}>('generate',{id:scan?.id,selection})
      setOutput(result.output)
    })
  }
  const editable=!!(install&&!busy)
  const status=busy||error||(install&&plan?.error)||''
  const panel=<>
    <div className="bar">
      <h2>{install?'Mods disponíveis':'Mods encontrados'} <small>{visible.length}</small></h2>
      <label className="search"><Search/><Input aria-label="Buscar mods" placeholder="Buscar mod ou arquivo" value={query} onChange={e=>search(e.target.value)}/></label>
    </div>
    {install&&review.length>0&&<details className="review" open={!visible.length}>
      <summary>Fora da seleção ({review.length}) · Ver motivos</summary>
      <p>Esses ZIPs ficaram de fora por inteiro. Confira o motivo antes de tentar outra versão do mod.</p>
      {review.map(i=><div key={i.name}><strong>{i.name}</strong><p>{i.reason}</p></div>)}
    </details>}
    {!install&&<p className="alert">A retirada de arquivos ainda está desativada. Você pode conferir os arquivos encontrados.</p>}
    {!visible.length&&install&&review.length?null:!visible.length?<Card className="empty">
      <div className="mark"><PackageOpen size={34}/></div>
      <h3>{busy||(!scan?'Sua biblioteca de mods':query?'Nenhum resultado':install?'Nenhum ZIP compatível':'Nenhum arquivo encontrado')}</h3>
      <p>{query?'Tente outro nome ou caminho.':!install?'Confira a pasta do jogo e verifique novamente.':!scan?'Escolha a pasta dos ZIPs para ver os mods e conferir as dependências.':'Confira os formatos dos pacotes ou escolha outra pasta.'}</p>
      {!query&&install&&<Button variant="outline" disabled={!!busy} onClick={()=>browse('folder')}><FolderOpen/>Escolher pasta dos ZIPs</Button>}
    </Card>:<section className="gridmods">{visible.map(m=>{
      const selected=selection.includes(m.name)
      const missing=Object.entries(m.deps).filter(([name,v])=>!mods.some(d=>d.name===name&&(d.installed||selection.includes(name))&&(v==='*'||v===d.version)))
      return <Card key={m.name} className={'mod '+(selected&&install?'selected':'')}>
        <label className="row"><Box/><strong>{m.name}</strong>{m.version&&<small>v{m.version}</small>}
          {install&&<Checkbox aria-label={m.name} checked={selected} disabled={!editable} onCheckedChange={value=>change(value?[...selection,m.name]:selection.filter(n=>n!==m.name))}/>}</label>
        <p>{m.changed?'Arquivo alterado':m.installed?'Instalado':!paths.game?'Sem verificação':m.found?'Instalação parcial':'Disponível'}{paths.game&&<> · {m.found} de {m.files.length} no disco</>}</p>
        {m.files.some(f=>f.toLowerCase().endsWith(".dll"))&&<p className="warn">Contém DLL. Confira a origem do plugin antes de extrair.</p>}
        {!m.known?<p className="warn">Dependências não informadas</p>:!Object.keys(m.deps).length?<p>Sem dependências obrigatórias</p>:<p className={missing.length?'warn':''}>Requer {Object.entries(m.deps).map(([n,v])=>n+(v==='*'?'':' '+v)).join(', ')}</p>}
        {missing.map(([n,v])=>install&&mods.some(d=>d.name===n&&(v==='*'||v===d.version))?<Button key={n} variant="outline" disabled={!editable} onClick={()=>change([...selection,n])}>Selecionar {n}</Button>:<p key={n} className="warn">Falta {n} em versão compatível.</p>)}
        <details><summary>Arquivos ({m.files.length})</summary>{m.files.map(f=><div key={f}>{f}</div>)}<p>SHA-256 do ZIP</p><code>{m.sha}</code></details>
      </Card>
    })}</section>}
  </>
  return <><header><div className="wrap row"><span className="logo"><Layers3/></span><b>Mod Butler <small>{__APP_VERSION__}</small></b><span className="game">Cyberpunk 2077</span><span className="local"><ShieldCheck/>Somente local</span></div></header>
    <main className="wrap">
      <Tabs value={tab} onValueChange={v=>{setTab(String(v));search('')}}>
        <div className="bar"><h1>Biblioteca de mods</h1><TabsList aria-label="Operação"><TabsTab value="install">Instalar</TabsTab><TabsTab value="remove">Desinstalar</TabsTab></TabsList></div>
        <Card className="folders">
          {(['folder','game'] as const).map(k=><div key={k} className="path">
            <label htmlFor={k}>{k==='folder'?<FileArchive/>:<Gamepad2/>}{k==='folder'?'ZIPs dos mods':'Cyberpunk 2077'}</label>
            <Input id={k} disabled={!!busy} placeholder="Cole o caminho da pasta" value={paths[k]} onChange={e=>edit({...paths,[k]:e.target.value})} onKeyDown={e=>{if(e.key==='Enter'&&paths.folder)run('Lendo ZIPs…',()=>read(paths))}}/>
            <Button variant="outline" aria-label={k==="folder"?"Escolher pasta dos mods":"Escolher pasta do jogo"} disabled={!!busy} onClick={()=>browse(k)}><FolderOpen/>Escolher pasta</Button>
          </div>)}
          <div className="row verify"><span>{scan?'Última leitura às '+time:'Aguardando leitura'}</span><Button variant="ghost" disabled={!paths.folder||!!busy} onClick={()=>run('Lendo ZIPs…',()=>read(paths))}><RefreshCw/>{scan?'Verificar novamente':'Ler ZIPs'}</Button></div>
        </Card>
        <div aria-live="polite">{status&&<div className="alert"><TriangleAlert/>{status}</div>}
        {install&&output&&<div className="success">ZIP pronto em {output}. Extraia manualmente, pule os arquivos existentes e clique em Verificar novamente.</div>}</div>
        <TabsPanel value="install">{panel}</TabsPanel><TabsPanel value="remove">{panel}</TabsPanel>
      </Tabs>
    </main>
    <footer><div className="wrap bar">{install?<><div aria-live="polite"><strong>{selection.length} {selection.length===1?'mod selecionado':'mods selecionados'}{hidden?' · '+hidden+' fora do filtro':''}{plan?.count?' · '+plan.count+(plan.count===1?' arquivo':' arquivos'):''}</strong>
      <p>{!paths.game?'Escolha a pasta do jogo para gerar o ZIP.':mods.some(m=>selection.includes(m.name)&&!m.known)?'Verificação incompleta. Confira os requisitos não informados.':'O ZIP será salvo junto aos mods. A extração é manual.'}</p></div>
      <div className="row">{!!selection.length&&<Button disabled={!!busy} variant="ghost" onClick={()=>change([])}>Limpar seleção</Button>}<Button disabled={!!busy||!paths.game||!plan?.count} onClick={generate}><FileArchive/>Gerar ZIP</Button></div></>:<strong>Somente consulta · Nenhum arquivo será removido</strong>}</div></footer>
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
