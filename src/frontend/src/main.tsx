import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Button} from '@coss/ui/components/button'
import {Switch} from '@coss/ui/components/switch'
import {Sun,Moon} from 'lucide-react'
import {Card} from '@coss/ui/components/card'
import {Input} from '@coss/ui/components/input'
import {Spinner} from '@coss/ui/components/spinner'
import {Progress,ProgressLabel,ProgressTrack,ProgressIndicator} from '@coss/ui/components/progress'
import {ScrollArea} from '@coss/ui/components/scroll-area'
import {Dialog,DialogTrigger,DialogPopup,DialogHeader,DialogTitle,DialogDescription} from '@coss/ui/components/dialog'
import {Checkbox} from '@coss/ui/components/checkbox'
import {Tabs,TabsList,TabsTab,TabsPanel} from '@coss/ui/components/tabs'
import {CornerDownRight,Box,FolderOpen,Gamepad2,RefreshCw,Search,PackageOpen,FileArchive,Layers3,ShieldCheck,TriangleAlert} from 'lucide-react'
import '../vendor/styles/globals.css'
import './style.css'

declare const __APP_VERSION__: string

type Nexus={id:string;name:string;url:string;partial:boolean;rows:{name:string;id:string|null;notes:string|null;enforce:boolean}[]}
type Mod = {name:string;update:boolean;notice:"missing"|"offline"|null;nexus:Nexus|null;remote:Record<string,string>;provides:string[];options:Record<string,string[]>;evidence:Record<string,string>;sha:string;version:string|null;deps:Record<string,string>;known:boolean;installed:boolean;changed:boolean;found:number;files:string[];size:number}
type Paths = {folder:string;game:string}
type Undo={id:string;partial:boolean;names:string[]}
type RemovalPreview={token:string;names:string[];blockers:string[];remove:string[];preserve:{path:string;reason:string}[]}
type Scan = {id:string;paths:Paths;gameReady:boolean;warning:string;mods:(Mod&{retired:boolean})[];issues:{name:string;reason:string}[];undo?:Undo}
type Missing={parent:string;dependency:string;version:string;options:string[]}
type Plan = {conflictMessage?:string;missing?:Missing[];conflicts?:Record<string,Record<string,string[]>>;changes?:{path:string;mod:string}[];count:number;warnings:string[];error?:string}
type Reading={stage:'zip'|'check'|'nexus'|'cache';done:number;total:number;name:string}
type Notify=(reading:Reading)=>void

function ReadingProgress({reading}:{reading:Reading}){
  const {stage,done,total,name}=reading
  const zip=stage==='zip'
  const label=zip?'Lendo ZIPs':'Verificando requisitos'
  const source={zip:'Arquivo',check:'Análise local',nexus:'Consulta ao Nexus',cache:'Dados salvos'}
  return <Card className="reading">
    <Progress key={zip?"zip":"check"} value={total?done:null} max={total||1}>
      <div className="bar">
        <ProgressLabel className="row"><Spinner aria-hidden="true"/>{zip?'1':'2'} de 2 · {label}</ProgressLabel>
        <span>{done} de {total}{total?' · '+Math.floor(100*done/total)+'%':''}</span>
      </div>
      <ProgressTrack><ProgressIndicator className="duration-150 motion-reduce:transition-none"/></ProgressTrack>
    </Progress>
    <p>{name?source[stage]+' · '+name:'Etapa concluída'}</p>
  </Card>
}

async function request<T>(action:string,data:object,notify?:Notify):Promise<T>{
  const res=await fetch('/'+action,{method:'POST',headers:{Accept:notify?'application/x-ndjson':'application/json','X-Butler':document.querySelector<HTMLMetaElement>('meta[name=butler]')!.content,'Content-Type':'application/json'},body:JSON.stringify(data)})
  if(!res.ok) throw Error('Reabra o Mod Butler e tente novamente.')
  if(notify&&res.body&&res.headers.get('content-type')?.includes('ndjson')){
    const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
    let pending=''
    while(true){
      const {value,done}=await reader.read()
      if(done)throw Error('Leitura interrompida. Verifique as pastas novamente.')
      const lines=(pending+value).split('\n')
      pending=lines.pop()!
      for(const line of lines){
        const event=JSON.parse(line)
        if(event.error)throw Error(event.error)
        if(event.progress)notify(event.progress)
        if(event.result)return event.result
      }
    }
  }
  const result=await res.json()
  if(result.error) throw Error(result.error)
  return result
}
function NexusPanel({mod,scanId,disabled,apply,notify,saving}:{saving:(pending:boolean)=>void;notify:(reading?:Reading)=>void;mod:Mod;scanId:string;disabled:boolean;apply:(s:Scan)=>void}){
  const info=mod.nexus
  const missing=mod.notice==='missing'
  const offline=mod.notice==='offline'
  const [editing,edit]=useState(missing)
  const [url,setUrl]=useState('')
  const [waiting,wait]=useState(false)
  const [message,setMessage]=useState('')
  async function save(){
    saving(true);wait(true);setMessage('')
    try{
      apply(await request<Scan>('associate',{id:scanId,name:mod.name,url},notify))
    }catch(e){setMessage((e as Error).message)}
    finally{wait(false);notify();saving(false)}
  }
  return <section className="nexus" aria-label="Nexus Mods">
    {!info&&<strong>{missing?'Mod não identificado · Informar URL':'Nexus indisponível'}</strong>}
    {info&&<div>
      <a href={info.url} rel="noreferrer" target="_blank">{info.name} no Nexus ↗</a>
      {!editing&&<Button variant="ghost" disabled={disabled} onClick={()=>edit(true)}>Trocar página do Nexus</Button>}
    </div>}
    {offline&&<p>Use Verificar novamente para repetir a consulta.</p>}
    {editing&&<>
      <p>{info?"Se a página for de outro mod, cole o link correto. Isso atualiza os requisitos deste ZIP sem alterar seus arquivos.":"Cole o link da página deste mod para consultar os requisitos."}</p>
      <Input aria-label={'URL do Nexus para '+mod.name} placeholder="Cole a URL do mod no Nexus" value={url} disabled={waiting||disabled}
        onChange={e=>{setUrl(e.target.value);setMessage('')}}/>
      <Button variant="outline" disabled={waiting||disabled||!url.trim()} onClick={save}>{waiting?'Consultando…':'Salvar URL'}</Button>
      {info&&<Button variant="ghost" disabled={waiting} onClick={()=>{edit(false);setUrl("");setMessage("")}}>Cancelar</Button>}
      {message&&<p role="alert" className="warn">{message}</p>}
    </>}
  </section>
}
type Folder={children:Map<string,Folder>,files:{name:string;others?:string[]}[],conflict?:boolean}

function FolderContents({folder}:{folder:Folder}){
  return <ul>
    {Array.from(folder.children,([name,child])=><li key={name}>
      <strong><CornerDownRight aria-hidden="true"/>{name}</strong>
      <FolderContents folder={child}/>
    </li>)}
    {folder.files.map(({name,others})=><li key={name} className={others?'file-conflict':''}>
      <span><CornerDownRight aria-hidden="true"/><span title={name}>{name}</span></span>
      {others&&<div role="note" className="alert"><TriangleAlert aria-hidden="true"/>Conflito com {others.join(', ')}. Selecione apenas um dos mods.</div>}
    </li>)}
  </ul>
}

function ModFiles({files,conflicts}:{files:string[];conflicts?:Record<string,string[]>}){
  const root:Folder={children:new Map(),files:[]}
  for(const path of [...files].sort()){
    const parts=path.split('/')
    const filename=parts.pop()!
    const others=conflicts&&Object.hasOwn(conflicts,path)?conflicts[path]:undefined
    let folder=root
    for(const name of parts.length?parts:['Pasta do jogo']){
      if(!folder.children.has(name))folder.children.set(name,{children:new Map(),files:[]})
      folder=folder.children.get(name)!
      if(others)folder.conflict=true
    }
    folder.files.push({name:filename,others})
  }
  return <>
    <h3>Arquivos ({files.length})</h3>
    {Array.from(root.children,([name,folder])=><section className={folder.conflict?'file-group conflict':'file-group'} key={name}>
      <h4><FolderOpen aria-hidden="true"/>{name}</h4>
      <FolderContents folder={folder}/>
    </section>)}
  </>
}

function App(){
  const [dark,setDark]=useState(document.documentElement.classList.contains('dark'))
  const [savingTheme,setSavingTheme]=useState(false)
  async function toggleTheme(next:boolean){
    const theme=next?'dark':'light'
    document.documentElement.classList.toggle('dark',next)
    document.documentElement.classList.toggle('light',!next)
    setDark(next);setSavingTheme(true)
    try{await request('theme',{theme})}
    catch{setError('Não foi possível salvar o tema. A mudança vale só para esta aba.')}
    finally{setSavingTheme(false)}
  }
  const [paths,setPaths]=useState({folder:'',game:''})
  const [scan,setScan]=useState<Scan>()
  const [associating,setAssociating]=useState(false)
  const [reading,notify]=useState<Reading>()
  const [time,setTime]=useState('')
  const [selection,select]=useState<string[]>([])
  const [plan,setPlan]=useState<Plan>()
  const [reviewOpen,setReviewOpen]=useState(false)
  const missing=plan?.missing??[]
  const [busy,setBusy]=useState('Recuperando pastas…')
  const [error,setError]=useState('')
  const [output,setOutput]=useState('')
  const [tab,setTab]=useState('install')
  const [preview,setPreview]=useState<RemovalPreview>()
  const [undoing,setUndoing]=useState(false)
  const [result,setResult]=useState('')
  const [query,search]=useState('')
  const install=tab==='install'
  const mods=scan?.mods??[]
  const review=(scan?.issues??[]).filter(i=>(i.name+" "+i.reason).toLowerCase().includes(query.toLowerCase()))
  const visible=mods.filter(m=>(install||(m.found&&!m.retired))&&[m.name,m.nexus?.name||"",...m.provides,...m.files].some(t=>t.toLowerCase().includes(query.toLowerCase())))
  const hidden=selection.filter(n=>!visible.some(m=>m.name===n)).length
  function change(next:string[]){
    select(next);setPlan(undefined);setError('');setOutput('');setResult('');setPreview(undefined);setUndoing(false)
  }
  function edit(next:typeof paths){
    setPaths(next);setScan(undefined);change([]);search('')
  }
  async function run(message:string,task:()=>Promise<void>){
    setBusy(message);setError('');setOutput('')
    try{await task()}catch(e){setError((e as Error).message)}finally{notify(undefined);setBusy('')}
  }
  async function read(next:typeof paths){
    setScan(undefined);change([])
    const result=await request<Scan>('scan',next,notify)
    setPaths(result.paths);setScan(result);setTime(new Date().toLocaleTimeString('pt-BR'))
  }
  useEffect(()=>{
    run('Recuperando pastas…',async()=>{
      const {paths:saved}=await request<{paths:Paths|null}>('folders',{})
      if(!saved)return
      edit(saved)
      setBusy('Lendo ZIPs e consultando o Nexus…')
      await read(saved)
    })
  },[])
  function forget(){
    run('Esquecendo pastas…',async()=>{
      await request('forget',{})
      edit({folder:'',game:''})
    })
  }
  function browse(key:keyof typeof paths){
    run('Escolha uma pasta no Windows',async()=>{
      const {path}=await request<{path:string}>('choose',{})
      if(path){
        const next={...paths,[key]:path}
        edit(next)
        if(next.folder){setBusy('Lendo ZIPs e consultando o Nexus…');await read(next)}
      }
    })
  }
  useEffect(()=>{
    if(!install||!scan||!selection.length)return
    let active=true
    request<Plan>('plan',{id:scan.id,selection}).then(p=>{if(active)setPlan(p)})
      .catch(e=>{if(active)setPlan({count:0,warnings:[],error:e.message})})
    return ()=>{active=false}
  },[selection,scan,install])
  function reviewRemoval(){
    if(!scan||install||!selection.length)return
    run('Verificando arquivos compartilhados…',async()=>{
      setPreview(await request<RemovalPreview>('preview',{id:scan.id,selection}))
    })
  }
  function confirmRemoval(){
    const token=undoing?scan?.undo?.id:preview?.token
    if(!scan||install||!token||busy)return
    setPreview(undefined);setUndoing(false)
    run(undoing?'Restaurando arquivos…':'Conferindo cópias e retirando arquivos…',async()=>{
      const outcome=await request<{count:number;stopped?:string}>(undoing?'undo':'remove',{id:scan.id,token,confirm:true})
      await read(paths)
      if(outcome.stopped)setError('Operação interrompida. '+(undoing?'Restaurados':'Retirados')+' · '+outcome.count+'. '+outcome.stopped)
      else setResult((undoing?'Arquivos restaurados':'Arquivos retirados')+' · '+outcome.count)
    })
  }
  const blocked=busy||reading||associating?'Aguarde a conclusão da operação.'
    :!scan?.gameReady?'Escolha as pastas e verifique o jogo.'
    :!selection.length?'Selecione pelo menos um mod.'
    :!plan?'Verificando a seleção…'
    :plan.conflictMessage||plan.error||(!plan.count?'Nenhum arquivo disponível.':'')
  function generate(confirmed=false){
    if(blocked||!scan)return
    if(missing.length&&!confirmed){setReviewOpen(true);return}
    setReviewOpen(false)
    run('Conferindo os arquivos e criando o ZIP…',async()=>{
      const result=await request<{output:string}>('generate',{id:scan.id,selection,confirmed:missing}).catch(e=>{
        setPlan({count:0,warnings:[],error:'Verifique novamente as pastas antes de gerar o ZIP.'})
        throw e
      })
      setOutput(result.output)
    })
  }
  const [closed,setClosed]=useState(false)
  useEffect(()=>{
    if(closed)return
    const timer=setInterval(()=>{request("ping",{}).catch(()=>{})},60000)
    return ()=>clearInterval(timer)
  },[closed])
  if(closed)return <main className="wrap"><h1>Mod Butler encerrado</h1><p>Você pode fechar esta aba.</p></main>
  const editable=!busy&&!reading&&!associating
  const status=busy||error||scan?.warning||''
  const panel=busy&&!scan?null:<>
    <div className="bar">
      <h2>{install?'Mods disponíveis':'Mods encontrados'} <small>{visible.length}</small></h2>
      <label className="search"><Search/><Input aria-label="Buscar mods" placeholder="Buscar mod, pasta ou arquivo" value={query} onChange={e=>search(e.target.value.replaceAll('\\','/'))}/></label>
    </div>
    {install&&review.length>0&&<details className="review" open={!visible.length}>
      <summary>Fora da seleção ({review.length}) · Ver motivos</summary>
      <p>O Mod Butler deixou cada ZIP de fora para evitar uma instalação incompleta. Os arquivos originais continuam intactos.</p>
      {review.map(i=><div key={i.name}><strong>{i.name}</strong>{i.reason.includes("\n")?<details><summary>Ver caminhos e motivos</summary><p className="whitespace-pre-line">{i.reason}</p></details>:<p>{i.reason}</p>}</div>)}
    </details>}
    {!install&&scan?.undo&&<div className="bar review">
      <p>{scan.undo.partial?'Operação interrompida. Confira a recuperação de ':'Última retirada · '}{scan.undo.names.join(', ')}</p>
      <Button variant="outline" disabled={!editable} onClick={()=>setUndoing(true)}>Desfazer retirada</Button>
    </div>}
    {!visible.length&&install&&review.length?null:!visible.length?<Card className="empty">
      <div className="mark"><PackageOpen size={34}/></div>
      <h3>{busy||(!scan?'Sua biblioteca de mods':query?'Nenhum resultado':install?'Nenhum ZIP compatível':'Nenhum arquivo encontrado')}</h3>
      <p>{query?'Tente outro nome ou caminho.':!install?'Confira a pasta do jogo e verifique novamente.':!scan?'Escolha a pasta dos ZIPs para ver os mods e conferir as dependências.':'Confira os formatos dos pacotes ou escolha outra pasta.'}</p>
      {!query&&install&&<Button variant="outline" disabled={!!busy||!!reading||associating} onClick={()=>browse('folder')}><FolderOpen/>Escolher pasta dos ZIPs</Button>}
    </Card>:<section className="gridmods">{visible.map(m=>{
      const selected=selection.includes(m.name)
      const conflicts=install&&selected?plan?.conflicts?.[m.name]:undefined
      const displayName=m.nexus?.name||m.provides.join(', ')
      const title=displayName||m.name.split('/').pop()
      const state=m.changed?'Arquivo alterado':m.update?'Versão diferente':m.installed?'Instalado':!scan?.gameReady?'Sem verificação':m.found?'Instalação parcial':'Disponível'
      const native=m.files.some(f=>/\.(dll|exe|asi)$/i.test(f))
      const needs=Object.entries(m.deps).map(([n,v])=>{
        const options=m.options[n]
        const chosen=install&&options.some(k=>selection.includes(k))
        const installed=options.some(k=>mods.some(d=>d.name===k&&d.installed))
        return {n,v,options,installed,satisfied:chosen||installed}
      }).sort((a,b)=>Number(a.satisfied)-Number(b.satisfied))
      const pending=needs.filter(d=>!d.satisfied)
      const manual=m.nexus?.rows.some(row=>!row.enforce)
      const incomplete=!m.known||m.nexus?.partial||m.notice==='offline'||manual
      const summary=pending.length>1?pending.length+' dependências pendentes'
        :pending.length?'Falta '+(m.remote[pending[0].n]||pending[0].n)
        :m.notice==='offline'?'Nexus indisponível':m.notice==='missing'?'Sem link do Nexus'
        :m.nexus?.partial?'Lista incompleta no Nexus':manual?'Requisitos a conferir no Nexus'
        :!m.known?'Dependências desconhecidas':needs.length?'Dependências atendidas':'Sem dependências obrigatórias'
      return <Card key={m.name} className={'mod '+(selected?'selected':'')}>
        <label className="row"><Box/><strong title={m.name}>{title}</strong>{m.version&&<small title={m.version}>v{m.version}</small>}
          <Checkbox aria-label={m.name} checked={selected} disabled={!editable} onCheckedChange={value=>change(value?[...selection,m.name]:selection.filter(n=>n!==m.name))}/></label>
        <p className="state">{state} · {m.files.length} {m.files.length===1?'arquivo':'arquivos'}</p>
        <Dialog>
          <div className="card-actions">
            <span title={summary} className={pending.length||incomplete?'warn':''}>{summary}</span>
            <DialogTrigger render={<Button variant="ghost"/>}>{conflicts?'Ver conflito':pending.length?'Ver pendências':'Detalhes'}</DialogTrigger>
          </div>
          <DialogPopup className="mod-popup" closeProps={{'aria-label':'Fechar'}}>
            <DialogHeader><DialogTitle>{title}</DialogTitle>
              <DialogDescription>{state}{scan?.gameReady&&' · '+m.found+' de '+m.files.length+' no disco'}</DialogDescription>
            </DialogHeader>
        <ScrollArea className="mod-body" role="region" aria-label={"Detalhes de "+m.name}>
        {install&&scan&&<NexusPanel saving={setAssociating} notify={notify} key={scan.id} mod={m} scanId={scan.id} disabled={!!busy||!!reading||associating} apply={next=>{
          change(selection.filter(n=>next.mods.some(d=>d.name===n&&d.sha===mods.find(x=>x.name===n)?.sha)))
          setScan(next);setTime(new Date().toLocaleTimeString("pt-BR"))
        }}/>}
        {install&&m.notice==="offline"&&<p className="warn">{m.nexus?"Nexus indisponível. Usando a última consulta salva.":"Nexus indisponível. Apenas a análise local foi feita."}</p>}
        {install&&m.nexus?.partial&&<p className="warn">A lista pode estar incompleta. Confira a página do mod.</p>}
        {!!m.provides.length&&<p>Fornece <strong>{m.provides.join(', ')}</strong></p>}
        {native&&install&&<div className="alert" role="note">
          <TriangleAlert aria-hidden="true" className="shrink-0"/>
          <div><strong>Confira a origem antes de extrair.</strong><br/>Este mod inclui código que o jogo pode executar.</div>
        </div>}
        {(m.known||needs.length>0)&&<h3>Dependências</h3>}
        {m.known&&!needs.length&&<p>{manual?"Veja os requisitos na página do Nexus.":"Nenhuma dependência obrigatória identificada."}</p>}
        {needs.map(({n,v,options,installed,satisfied})=>{
          return <div className="dep" key={n}>
            <p className={satisfied?'':'warn'}><strong>{m.remote[n]||n}{v==='*'?'':' '+v}</strong> · {installed?'instalado':satisfied?'na seleção':'pendente'}</p>
            {!satisfied&&install&&(!options.length?<p>Adicione o ZIP à pasta e clique em Verificar novamente.</p>:options.map(k=>
              <Button key={k} title={k} variant="outline" disabled={!editable} onClick={()=>change([...selection,k])}>Selecionar {options.length===1?(m.remote[n]||n):k}</Button>))}
          </div>
        })}
        <ModFiles files={m.files} conflicts={conflicts}/>
        </ScrollArea>
          </DialogPopup>
        </Dialog>
      </Card>
    })}</section>}
  </>
  return <><ScrollArea className="library-scroll"><header><div className="wrap row">
    <span className="logo"><Layers3/></span><b>Mod Butler <small>{__APP_VERSION__}</small></b>
    <span className="game">Cyberpunk 2077</span><span className="local"><ShieldCheck/>Servidor local</span>
    <label className="theme-toggle" title={dark?'Usar tema claro':'Usar tema escuro'}>
      <Sun aria-hidden="true"/><Switch aria-label="Tema escuro" checked={dark} disabled={savingTheme} onCheckedChange={toggleTheme}/><Moon aria-hidden="true"/>
    </label>
    <Button className="shutdown" variant="outline" disabled={!!busy||!!reading||associating} onClick={()=>run("Encerrando…",async()=>{await request("close",{});setClosed(true)})}>Encerrar</Button>
  </div></header>
    <main className="wrap">
      <Tabs value={tab} onValueChange={v=>{if(!busy){setTab(String(v));change([]);search('')}}}>
        <div className="bar"><h1>Biblioteca de mods</h1><TabsList aria-label="Operação"><TabsTab value="install">Instalar</TabsTab><TabsTab value="remove">Desinstalar</TabsTab></TabsList></div>
        <Card className="folders">
          <p>O aplicativo lembra as pastas e procura ZIPs também nas subpastas. A consulta ao Nexus usa apenas IDs públicos.</p>
          {(['folder','game'] as const).map(k=><div key={k} className="path">
            <label htmlFor={k}>{k==='folder'?<FileArchive/>:<Gamepad2/>}{k==='folder'?'ZIPs dos mods':'Cyberpunk 2077'}</label>
            <Input id={k} disabled={!!busy||!!reading||associating} placeholder="Cole o caminho da pasta" value={paths[k]} onChange={e=>edit({...paths,[k]:e.target.value})} onKeyDown={e=>{if(e.key==='Enter'&&paths.folder)run('Lendo ZIPs e consultando o Nexus…',()=>read(paths))}}/>
            <Button variant="outline" aria-label={k==="folder"?"Escolher pasta dos mods":"Escolher pasta do jogo"} disabled={!!busy||!!reading||associating} onClick={()=>browse(k)}><FolderOpen/>Escolher pasta</Button>
          </div>)}
          <div className="row verify"><span>{reading?'Leitura em andamento':scan?'Última leitura às '+time:'Aguardando leitura'}</span>
          <div className="folder-actions">
            {(paths.folder||paths.game)&&<Button variant="ghost" disabled={!!busy||!!reading||associating} onClick={forget}>Esquecer pastas</Button>}
            <Button variant="ghost" disabled={!paths.folder||!!busy||!!reading||associating} onClick={()=>run('Lendo ZIPs e consultando o Nexus…',()=>read(paths))}><RefreshCw/>{scan?'Verificar novamente':'Ler ZIPs'}</Button>
          </div></div>
        </Card>
        <div aria-live="polite">{reading?<ReadingProgress reading={reading}/>:busy?<p>{busy}</p>:status&&<div className="alert"><TriangleAlert/>{status}</div>}
        {install&&!!plan?.changes?.length&&<Card className="reading">
          <strong>Atualização · Arquivos que mudam na extração ({plan.changes.length})</strong>
          <p>Confira a versão selecionada. O ZIP pode conter uma versão mais antiga. Faça uma cópia dos arquivos abaixo antes de substituí-los.</p>
          <ul style={{maxHeight:160,overflow:'auto',overflowWrap:'anywhere'}}>{plan.changes.map(c=><li key={c.path}>{c.mod} · {c.path}</li>)}</ul>
        </Card>}
        {install&&output&&<div className="success">ZIP pronto em {output}. {plan?.changes?.length?'Na extração manual, substitua apenas os arquivos listados se não mudaram desde a verificação.':'Na extração manual, pule os arquivos existentes.'} Depois clique em Verificar novamente.</div>}</div>
        <TabsPanel value="install">{panel}</TabsPanel><TabsPanel value="remove">{panel}</TabsPanel>
      </Tabs>
    </main></ScrollArea>
    <Dialog open={!!preview||undoing} onOpenChange={open=>{if(!open){setPreview(undefined);setUndoing(false)}}}>
      <DialogPopup className="mod-popup" closeProps={{'aria-label':'Fechar'}}>
        <DialogHeader>
          <DialogTitle>{undoing?'Desfazer retirada?':'Revisar desinstalação'}</DialogTitle>
          <DialogDescription>{undoing?'Os arquivos existentes serão preservados.':
            'Feche o jogo antes de confirmar. O Mod Butler salva uma cópia de recuperação e mantém as pastas e os ZIPs.'}</DialogDescription>
        </DialogHeader>
        <ScrollArea className="mod-body">
          <strong>{(undoing?scan?.undo?.names:preview?.names)?.join(', ')}</strong>
          <p>{paths.game}</p>
          {preview&&<>
            {preview.blockers.map(reason=><div key={reason} className="alert" role="alert">{reason} Mantenha a dependência ou selecione também o mod que precisa dela.</div>)}
            <h3>Arquivos para retirar ({preview.remove.length})</h3>
            {preview.remove.map(path=><p key={path}>{path}</p>)}
            {!preview.remove.length&&<p>Nenhum arquivo pode ser retirado com segurança.</p>}
            {!!preview.preserve.length&&<h3>Arquivos que ficam ({preview.preserve.length})</h3>}
            {preview.preserve.map(item=><div className="dep" key={item.path}>{item.path}<p>{item.reason}</p></div>)}
          </>}
        </ScrollArea>
        <div className="dependency-actions">
          <Button variant="ghost" onClick={()=>{setPreview(undefined);setUndoing(false)}}>Cancelar</Button>
          <Button disabled={!editable||(!undoing&&(!preview?.remove.length||!!preview.blockers.length))}
            onClick={confirmRemoval}>{undoing?'Restaurar arquivos':'Confirmar retirada'}</Button>
        </div>
      </DialogPopup>
    </Dialog>
    <Dialog open={reviewOpen} onOpenChange={setReviewOpen}>
      <DialogPopup className="mod-popup" closeProps={{'aria-label':'Fechar'}}>
        <DialogHeader>
          <DialogTitle>{blocked?'Revisar seleção':missing.length?'Faltam dependências':'Dependências atendidas'}</DialogTitle>
          <DialogDescription aria-live="polite">{blocked||(missing.length?
            'Sem essas dependências, os mods podem não funcionar. Inclua os pacotes disponíveis ou gere o ZIP mesmo assim.':
            'A seleção já inclui os pacotes necessários ou eles estão instalados.')}</DialogDescription>
        </DialogHeader>
        {!!missing.length&&<ScrollArea className="mod-body">
          {missing.map(({parent,dependency,version,options})=>{
            const mod=mods.find(m=>m.name===parent)
            const label=mod?.remote[dependency]||dependency
            return <div className="dep" key={JSON.stringify([parent,dependency])}>
              <p><strong>{parent}</strong> precisa de <strong>{label}{version==='*'?'':' '+version}</strong>.</p>
              {options.length?options.map(name=><Button key={name} variant="outline" title={name}
                onClick={()=>change([...selection,name])}>Incluir {options.length===1?label:name} no ZIP</Button>):
                <p>Nenhum ZIP compatível na pasta. Adicione o pacote e clique em Verificar novamente.</p>}
            </div>
          })}
        </ScrollArea>}
        <div className="dependency-actions">
          <Button variant="ghost" onClick={()=>setReviewOpen(false)}>Voltar à seleção</Button>
          {!blocked&&<Button variant={missing.length?'outline':'default'} onClick={()=>generate(true)}>
            {missing.length?'Gerar ZIP mesmo assim':'Criar ZIP'}</Button>}
        </div>
      </DialogPopup>
    </Dialog>
    <footer><div className="wrap bar">{install?<><div aria-live="polite"><strong>{selection.length} {selection.length===1?'mod selecionado':'mods selecionados'}{hidden?' · '+hidden+' fora do filtro':''}{plan?.count?' · '+plan.count+(plan.count===1?' arquivo':' arquivos'):''}</strong>
      <p id="zip-hint">{blocked||(missing.length?'Há dependências pendentes. Clique em Gerar ZIP para revisar.':plan?.changes?.length?'Atualização · Confira a lista de arquivos antes de extrair.':plan?.warnings.some(w=>w.includes("sem declaração"))?'Faltam informações sobre dependências. Confira os mods no Nexus.':'O ZIP será salvo junto aos mods. A extração é manual.')}</p></div>
      <div className="row">{!!selection.length&&<Button disabled={!!busy||!!reading||associating} variant="ghost" onClick={()=>change([])}>Limpar seleção</Button>}<Button className="generate" aria-describedby="zip-hint" disabled={!!blocked} onClick={()=>generate()}><FileArchive/>Gerar ZIP</Button></div></>:<>
        <div aria-live="polite"><strong>{busy||error||result||('Seleção · '+selection.length+(hidden?' · '+hidden+' fora do filtro':''))}</strong>
          <p>Confira o que será retirado antes de confirmar.</p></div>
        <div className="row">{!!selection.length&&<Button variant="ghost" disabled={!editable} onClick={()=>change([])}>Limpar seleção</Button>}
          <Button disabled={!editable||!selection.length||!scan?.gameReady} onClick={reviewRemoval}>Revisar retirada</Button></div>
      </>}</div></footer>
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
