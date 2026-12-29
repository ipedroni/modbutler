@echo off
setlocal
title Mod Butler
cd /d "%~dp0" || exit /b 1
set "PY=..\..\..\assets\shared\python\3.13\python.exe"
if not exist "%PY%" (
    echo Nao encontrei o Python compartilhado. Mantenha o Mod Butler na pasta original.
    goto erro
)
echo Mod Butler - mantenha esta janela aberta enquanto usa o aplicativo.
echo Para encerrar, feche esta janela.
if not exist "src\frontend\dist\index.html" (
    powershell.exe -NoProfile -File ".\harness\iniciar.ps1"
) else (
    if /i "%~1"=="--no-browser" (
        "%PY%" -I -B src\gui.py --no-browser
    ) else (
        "%PY%" -I -B src\gui.py
    )
)
if not errorlevel 1 exit /b 0
:erro
echo Nao foi possivel iniciar o Mod Butler. Confira a mensagem acima.
pause
exit /b 1
