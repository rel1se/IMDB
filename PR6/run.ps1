$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$project = 'typo6_' + [guid]::NewGuid().ToString('N').Substring(0,8)
function Invoke-TypoCompose {
    docker compose -p $project @args
    if ($LASTEXITCODE) {throw "Docker Compose failed: $args"}
}
try {
    Invoke-TypoCompose up -d --build --wait db
    foreach ($phase in 'install','create','function','spaces','dump','restore','verify','final') {
        Invoke-TypoCompose exec -T db step $phase
    }
    Invoke-TypoCompose cp db:/tmp/typo.sql ./typo-dump.sql
} finally {
    docker compose -p $project down -v --remove-orphans --rmi local
}
