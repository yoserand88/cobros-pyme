#!/usr/bin/env bash
# Restaura un respaldo en un cliente NUEVO; nunca sobrescribe uno existente.
# Uso: bash servidor/restaurar.sh respaldos/donarosa-20270101-030000 donarosa2
. "$(dirname "$0")/comun.sh"
cargar_env
B=${1:-}; B=${B%.dump}
validar_nombre "${2:-}"
[ -s "$B.dump" ] && [ -s "$B.archivos.tgz" ] || fallar "No encuentro $B.dump y $B.archivos.tgz"
existe_base "$2" && fallar "Ya existe $2. Restaura con otro nombre."
"${DC[@]}" exec -T db createdb -U odoo "$2" </dev/null
"${DC[@]}" exec -T db pg_restore -U odoo --no-owner --exit-on-error -d "$2" < "$B.dump"
"${DC[@]}" exec -T odoo sh -c 'mkdir -p "/var/lib/odoo/filestore/$1" && tar -C "/var/lib/odoo/filestore/$1" -xzf -' sh "$2" < "$B.archivos.tgz"
publicar "$2"
echo "Restaurado en https://$2.$DOMINIO con los mismos usuarios y claves."
