# Cobros PYME

Módulo para **Odoo 19 Community** que ayuda a pequeñas empresas a saber quién les debe, cuánto y desde cuándo.

![Cuentas por cobrar](docs/lista.png)

## Qué resuelve

Muchas pymes controlan sus cobros en cuadernos o en Excel. Este módulo reúne en un solo lugar:

- Cuentas por cobrar con vencimiento, saldo y días de atraso.
- Pagos parciales en efectivo, Yape, Plin, transferencia o tarjeta (registro manual).
- Recordatorio por WhatsApp con el mensaje ya escrito; el usuario decide si lo envía.
- Constancia de pago en PDF.
- Vista para celular, gráficos y reportes por cliente o medio de pago.
- Dos perfiles: el usuario registra pagos; solo el administrador los corrige o elimina.

![Detalle de una cuenta](docs/cuenta.png)

## Instalación

Requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/).

1. Copia `.env.example` con el nombre `.env` y cambia la clave.
2. En la carpeta del proyecto, ejecuta `docker compose up -d`.
3. Abre <http://localhost:8069> y crea la base de datos: idioma **Spanish (PE)**, país **Perú** y la casilla **Demo data** marcada para ver los ejemplos.
4. En **Aplicaciones**, busca `Cobros PYME` y pulsa **Activar**.

Para detenerlo: `docker compose down`. Los datos se conservan.

## Pruebas automáticas

Con una base de datos llamada `pruebas`, que se crea sola:

```bash
docker compose run --rm odoo odoo -d pruebas -i cobros_pyme --test-tags /cobros_pyme --stop-after-init
```

## Alcance

- No emite boletas ni facturas electrónicas: la constancia es un documento interno.
- No se conecta con Yape, Plin ni bancos.
- La configuración de Docker es para uso local. Publicarlo en internet requiere HTTPS, respaldos y claves seguras.

## Autor y licencia

Christian Zapata Mendo. Licencia [LGPL-3](LICENSE). Los datos de ejemplo son ficticios.

Proyecto independiente, sin afiliación con Odoo S.A.
