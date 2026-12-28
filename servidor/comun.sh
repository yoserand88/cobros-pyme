# Funciones compartidas por los demás scripts.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
umask 077
DC=(docker compose -f docker-compose.server.yml)

fallar() { echo "ERROR: $*" >&2; exit 1; }

cargar_env() {
  [ -f .env ] || fallar "Falta .env. Ejecuta primero: bash servidor/instalar.sh TU_DOMINIO"
  DOMINIO=$(sed -n 's/^DOMINIO=//p' .env)
  [ -n "$DOMINIO" ] || fallar "Falta DOMINIO en .env"
}

validar_nombre() {
  [[ "${1:-}" =~ ^[a-z][a-z0-9]{2,29}$ ]] || fallar "Usa un nombre de 3 a 30 letras minúsculas o números, sin espacios. Ej.: donarosa"
  case "$1" in postgres|template0|template1|www) fallar "Ese nombre está reservado." ;; esac
}

existe_base() {
  "${DC[@]}" exec -T db psql -U odoo -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$1'" </dev/null | grep -q 1
}

publicar() {
  printf '%s.{$DOMINIO} {\n\timport odoo\n}\n' "$1" > "servidor/sitios/$1.caddy"
  chmod 644 "servidor/sitios/$1.caddy"
  "${DC[@]}" exec -T -w /etc/caddy caddy caddy reload --config /etc/caddy/Caddyfile </dev/null
}

clave() { od -An -N12 -tx1 /dev/urandom | tr -d ' \n'; }
