[CmdletBinding(DefaultParameterSetName='Sync')]
param(
    [Parameter(ParameterSetName='Sync')]
    [ValidateSet('global', 'project', 'both', 'projeto', 'ambos')]
    [Alias('Destino')][string]$Target = 'both',
    [Parameter(ParameterSetName='Sync')][Alias('Aplicar')][switch]$Apply,
    [ValidateNotNullOrEmpty()][string]$Rule,
    [Parameter(ParameterSetName='List', Mandatory)][switch]$List
)
$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
$alvos = [ordered]@{
    global = Join-Path $base 'AGENTS.md'
    project = Join-Path (Split-Path $PSScriptRoot -Parent) 'AGENTS.md'
}
$plano = Get-Content (Join-Path $PSScriptRoot 'plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($plano.rules -isnot [array]) { throw "plan.json deve conter a lista rules." }
$ids = @{}
$regras = foreach ($regra in $plano.rules) {
    if ($regra.id -cnotmatch '^[a-z0-9-]+$' -or $ids.ContainsKey($regra.id)) { throw 'ID invalido ou repetido.' }
    $ids[$regra.id] = $true
    if ($Rule -and $regra.id -ne $Rule) { continue }
    if ($regra.global -isnot [bool] -or $regra.project -isnot [bool]) { throw "Selecao invalida para $($regra.id)." }
    if ($List) { $regra; continue }
    $texto = [IO.File]::ReadAllText((Join-Path $PSScriptRoot $regra.file), $utf8).TrimEnd()
    if (!$texto -or $texto.Contains('<!-- codex-rule:') -or $texto.Contains('<!-- regra-codex:')) { throw "Conteudo invalido em $($regra.file)." }
    $regra | Add-Member -NotePropertyName texto -NotePropertyValue $texto -PassThru
}
if ($Rule -and !$ids.ContainsKey($Rule)) { throw "Regra desconhecida: $Rule. Consulte os IDs em plan.json." }
$legado = '9E4531406CD7FDC4EFA6187E44163C6898533CB16850B9043BD2035CBCAA5E95'
if ($List) {
    $publicadas = @{}
    foreach ($nome in $alvos.Keys) {
        $path = $alvos[$nome]
        $publicadas[$nome] = @{}
        if (!(Test-Path -LiteralPath $path)) { continue }
        $conteudo = [IO.File]::ReadAllText($path, $utf8)
        $blocos = [regex]::Matches($conteudo, '(?ms)^<!-- (codex-rule|regra-codex):([a-z0-9-]+) -->\r?$.*?^<!-- \1:/\2 -->\r?$')
        foreach ($bloco in $blocos) {
            $id = $bloco.Groups[2].Value
            if ($id -eq 'janela-de-contexto' -and $bloco.Groups[1].Value -eq 'regra-codex') { $id = 'context-window' }
            $publicadas[$nome][$id] = $true
        }
        if ((Get-FileHash -LiteralPath $path).Hash -eq $legado) { $publicadas[$nome]['context-window'] = $true }
    }
    foreach ($r in $regras) {
        [pscustomobject]@{
            ID = $r.id
            Global = $publicadas.global.ContainsKey($r.id)
            Project = $publicadas.project.ContainsKey($r.id)
            PlannedGlobal = $r.global
            PlannedProject = $r.project
        }
    }
    return
}
$destinoSelecionado = switch ($Target) { 'projeto' { 'project' } 'ambos' { 'both' } default { $Target } }
foreach ($nome in $alvos.Keys) {
    if ($destinoSelecionado -ne 'both' -and $destinoSelecionado -ne $nome) { continue }
    $path = $alvos[$nome]
    $existe = Test-Path -LiteralPath $path
    $antes = if ($existe) { [IO.File]::ReadAllText($path, $utf8) } else { '' }
    $depois = $antes
    if ($existe -and $regras.id -contains 'context-window') {
        if ((Get-FileHash -LiteralPath $path).Hash -eq $legado) {
            $depois = ''
        } else {
            $depois = $depois.Replace('<!-- regra-codex:janela-de-contexto -->', '<!-- regra-codex:context-window -->')
            $depois = $depois.Replace('<!-- regra-codex:/janela-de-contexto -->', '<!-- regra-codex:/context-window -->')
        }
    }
    Write-Output "[$nome] $path"
    foreach ($r in $regras) {
        $inicio = "<!-- codex-rule:$($r.id) -->"
        $fim = "<!-- codex-rule:/$($r.id) -->"
        $depois = $depois.Replace("<!-- regra-codex:$($r.id) -->", $inicio)
        $depois = $depois.Replace("<!-- regra-codex:/$($r.id) -->", $fim)
        $i = $depois.IndexOf($inicio)
        $j = $depois.IndexOf($fim)
        if (($i -ge 0) -ne ($j -ge 0) -or $j -lt $i -or $depois.LastIndexOf($inicio) -ne $i -or $depois.LastIndexOf($fim) -ne $j) {
            throw "Marcadores invalidos para $($r.id) em $path"
        }
        $bloco = ''
        if ($r.$nome) { $bloco = "$inicio`n$($r.texto)`n$fim" }
        if ($i -ge 0) {
            $depois = $depois.Remove($i, $j + $fim.Length - $i).Insert($i, $bloco)
        } elseif ($bloco) {
            if ($depois.Length -gt 0) { $depois += "`n" }
            $depois += "$bloco`n"
        }
        if ($r.$nome) { Write-Output "  ativa: $($r.id)" } else { Write-Output "  desativada: $($r.id)" }
    }
    if ($antes -ceq $depois) { Write-Output '  Sem alteracoes.'; continue }
    if (!$Apply) {
        Write-Output "  Previa do arquivo resultante:`n$depois"
        continue
    }
    $temp = "$path.$([guid]::NewGuid()).tmp"
    try {
        [IO.File]::WriteAllText($temp, $depois, $utf8)
        if ($existe) {
            $backup = "$path.bak"
            if ($nome -eq "project") {
                $dir = [IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot "backups"))
                $backup = Join-Path $dir.FullName "AGENTS.md.bak"
            }
            [IO.File]::Replace($temp, $path, $backup)
        }
        else { [IO.File]::Move($temp, $path) }
    } finally { if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) } }
    Write-Output '  Aplicado.'
}
