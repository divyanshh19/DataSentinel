$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
foreach ($part in 'web','gateway','data') {
 $file = ".local\$part.pid"
 if (!(Test-Path $file)) {continue}
 $processId=[int](Get-Content $file)
 $item=Get-CimInstance Win32_Process -Filter "ProcessId=$processId"
 if ($item -and $item.CommandLine -match 'vite/bin/vite.js|dist/server.js|uvicorn app.api.main:app') {
    Stop-Process -Id $processId
 }
}
Write-Output 'Application processes stopped. The isolated MySQL instance stays available.'
