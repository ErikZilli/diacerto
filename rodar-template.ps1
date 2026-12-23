<#
.SYNOPSIS
  Abre o template do Diacerto no navegador, com dados fictícios. Um comando só.
.DESCRIPTION
  Na primeira vez instala o que faltar, cria os bancos e os dados de exemplo.
  Os bancos são SQLite, na pasta .demo-template. Com -Postgres, PostgreSQL, na .demo-template-postgres.
  Nas outras, abre com o que já estava lá. A senha do admin é nova a cada vez e aparece aqui.
  Ctrl+C encerra tudo. Nada sai para a internet: os e-mails são simulados.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File rodar-template.ps1
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File rodar-template.ps1 -Postgres  # PostgreSQL embutido, para várias pessoas gravando juntas
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File rodar-template.ps1 -Novo      # apaga a demonstração e começa outra
#>
param(
  [switch]$Novo,
  [switch]$Postgres,
  [switch]$SemNavegador,
  [int]$Porta = 5190,
  [int]$PortaDoServidor = 8030
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$raiz = $PSScriptRoot
$backend = Join-Path $raiz 'backend'
$frontend = Join-Path $raiz 'frontend'
# cada banco tem a sua pasta: as duas demonstrações podem ficar abertas juntas
$pasta = Join-Path $raiz $(if ($Postgres) { '.demo-template-postgres' } else { '.demo-template' })
$python = Join-Path $backend '.venv\Scripts\python.exe'
$vite = Join-Path $frontend 'node_modules\vite\bin\vite.js'

function Test-Porta([int]$numero) {
  foreach ($endereco in [Net.IPAddress]::Loopback, [Net.IPAddress]::IPv6Loopback) {
    $escuta = New-Object Net.Sockets.TcpListener $endereco, $numero
    $escuta.ExclusiveAddressUse = $true
    try { $escuta.Start() } catch { return $false } finally { $escuta.Stop() }
  }
  return $true
}
function Get-PortaLivre([int]$desde) {
  for ($n = $desde; $n -lt $desde + 50; $n++) { if (Test-Porta $n) { return $n } }
  throw "Nenhuma porta livre entre $desde e $($desde + 49)."
}
function Invoke-Passo([string]$texto, [scriptblock]$passo) {
  Write-Host "- $texto"
  & $passo
  if ($LASTEXITCODE -ne 0) { throw "Não deu certo: $texto" }
}
function Wait-Servidor([string]$url, $processo, [string]$log) {
  for ($i = 0; $i -lt 120; $i++) {
    if ($processo.HasExited) { break }
    try { Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 2 | Out-Null; return } catch { Start-Sleep -Milliseconds 250 }
  }
  if (Test-Path $log) { Get-Content $log -Tail 20 -Encoding UTF8 | Write-Host }
  throw "$url não respondeu. O registro completo está em $log"
}

# o que a demonstração cria: -Novo só apaga isto
$criados = 'postgres-senha.txt', 'permission.db', 'communication.db', 'log.db', 'permission.db-wal', 'permission.db-shm',
  'communication.db-wal', 'communication.db-shm', 'log.db-wal', 'log.db-shm', 'seed.txt', 'erros.log', 'emails', 'files', 'tmp',
  'anexos', 'saida', 'web', 'cache', 'postgres', 'postgres.log',
  'servidor.log', 'servidor-saida.log', 'tela.log', 'tela-saida.log'

function Get-Trava {
  try { return [IO.File]::Open((Join-Path $pasta 'aberta.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
  catch { throw 'A demonstração já está aberta em outra janela. Encerre lá com Ctrl+C e rode de novo.' }
}

function Stop-Postgres { # só o da pasta desta demonstração
  Push-Location $backend
  try { & $python -m demonstracao --parar $pasta } finally { Pop-Location }
}

$trava = $null
$processos = @()
try {
  New-Item -ItemType Directory -Force $pasta | Out-Null
  $trava = Get-Trava # uma demonstração por vez na pasta, e ninguém apaga uma aberta
  if (-not (Test-Path $python)) {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw 'Falta o Python 3.12: https://www.python.org/downloads/' }
    Invoke-Passo 'Criando o ambiente do Python (só na primeira vez)' { & py -3.12 -m venv (Join-Path $backend '.venv') }
    Invoke-Passo 'Instalando as dependências do Python' { & $python -m pip install -q -e $backend }
  }
  $env:PYTHONUTF8 = '1'
  $env:DIACERTO_DEMO_BANCO = if ($Postgres) { 'postgres' } else { 'sqlite' }
  if ($Postgres) {
    & $python -c "import importlib.util, sys; sys.exit(importlib.util.find_spec('pgserver') is None)"
    if ($LASTEXITCODE -ne 0) {
      Invoke-Passo 'Instalando o PostgreSQL embutido (só na primeira vez)' { & $python -m pip install -q -e "$backend[demo]" }
    }
    Stop-Postgres # continua ligado se a janela da outra vez foi fechada no X
  }
  if ($Novo) {
    foreach ($item in Get-ChildItem $pasta -Force | Where-Object { $_.Name -in $criados }) {
      Remove-Item $item.FullName -Recurse -Force -Confirm:$false
    }
  }
  if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw 'Falta o Node.js: https://nodejs.org/' }
  if (-not (Test-Path $vite)) {
    Invoke-Passo 'Instalando as dependências da tela (só na primeira vez)' { & npm.cmd --prefix $frontend ci --no-fund --no-audit }
  }

  $servidor = Get-PortaLivre $PortaDoServidor
  $tela = Get-PortaLivre $Porta
  $url = "http://localhost:$tela"
  $env:DIACERTO_DEMO_PASTA = $pasta
  $env:DIACERTO_DEMO_URL = $url
  $env:NUCLEO_CACHE_DO_VITE = Join-Path $pasta 'cache' # não disputa com um Vite de desenvolvimento aberto
  $env:NUCLEO_BACKEND = "http://127.0.0.1:$servidor"

  Push-Location $frontend
  try { Invoke-Passo 'Montando a tela' { & node $vite build --outDir (Join-Path $pasta 'web') --emptyOutDir --logLevel warn } }
  finally { Pop-Location }
  Push-Location $backend
  try { Invoke-Passo 'Preparando os bancos' { & $python -m demonstracao $pasta } }
  finally { Pop-Location }

  $log = Join-Path $pasta 'servidor.log'
  $processos += $api = Start-Process $python "-m uvicorn demonstracao.servidor:app --port $servidor --no-proxy-headers --log-level warning" `
    -WorkingDirectory $backend -NoNewWindow -PassThru -RedirectStandardError $log -RedirectStandardOutput (Join-Path $pasta 'servidor-saida.log')
  Wait-Servidor "http://127.0.0.1:$servidor/engine/shell" $api $log
  $log = Join-Path $pasta 'tela.log'
  $processos += $web = Start-Process node "`"$vite`" preview --outDir `"$(Join-Path $pasta 'web')`" --port $tela --strictPort" `
    -WorkingDirectory $frontend -NoNewWindow -PassThru -RedirectStandardError $log -RedirectStandardOutput (Join-Path $pasta 'tela-saida.log')
  Wait-Servidor "http://127.0.0.1:$tela" $web $log # localhost tenta o IPv6 antes, e a recusa demora 2 segundos

  Write-Host ''
  Write-Host "  Aberto em $url" -ForegroundColor Green
  Write-Host '  Entre com a senha acima. Ctrl+C encerra.'
  if (-not $SemNavegador) { Start-Process $url }
  while (-not ($api.HasExited -or $web.HasExited)) { Start-Sleep -Milliseconds 500 }
  throw "O servidor parou. Veja os registros em $pasta"
}
catch {
  Write-Host "`n  Erro: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
finally {
  foreach ($processo in $processos) {
    # o python do .venv abre outro python: /T encerra os dois
    if (-not $processo.HasExited) { & taskkill.exe /PID $processo.Id /T /F 2>$null | Out-Null }
  }
  # sem a trava, a demonstração aberta é de outra janela: nada dela se desliga daqui
  if ($trava) {
    if ($Postgres -and (Test-Path $python)) { Stop-Postgres }
    $trava.Dispose()
  }
}
