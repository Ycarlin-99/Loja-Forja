# ============================================================
#  Loja Forja - inicia todo o ambiente de desenvolvimento
#  Abre 3 janelas (MySQL, Backend Django, Frontend React)
#  Uso: clique com o botao direito > "Executar com PowerShell"
#       ou rode no terminal:  .\iniciar-loja.ps1
# ============================================================

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

$mysqld  = "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe"
$myIni   = "C:\ProgramData\MySQL\MySQL Server 8.4\my.ini"

Write-Host "=== Loja Forja - iniciando ambiente ===" -ForegroundColor Cyan

# 1) MySQL (so inicia se a porta 3306 nao estiver em uso)
$mysqlUp = Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue
if ($mysqlUp) {
    Write-Host "[MySQL]    ja esta rodando na porta 3306." -ForegroundColor Green
} else {
    Write-Host "[MySQL]    iniciando..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList @(
        "-NoExit", "-Command",
        "`$host.UI.RawUI.WindowTitle='MySQL'; & '$mysqld' --defaults-file='$myIni' --console"
    )
    Write-Host "[MySQL]    aguardando o banco ficar pronto..." -ForegroundColor Yellow
    do { Start-Sleep -Seconds 1 } until (Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue)
    Write-Host "[MySQL]    pronto." -ForegroundColor Green
}

# 2) Backend Django (porta 8000)
Write-Host "[Backend]   iniciando Django em http://localhost:8000 ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "`$host.UI.RawUI.WindowTitle='Backend Django'; Set-Location '$root\backend'; .\venv\Scripts\Activate.ps1; python manage.py runserver"
)

# 3) Frontend React + Vite (porta 5173)
Write-Host "[Frontend]  iniciando React em http://localhost:5173 ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "`$host.UI.RawUI.WindowTitle='Frontend React'; Set-Location '$root\frontend'; npm run dev"
)

# 4) Abre a loja no navegador
Start-Sleep -Seconds 5
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "Tudo iniciado! Tres janelas foram abertas (MySQL, Backend, Frontend)." -ForegroundColor Cyan
Write-Host "  Loja:   http://localhost:5173" -ForegroundColor White
Write-Host "  API:    http://localhost:8000/api/" -ForegroundColor White
Write-Host "  Admin:  http://localhost:8000/admin/" -ForegroundColor White
Write-Host "Para parar, feche as tres janelas." -ForegroundColor White
