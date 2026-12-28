<img src="docs/marca/yupay-logo.png" alt="Yupay" width="320">

# Yupay

*Yupay* significa "contar" en quechua. El logo es un quipu, el registro de cuentas inca.

Módulos para **Odoo 19 Community** que ayudan a pequeñas empresas a saber quién les debe, cuánto y desde cuándo.

![Cuentas por cobrar](docs/lista.png)

## Qué resuelve

Muchas pymes controlan sus cobros en cuadernos o en Excel. Yupay reúne en un solo lugar:

- Cuentas por cobrar con vencimiento, saldo y días de atraso.
- Pagos parciales en efectivo, Yape, Plin, transferencia o tarjeta (registro manual).
- Recordatorio por WhatsApp con el mensaje ya escrito; el usuario decide si lo envía.
- Constancia de pago en PDF.
- Vista para celular, gráficos y reportes por cliente o medio de pago.
- Órdenes de venta que se convierten en cuentas por cobrar, con cuotas y vencimientos según el término de pago (módulo `cobros_ventas`).
- Dos perfiles: el usuario registra pagos; solo el administrador los corrige o elimina.

![Detalle de una cuenta](docs/cuenta.png)

## Instalación

Requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/).

1. Copia `.env.example` con el nombre `.env` y cambia la clave.
2. En la carpeta del proyecto, ejecuta `docker compose up -d`.
3. Abre <http://localhost:8069> y crea la base de datos: idioma **Spanish (PE)**, país **Perú** y la casilla **Demo data** sin marcar. Los datos de demostración de Odoo cambian la moneda a dólares al instalar Ventas.
4. En **Aplicaciones**, busca `Yupay`, quita el filtro "Aplicaciones" y activa **Yupay Ventas**, que instala también Yupay Cobros. Si solo quieres los cobros, activa **Yupay Cobros**.

Para detenerlo: `docker compose down`. Los datos se conservan.

## Publicarlo en internet

Demo temporal desde tu PC o servidor con HTTPS y una base por cliente: ver [docs/publicar.md](docs/publicar.md).

## Pruebas automáticas

Con una base de datos llamada `pruebas`, que se crea sola:

```bash
docker compose run --rm odoo odoo -d pruebas -i cobros_ventas --test-tags /cobros_pyme,/cobros_ventas --stop-after-init
```

## Alcance

- No emite boletas ni facturas electrónicas: la constancia es un documento interno.
- No se conecta con Yape, Plin ni bancos.
- `docker-compose.yml` es solo para uso local; para internet usa `docker-compose.server.yml`.

## Autor y licencia

Christian Zapata Mendo. Licencia [LGPL-3](LICENSE). Los datos de ejemplo son ficticios.

Proyecto independiente, sin afiliación con Odoo S.A.
