@echo off
setlocal
pushd "%~dp0" || exit /b 1

set "TERRA_OPEN_BROWSER=1"
if /I "%~1"=="--no-browser" set "TERRA_OPEN_BROWSER=0"

powershell.exe -NoLogo -NoProfile -Command ^
  "$ErrorActionPreference = 'Stop';" ^
  "$url = 'http://127.0.0.1:8765/';" ^
  "function Get-TerraHealth { try { Invoke-RestMethod -Uri ($url + 'api/v1/health') -TimeoutSec 2 } catch { $null } };" ^
  "try {" ^
  "  $health = Get-TerraHealth;" ^
  "  if ($null -eq $health) {" ^
  "    $python = Join-Path (Get-Location).Path '.venv\Scripts\python.exe';" ^
  "    if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Python environment is missing. Follow the setup in README.md.' };" ^
  "    if (!(Test-Path -LiteralPath 'apps\web\dist\index.html' -PathType Leaf)) { throw 'The web app is missing. Run npm run --prefix apps/web build.' };" ^
  "    if (!(Get-ChildItem -Path 'local-data\active*.json' -File -ErrorAction SilentlyContinue)) { throw 'Prepared data is missing. Run terra asset fetch and terra product build.' };" ^
  "    $logs = Join-Path (Get-Location).Path '.scratch';" ^
  "    New-Item -ItemType Directory -Path $logs -Force | Out-Null;" ^
  "    $stderr = Join-Path $logs 'launcher-server.err';" ^
  "    $server = Start-Process -FilePath $python -ArgumentList '-m','terradynamics','serve' -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logs 'launcher-server.log') -RedirectStandardError $stderr -PassThru;" ^
  "    for ($i = 0; $i -lt 40; $i++) {" ^
  "      $health = Get-TerraHealth; if ($null -ne $health) { break };" ^
  "      if ($server.HasExited) { throw ('The server exited. See ' + $stderr) }; Start-Sleep -Milliseconds 250;" ^
  "    };" ^
  "    if ($null -eq $health) { throw ('Server startup timed out. See ' + $stderr) };" ^
  "  };" ^
  "  if ($health.ready -ne $true -or $health.revision -notmatch '^[0-9a-f]{64}$') { throw 'TerraDynamics has no ready product on port 8765. Check the prepared data and restart the server.' };" ^
  "  if ($env:TERRA_OPEN_BROWSER -eq '1') { Start-Process $url };" ^
  "  Write-Host ('TerraDynamics is ready at ' + $url);" ^
  "} catch { Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 };"

set "TERRA_STATUS=%ERRORLEVEL%"
popd
if not "%TERRA_STATUS%"=="0" if "%TERRA_OPEN_BROWSER%"=="1" pause
exit /b %TERRA_STATUS%
