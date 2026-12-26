$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:PYTHONPATH="$PWD;$PWD\python-backend"
$env:APP_DATABASE_URL=(Get-Content .env -Raw | ConvertFrom-StringData).APP_DATABASE_URL
$python = "$PWD\.venv\Scripts\python.exe"
if (!(Get-NetTCPConnection -LocalPort 33306 -State Listen -ErrorAction SilentlyContinue)) { & powershell.exe -ExecutionPolicy Bypass -File scripts/local_mysql.ps1 }
if (!(Test-Path .local)) {New-Item -ItemType Directory .local | Out-Null}
Push-Location python-backend
& $python -m alembic upgrade head
if ($LASTEXITCODE) { throw 'Migration failed' }
Pop-Location
Push-Location node-backend
& npm.cmd run migrate
& npm.cmd run seed
& npm.cmd run build
if ($LASTEXITCODE) {throw 'Gateway build failed'}
Pop-Location
function Start-SentinelService($Name,$File,$Options,$Folder,$Port) {
 if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) { Write-Output "$Port is occupied, skipping $Name";return }
 $proc=Start-Process -FilePath $File -ArgumentList $Options -WindowStyle Hidden -WorkingDirectory "$PWD\$Folder" -RedirectStandardOutput "$PWD\.local\$Name.log" -RedirectStandardError "$PWD\.local\$Name.err.log" -PassThru
 Set-Content ".local\$Name.pid" $proc.Id
}
Start-SentinelService 'data' $python '-m uvicorn app.api.main:app --port 8000' 'python-backend' 8000
Start-SentinelService 'gateway' 'node.exe' 'dist/server.js' 'node-backend' 3000
Start-SentinelService 'web' 'node.exe' 'node_modules/vite/bin/vite.js --host 127.0.0.1' 'frontend' 5173
Write-Output 'Open http://127.0.0.1:5173 when startup completes.'
