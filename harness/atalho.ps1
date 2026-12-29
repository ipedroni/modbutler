$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$path = Join-Path $desktop 'Mod Butler.lnk'
$target = (Resolve-Path -LiteralPath (Join-Path $project 'modbutler.cmd')).Path
$icon = (Resolve-Path -LiteralPath (Join-Path $project 'src/frontend/public/modbutler.ico')).Path
if (Test-Path -LiteralPath $path) { throw "Já existe um atalho em $path." }
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($path)
$link.TargetPath = $target
$link.WorkingDirectory = $project
$link.IconLocation = "$icon,0"
$link.Description = 'Abrir o Mod Butler'
$link.Save()
$saved = $shell.CreateShortcut($path)
if ($saved.TargetPath -ne $target -or $saved.IconLocation.Split(',')[0] -ne $icon) {
    throw 'Confira o destino e o ícone do atalho.'
}
Write-Output $path
