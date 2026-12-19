$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$env:COMPOSE_PROJECT_NAME="mayak3_"+[guid]::NewGuid().ToString("N").Substring(0,8)
$env:COMPOSE_PROGRESS="quiet"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
function Invoke-Lab {
    docker compose @args
    if ($LASTEXITCODE) {throw "Failed: $args"}
}
try {

    Invoke-Lab up -d files
    foreach($dir in "mysql","sql","pgloader"){Invoke-Lab cp ./$dir files:/lab/}
    Invoke-Lab exec -T files mkdir -p /lab/logs

    Invoke-Lab up -d --wait mysql postgres
    Invoke-Lab exec -T mysql sh -c "mysql -uroot -proot6 < /lab/mysql/init/catalog.sql"
    Invoke-Lab exec -T mysql mysql -uroot -proot6 streaming -t -e "select (select count(*) from users) users,(select count(*) from genres) genres,(select count(*) from films) films,(select count(*) from subscriptions) subs,(select count(*) from plays) plays; select * from subscriptions where id=20; select * from plays where id=480;" | Tee-Object logs/1.txt
    function Invoke-PgFile($file){
        Invoke-Lab exec -T postgres psql -U postgres -d streaming -v ON_ERROR_STOP=1 -q -f /lab/sql/$file.sql
    }
    Invoke-Lab run --rm pgloader pgloader /lab/pgloader/0.load | Tee-Object logs/schema.txt
    Invoke-PgFile check | Tee-Object logs/2.txt
    $ErrorActionPreference="Continue"
    docker compose run --rm pgloader pgloader /lab/pgloader/1.load 2>&1 | Out-File logs/raw.txt -Encoding utf8
    $ErrorActionPreference="Stop"
    $err=Get-Content logs/raw.txt | Select-String '22008|0000-00-00|date/time|subscriptions' | Select-Object -First 5
    $err.Line | Tee-Object logs/3.txt
    Invoke-Lab run --rm pgloader pgloader /lab/pgloader/2.load | Tee-Object logs/load.txt
    Invoke-PgFile final | Tee-Object logs/4.txt
    Invoke-PgFile relations | Tee-Object logs/5.txt
    Invoke-Lab exec -T postgres psql -U content_mgr -d streaming -c "select current_user,title from films where id=42; begin; update films set minutes=110 where id=42; rollback;" | Tee-Object logs/6.txt
    foreach($query in @('SELECT * FROM users','SELECT * FROM raw.users','SELECT * FROM plays','SELECT * FROM subscriptions','INSERT INTO films VALUES (555)')){
        $role=if($query.StartsWith('INSERT')){'observer'}else{'content_mgr'}
        $ErrorActionPreference="Continue"
        $result=docker compose exec -T postgres psql -U $role -d streaming -c $query 2>&1
        $ErrorActionPreference="Stop"
        if("$result" -notmatch 'permission denied'){throw "$result"}
        "$role > $query","$result" | Out-File logs/6.txt -Append
    }

} finally {
    docker compose down -v --remove-orphans
}
