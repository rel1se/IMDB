$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$env:COMPOSE_PROJECT_NAME="mayak4_"+[guid]::NewGuid().ToString("N").Substring(0,8)
$env:COMPOSE_PROGRESS="quiet"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
function Invoke-Lab {
    docker compose @args
    if ($LASTEXITCODE) {throw "Failed: $args"}
}
try {

    $ErrorActionPreference="Continue"
    docker image inspect mayak-lab4:local 2>$null | Out-Null
    $ErrorActionPreference="Stop"
    if ($LASTEXITCODE) {Invoke-Lab build app}

    Invoke-Lab up -d files
    Invoke-Lab cp ./app/. files:/lab/app
    Invoke-Lab exec -T files mkdir -p /lab/logs
    Invoke-Lab up -d --wait mysql postgres
    Invoke-Lab run --rm app python lab.py seed
    Invoke-Lab run --rm app python lab.py transfer
    Invoke-Lab run --rm app python lab.py time
    Invoke-Lab run --rm app python lab.py invalid
    Invoke-Lab run --rm app python lab.py counter
    Invoke-Lab cp files:/lab/logs/. ./logs/
} finally {
    docker compose down -v --remove-orphans
}
