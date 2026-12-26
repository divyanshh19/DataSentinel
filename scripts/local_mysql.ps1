$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$bin = 'C:\Program Files\MySQL\MySQL Server 8.0\bin'
$folder = Join-Path $PWD '.local\mysql'
if (!(Test-Path "$folder\mysql")) {
    New-Item .local -ItemType Directory -Force | Out-Null
    & "$bin\mysqld.exe" --no-defaults --initialize-insecure --datadir="$folder"
    if ($LASTEXITCODE) { throw 'Initialization failed' }
}
$config = Get-Content .env -Raw | ConvertFrom-StringData
if (Get-NetTCPConnection -State Listen -LocalPort 33306 -ErrorAction SilentlyContinue) { throw 'Port 33306 is already in use' }
$init = Join-Path $PWD '.local\bootstrap.sql'
if (!(Test-Path '.local\initialized')) {
    $sql = "ALTER USER 'root'@'localhost' IDENTIFIED BY '$($config.MYSQL_ROOT_PASSWORD)';"
    foreach ($key in 'APP','DATA') {
        $name = 'sentinel_' + $key.ToLower()
        $password = $config[$key + '_PASSWORD']
        $sql += [Environment]::NewLine + "CREATE DATABASE IF NOT EXISTS $name;"
        $sql += [Environment]::NewLine + "CREATE USER IF NOT EXISTS '$name'@'127.0.0.1' IDENTIFIED BY '$password';"
        $sql += [Environment]::NewLine + "ALTER USER '$name'@'127.0.0.1' IDENTIFIED BY '$password';"
        $sql += [Environment]::NewLine + "GRANT ALL ON $name.* TO '$name'@'127.0.0.1';"
    }
    Set-Content $init -Value $sql -Encoding Ascii
    $argsInit = "--init-file=""$init"""
} else { $argsInit = '--skip-log-bin' }
$server = Start-Process "$bin\mysqld.exe" -ArgumentList @('--no-defaults', "--datadir=""$folder""", '--bind-address=127.0.0.1','--port=33306','--mysqlx=OFF','--skip-name-resolve',$argsInit) -WindowStyle Hidden -PassThru
$env:MYSQL_PWD = $config.DATA_PASSWORD
$ErrorActionPreference = 'Continue'
foreach ($attempt in 1..25) {
    Start-Sleep -Seconds 1
    if ($server.HasExited) { throw 'MySQL stopped. Inspect .local/mysql/*.err' }
    & "$bin\mysql.exe" --no-defaults --host=127.0.0.1 --port=33306 --user=sentinel_data sentinel_data -e 'SELECT VERSION()' 2>$null
    if (!$LASTEXITCODE) {
        Set-Content '.local\initialized' $server.Id
        if (Test-Path $init) { Clear-Content -LiteralPath $init }
        exit 0
    }
}
throw 'MySQL did not become ready'
