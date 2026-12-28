#!/usr/bin/env bash
# Uso: bash servidor/instalar.sh midominio.duckdns.org
. "$(dirname "$0")/comun.sh"
[[ "${1:-}" =~ ^[a-z0-9.-]+\.[a-z]{2,}$ ]] || fallar "Indica tu dominio. Ej.: bash servidor/instalar.sh midominio.duckdns.org"
if [ -f .env ]; then
  fallar "Ya existe .env; no se cambia para no perder la clave de la base de datos."
fi
printf 'DB_PASSWORD=%s\nDOMINIO=%s\n' "$(clave)" "$1" > .env
cat > servidor/config/odoo.conf <<CONF
[options]
addons_path = /mnt/extra-addons
data_dir = /var/lib/odoo
admin_passwd = $(clave)
list_db = False
dbfilter = ^%d\$
proxy_mode = True
workers = 2
max_cron_threads = 1
limit_memory_soft = 1073741824
limit_memory_hard = 1610612736
CONF
chmod 755 servidor servidor/config servidor/sitios
chmod 644 servidor/config/odoo.conf servidor/Caddyfile
chmod -R a+rX addons
"${DC[@]}" up -d
echo "Listo. Crea tu primer cliente con: bash servidor/nuevo-cliente.sh NOMBRE CORREO"
