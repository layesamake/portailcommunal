#!/usr/bin/env bash
set -euo pipefail
umask 077
base=/opt/kafountine-admin
src=$base/source/municipal-backoffice
backup=$base/backups/users-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$backup"
docker compose -p kafountine-admin exec -T db pg_dump -U municipal municipal | gzip > "$backup/database.sql.gz"
tar -czf "$backup/source.tar.gz" -C "$base/source" municipal-backoffice
tar -xzf /tmp/kafountine-users-package.tar.gz -C /tmp
cp -a /tmp/municipal-backoffice/. "$src/"
cd "$src"
dc() { docker compose -p kafountine-admin "$@"; }
dc config --quiet
dc build app
dc run --rm app python manage.py check
dc run --rm app python manage.py makemigrations --check --dry-run
dc run --rm app python manage.py test \
  portal.tests.MunicipalSecurityTests.test_admin_requires_otp \
  portal.tests.MunicipalSecurityTests.test_user_management_scopes_agents_and_roles
dc run --rm app python manage.py migrate --noinput
dc up -d app
dc exec -T app python manage.py check
echo USERS_UPDATE_COMPLETE
