$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$env:COMPOSE_PROJECT_NAME="mayak2_"+[guid]::NewGuid().ToString("N").Substring(0,8)
$env:COMPOSE_PROGRESS="quiet"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
function Invoke-Lab {
    docker compose @args
    if ($LASTEXITCODE) {throw "Failed: $args"}
}
try {

    $ErrorActionPreference="Continue"
    docker image inspect mayak-lab2:local 2>$null | Out-Null
    $ErrorActionPreference="Stop"
    if ($LASTEXITCODE) {Invoke-Lab build app}

    Invoke-Lab up -d files
    Invoke-Lab cp ./app/. files:/lab/app
    Invoke-Lab exec -T files mkdir -p /lab/logs

    Invoke-Lab up -d --wait db bus gate
    Invoke-Lab run --rm app python demo.py start
    Invoke-Lab stop east
    Invoke-Lab run --rm app python demo.py send
    Invoke-Lab run --rm app python demo.py worker
    Invoke-Lab run --rm app python demo.py receive

    Invoke-Lab cp files:/lab/logs/. ./logs/
} finally {
    docker compose down -v --remove-orphans
}
