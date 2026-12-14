#!/bin/sh
# One-command local setup for contributors. Works offline: no Bungie key is needed.
#
#   scripts/dev-setup.sh [--no-site] [--no-fixtures] [--with-workers]   set everything up (safe to re-run)
#   scripts/dev-setup.sh login                                           print admin password and a current 2FA code
#   scripts/dev-setup.sh down                                            stop the stack (data kept)
#   scripts/dev-setup.sh reset                                           stop and wipe database and data (keeps .env)
#
# Needs Docker with Compose v2.24+ and a POSIX shell (Linux, macOS, WSL or Git Bash on Windows).
set -eu
export MSYS_NO_PATHCONV=1  # Git Bash: do not rewrite /data/... arguments

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
if HERE=$(pwd -W 2>/dev/null); then ROOT_NATIVE=$HERE; else ROOT_NATIVE=$ROOT; fi  # C:/... under Git Bash

SITE=1 FIXTURES=1 WORKERS=0 ACTION=up
for arg in "$@"; do
  case "$arg" in
    --no-site) SITE=0 ;;
    --no-fixtures) FIXTURES=0 ;;
    --with-workers) WORKERS=1 ;;
    up|login|down|reset) ACTION=$arg ;;
    -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown argument: $arg (try --help)" >&2; exit 2 ;;
  esac
done

DC="docker compose -f compose.yaml -f compose.dev.yaml --profile site --profile bungie"
say() { printf '==> %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }
# One-off commands run in throwaway containers (nothing stays in a container log).
manage() { service=$1; shift; $DC run --rm -T --no-deps --entrypoint python "$service" manage.py "$@"; }

random_text() { head -c 96 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c "$1"; }
fernet_key() { head -c 32 /dev/urandom | base64 | tr '+/' '-_' | tr -d '\n'; }
set_var() { sed "s|^$2=.*|$2=$3|" "$1" > "$1.tmp" && mv "$1.tmp" "$1"; }
env_var() { grep "^$1=" .env | head -n 1 | cut -d= -f2-; }

check_docker() {
  command -v docker >/dev/null 2>&1 || die "docker not found"
  docker compose version >/dev/null 2>&1 || die "docker compose v2 not found"
  docker info >/dev/null 2>&1 || die "the Docker daemon is not running"
}

create_env() {
  [ -f .env ] && { say ".env exists; leaving it untouched"; return; }
  say "Creating .env with generated throwaway secrets"
  cp .env.example .env
  set_var .env POSTGRES_PASSWORD "$(random_text 32)"
  set_var .env PORTAL_DB_PASSWORD "$(random_text 32)"
  set_var .env DJANGO_SECRET_KEY "$(random_text 64)"
  set_var .env TELEGRAM_ENCRYPTION_KEY "$(fernet_key)"
  set_var .env BUNGIE_OAUTH_ENCRYPTION_KEY "$(fernet_key)"
  set_var .env PORTAL_TOTP_ENCRYPTION_KEY "$(fernet_key)"
  set_var .env BUNGIE_API_KEY "dev-offline-no-bungie-key"
  set_var .env MIN_FREE_GB "2"
  set_var .env DJANGO_ALLOWED_HOSTS "localhost,127.0.0.1,portal"
  set_var .env MANIFEST_DATA_DIR "${MANIFEST_DATA_DIR:-$ROOT_NATIVE/data/dev}"
  {
    echo "# Added by scripts/dev-setup.sh: plain 'docker compose' now uses the dev overlay."
    echo "COMPOSE_FILE=compose.yaml:compose.dev.yaml"
    echo "COMPOSE_PATH_SEPARATOR=:"
  } >> .env
}

data_dir() { env_var MANIFEST_DATA_DIR; }

# Prints the current 6-digit code computed from the enrolled secret (dev convenience only).
totp_code() {
  $DC run --rm -T --no-deps --entrypoint python live-worker -c '
import base64, hashlib, hmac, re, struct, time
uri = open("/data/dev-admin-totp-uri.txt").read()
key = base64.b32decode(re.search(r"secret=([A-Z2-7]+)", uri).group(1))
digest = hmac.new(key, struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
offset = digest[-1] & 15
print("%06d" % ((struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % 10**6))'
}

wait_http() {  # url, tries
  command -v curl >/dev/null 2>&1 || return 0
  n=0
  until curl -fsS -m 10 "$1" >/dev/null 2>&1; do
    n=$((n + 1)); [ "$n" -ge "$2" ] && die "$1 did not answer"; sleep 2
  done
}

case "$ACTION" in
  down) check_docker; $DC down --remove-orphans; exit 0 ;;
  reset)
    check_docker; [ -f .env ] || die "no .env: nothing to reset"
    $DC down -v --remove-orphans
    dir=$(data_dir)
    if [ -d "$dir" ]; then  # files written by containers may belong to root
      docker run --rm -v "$dir:/d" alpine sh -c 'rm -rf /d/* /d/.[!.]*' && rmdir "$dir" 2>/dev/null || true
    fi
    say "Wiped containers, volumes and $dir. .env was kept."; exit 0 ;;
  login)
    check_docker; [ -f .env ] || die "no .env: run scripts/dev-setup.sh first"
    printf 'username: admin\npassword: '
    $DC run --rm -T --no-deps --entrypoint cat live-worker /data/admin-initial-password.txt 2>/dev/null
    printf '2FA code (valid ~30 s): '; totp_code 2>/dev/null; exit 0 ;;
esac

check_docker
create_env
[ -d "$(data_dir)" ] || mkdir -p "$(data_dir)"

say "Starting PostgreSQL and building the image"
$DC up -d --wait db
$DC build -q manager portal live-worker >/dev/null

say "Creating the Manifest tables and applying Django migrations"
$DC run --rm -T --no-deps manager status >/dev/null
manage manager migrate --noinput | tail -n 3

say "Provisioning the restricted portal role"
manage manager provision_portal_role

say "Creating the administrator (password goes to a private file in the data directory)"
manage live-worker bootstrap_admin

if [ "$FIXTURES" = 1 ]; then
  say "Loading offline dev data (tiny Manifest + recorded live sample)"
  manage live-worker load_dev_fixtures | grep -v '^{"run_id"'
else
  say "Skipping dev data (--no-fixtures)"
fi
say "Building the search and item indexes"
manage manager backfill_definition_search
manage manager backfill_item_catalog

if [ "$(manage live-worker shell -c 'from admin_portal.operations.models import TOTPDevice as T; print(T.objects.count())' | tail -n 1 | tr -d '\r')" = 0 ]; then
  say "Enrolling two-factor authentication for 'admin'"
  (umask 077; manage live-worker enroll_totp admin | grep '^otpauth://' > "$(data_dir)/dev-admin-totp-uri.txt")
else
  say "Two-factor device already enrolled"
fi

say "Starting the portal$( [ "$SITE" = 1 ] && printf ', the site' )$( [ "$WORKERS" = 1 ] && printf ' and the Bungie workers' )"
set -- portal
[ "$SITE" = 1 ] && set -- "$@" site
[ "$WORKERS" = 1 ] && set -- "$@" manager live-worker
$DC up -d --wait portal
[ "$#" -gt 1 ] && { shift; $DC up -d --no-recreate "$@"; }
wait_http http://127.0.0.1:8097/api/public/home/ 60
[ "$SITE" = 1 ] && wait_http http://127.0.0.1:3000/ 90

cat <<EOF

Ready.
  Admin portal   http://127.0.0.1:8097/admin/login/
  Public API     http://127.0.0.1:8097/api/public/home/   (also /items/, /search/?q=weapon)
EOF
[ "$SITE" = 1 ] && echo "  Public site    http://127.0.0.1:3000/"
cat <<EOF

Admin login: run  scripts/dev-setup.sh login   (prints the password and a current 2FA code).
  Password file     $(data_dir)/admin-initial-password.txt
  otpauth:// URI    $(data_dir)/dev-admin-totp-uri.txt   (add it to an authenticator app if you prefer)
Stop: scripts/dev-setup.sh down      Start over: scripts/dev-setup.sh reset
EOF
