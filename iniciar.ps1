param([switch]$Build)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $python = Resolve-Path ../../../assets/shared/python/3.13/python.exe
    if ($Build -or !(Test-Path dist/index.html)) {
        $node = Resolve-Path ../../../assets/shared/nodejs/24
        $oldPath = $env:Path
        try {
            $env:Path = "$node;$oldPath"
            & $python -I -B harness/coss.py
            if ($LASTEXITCODE) { throw "Falha ao importar a coss ui" }
            if (!(Test-Path node_modules/.bin/vite.cmd)) {
                npm.cmd ci --ignore-scripts --no-fund --no-audit
                if ($LASTEXITCODE) { throw "Falha ao instalar dependências" }
            }
            npm.cmd run build
            if ($LASTEXITCODE) { throw "Falha no build" }
        } finally { $env:Path = $oldPath }
    }
    & $python -I -B src/gui.py
} finally { Pop-Location }
