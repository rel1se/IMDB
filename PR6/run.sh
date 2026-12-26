#!/bin/sh
set -eu
cd "$(dirname "$0")"
export COMPOSE_PROJECT_NAME="typo6_$$"
trap 'docker compose down -v --remove-orphans --rmi local' EXIT
docker compose up -d --build --wait db
for phase in install create function spaces dump restore verify final; do
    docker compose exec -T db step "$phase"
done
docker compose cp db:/tmp/typo.sql ./typo-dump.sql
