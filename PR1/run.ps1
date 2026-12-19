$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$env:COMPOSE_PROJECT_NAME="mayak1_"+[guid]::NewGuid().ToString("N").Substring(0,8)
$env:COMPOSE_PROGRESS="quiet"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
function Invoke-Lab {
    docker compose @args
    if ($LASTEXITCODE) {throw "Failed: $args"}
}
try {

    $ErrorActionPreference="Continue"
    docker image inspect mayak-lab1:local 2>$null | Out-Null
    $ErrorActionPreference="Stop"
    if ($LASTEXITCODE) {Invoke-Lab build app}

    Invoke-Lab up -d files
    Invoke-Lab cp ./app/. files:/lab/app
    Invoke-Lab exec -T files mkdir -p /lab/logs

    Invoke-Lab run --rm app python certs.py
    Invoke-Lab up -d --wait rabbitmq
    Invoke-Lab run --rm app python lab.py init
    Invoke-Lab restart rabbitmq
    Invoke-Lab up -d --wait rabbitmq
    Invoke-Lab run --rm app python lab.py test
    Invoke-Lab run --rm app python lab.py rpc
    Invoke-Lab run --rm app python lab.py batch
    Invoke-Lab run --rm app python lab.py trial
    Invoke-Lab run --rm app python lab.py access

    Invoke-Lab cp files:/lab/logs/. ./logs/
} finally {
    docker compose down -v --remove-orphans
}
