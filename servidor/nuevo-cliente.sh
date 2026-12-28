#!/usr/bin/env bash
# Uso: bash servidor/nuevo-cliente.sh donarosa correo@cliente.com ["Bodega Doña Rosa"]
. "$(dirname "$0")/comun.sh"
cargar_env
validar_nombre "${1:-}"
CORREO=${2:-}; EMPRESA=${3:-$1}
[[ "$CORREO" == *@*.* ]] || fallar "Indica el correo con el que entrará el cliente."
existe_base "$1" && fallar "Ya existe un cliente llamado $1."
CLAVE=$(clave)
echo "Creando la base de $1. Puede tardar unos minutos..."
odoo_run() { "${DC[@]}" run --rm -T "$@"; }
OPC=(--workers 0 --stop-after-init --log-level warn)
odoo_run odoo odoo -d "$1" -i base --load-language es_PE "${OPC[@]}" </dev/null
# Perú se define antes de instalar los módulos: así Odoo carga soles, IGV y el plan contable peruano.
odoo_run -e CORREO="$CORREO" -e CLAVE="$CLAVE" -e EMPRESA="$EMPRESA" \
  odoo odoo shell -d "$1" --workers 0 --no-http --log-level warn <<'PY'
import os
env.ref('base.PEN').active = True
env.company.write({'name': os.environ['EMPRESA'], 'country_id': env.ref('base.pe').id, 'currency_id': env.ref('base.PEN').id})
env.ref('base.user_admin').write({'login': os.environ['CORREO'], 'email': os.environ['CORREO'], 'password': os.environ['CLAVE'], 'lang': 'es_PE', 'tz': 'America/Lima'})
env.cr.commit()
PY
odoo_run odoo odoo -d "$1" -i cobros_ventas "${OPC[@]}" </dev/null
publicar "$1"
echo
echo "Dirección: https://$1.$DOMINIO"
echo "Usuario:   $CORREO"
echo "Clave:     $CLAVE   (se muestra una sola vez; pide que la cambie al entrar)"
