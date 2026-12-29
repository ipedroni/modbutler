param([switch]$Build, [switch]$BuildOnly)
$ErrorActionPreference = "Stop"
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $python = Resolve-Path ../../../assets/shared/python/3.13/python.exe
    if ($BuildOnly -or $Build -or !(Test-Path src/frontend/dist/index.html)) {
        $node = Resolve-Path ../../../assets/shared/nodejs/24
        $oldPath = $env:Path
        try {
            $env:Path = "$node;$oldPath"
            & $python -I -B harness/coss.py
            if ($LASTEXITCODE) { throw "Falha ao importar a coss ui" }
            if (!(Test-Path src/frontend/node_modules/.bin/vite.cmd)) {
                npm.cmd --prefix src/frontend ci --ignore-scripts --no-fund --no-audit
                if ($LASTEXITCODE) { throw "Falha ao instalar dependências" }
            }
            npm.cmd --prefix src/frontend run build
            if ($LASTEXITCODE) { throw "Falha no build" }
        } finally { $env:Path = $oldPath }
    }
    if (!$BuildOnly) { & $python -I -B src/gui.py }
} finally { Pop-Location }
