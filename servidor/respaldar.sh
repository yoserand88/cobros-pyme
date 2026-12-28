#!/usr/bin/env bash
# Respalda la base y los archivos de cada cliente. Conserva 14 días.
. "$(dirname "$0")/comun.sh"
cargar_env
mkdir -p respaldos
FECHA=$(date +%Y%m%d-%H%M%S)
for sitio in servidor/sitios/*.caddy; do
  [ -e "$sitio" ] || { echo "Aún no hay clientes."; exit 0; }
  N=$(basename "$sitio" .caddy); B="respaldos/$N-$FECHA"
  "${DC[@]}" exec -T db pg_dump -U odoo -Fc "$N" </dev/null > "$B.dump.tmp"
  # El cliente puede no tener archivos adjuntos todavía.
  "${DC[@]}" exec -T odoo sh -c 'mkdir -p "/var/lib/odoo/filestore/$1" && tar -C "/var/lib/odoo/filestore/$1" -czf - .' sh "$N" </dev/null > "$B.archivos.tgz.tmp"
  mv "$B.dump.tmp" "$B.dump"; mv "$B.archivos.tgz.tmp" "$B.archivos.tgz"
  echo "Respaldado: $B"
done
# Solo se borra lo antiguo si todo lo anterior terminó bien.
find respaldos -type f -mtime +14 -delete
