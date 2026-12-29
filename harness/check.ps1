param([switch]$CheckWrite)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Push-Location $root
try {
    $constitution = Get-Content CONSTITUTION.md -Raw
    $section = [regex]::Match($constitution, '(?ms)^## Estrutura obrigatória\r?\n(.*?)^## ')
    $paths = [regex]::Matches($section.Groups[1].Value, '(?m)^- `([^`]+)` ')
    if (!$paths.Count) { throw 'Lista constitucional ausente' }
    $allowed = @('.git') + @($paths | ForEach-Object { $_.Groups[1].Value.Split('/')[0] })
    $unexpected = @(Get-ChildItem -LiteralPath $root -Force | Where-Object { $_.Name -cnotin $allowed })
    if ($unexpected.Count) {
        throw "Itens fora da estrutura na raiz: $($unexpected.Name -join ', '). Consulte CONSTITUTION.md."
    }
    foreach ($entry in $paths) {
        $path = $entry.Groups[1].Value
        $type = if ($path.EndsWith('/')) { 'Container' } else { 'Leaf' }
        if (!(Test-Path -LiteralPath $path -PathType $type)) { throw "Ausente: $path" }
    }
    if ($CheckWrite) {
        $targets = @('AGENTS.md','CONSTITUTION.md','CHANGELOG.md','README.md','modbutler.cmd',
                     'maintenance/plan.json','maintenance/sync-rules.ps1')
        $targets += (Get-ChildItem maintenance/rules,harness -File).FullName
        $failed = foreach ($target in $targets) {
            try {
                $file = Get-Item -LiteralPath $target
                if ($file.LinkType) { throw 'Link inesperado' }
                $handle = [IO.File]::Open($file.FullName, 'Open', 'Write', 'ReadWrite')
                $handle.Dispose()
                Write-Host "Editável: $target"
            } catch {
                "$target - $($_.Exception.Message)"
            }
        }
        if ($failed) { throw ($failed -join [Environment]::NewLine) }
    }
    $versions = @(Get-Content CHANGELOG.md | Where-Object { $_ -cmatch '^## ' })
    if (!$versions) { throw 'Histórico de versões vazio' }
    $previous = 1000
    foreach ($entry in $versions) {
        if ($entry -cnotmatch '^## v([0-9]{3}) — ([0-9]{4}-[0-9]{2}-[0-9]{2})$') { throw "Título inválido: $entry" }
        [void][datetime]::ParseExact($Matches[2], 'yyyy-MM-dd', $null)
        if ([int]$Matches[1] -ge $previous) { throw "Versão repetida ou fora de ordem: $entry" }
        $previous = [int]$Matches[1]
    }
    $plan = Get-Content maintenance/plan.json -Raw | ConvertFrom-Json
    $blocks = foreach ($rule in $plan.rules) {
        $id = $rule.id
        if ($rule.global -or !$rule.project -or $rule.file -cne "rules/$id.md" -or $id -cnotmatch '^[a-z0-9-]+$') { throw "Plano inválido: $id" }
        $source = (Get-Content "maintenance/$($rule.file)" -Raw).TrimEnd()
        "<!-- codex-rule:$id -->`n$source`n<!-- codex-rule:/$id -->"
    }
    foreach ($file in Get-ChildItem maintenance/rules -Filter *.md) {
        if ($file.BaseName -cnotin $plan.rules.id) { throw "Regra sem cadastro: $file" }
    }
    $actual = Get-Content AGENTS.md -Raw
    if (!$blocks -or $actual.TrimEnd().ReplaceLineEndings() -cne ($blocks -join "`n`n").ReplaceLineEndings()) { throw 'AGENTS.md fora de sincronia' }
    ./maintenance/sync-rules.ps1 -Target project
    "OK: $($paths.Count) caminhos e $(@($blocks).Count) regras."
} finally { Pop-Location }
