from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestCobrosVentas(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cliente = cls.env["res.partner"].create({"name": "Cliente"})
        cls.producto = cls.env["product.product"].create(
            {"name": "Servicio", "type": "service", "list_price": 100, "taxes_id": False})
        cls.mitades = cls.env["account.payment.term"].create({"name": "50/50", "line_ids": [
            Command.create({"value": "percent", "value_amount": 50, "nb_days": 0}),
            Command.create({"value": "percent", "value_amount": 50, "nb_days": 30})]})

    def _orden(self, precio=100.01, termino=None, confirmar=True, **extra):
        orden = self.env["sale.order"].create({
            "partner_id": self.cliente.id, "pricelist_id": False,
            "payment_term_id": termino.id if termino else False,
            "order_line": [Command.create({"product_id": self.producto.id, "price_unit": precio, "tax_ids": False})],
            **extra})
        if confirmar:
            orden.action_confirm()
        return orden

    def test_sin_termino(self):
        orden = self._orden()
        orden.action_generar_cobros()
        cuenta = orden.cobro_cuenta_ids
        self.assertEqual((len(cuenta), cuenta.monto, cuenta.partner_id), (1, 100.01, self.cliente))
        self.assertEqual(cuenta.fecha_vencimiento, cuenta.fecha)

    def test_cuotas_suman_el_total(self):
        orden = self._orden(termino=self.mitades)
        orden.action_generar_cobros()
        cuentas = orden.cobro_cuenta_ids.sorted("fecha_vencimiento")
        self.assertEqual(len(cuentas), 2)
        self.assertAlmostEqual(sum(cuentas.mapped("monto")), 100.01)
        self.assertEqual(cuentas[1].fecha_vencimiento, cuentas[1].fecha + timedelta(days=30))
        self.assertIn("cuota 2 de 2", cuentas[1].concepto)
        self.assertAlmostEqual(orden.cobro_saldo, 100.01)

    def test_impuestos_incluidos(self):
        igv = self.env["account.tax"].create({"name": "IGV prueba", "amount": 18})
        orden = self._orden(100, self.mitades, confirmar=False)
        orden.order_line.tax_ids = igv
        orden.action_confirm()
        orden.action_generar_cobros()
        self.assertAlmostEqual(sum(orden.cobro_cuenta_ids.mapped("monto")), 118)

    def test_no_duplica(self):
        orden = self._orden()
        orden.action_generar_cobros()
        with self.assertRaises(UserError):
            orden.action_generar_cobros()
        vieja = orden.cobro_cuenta_ids
        vieja.action_anular()
        orden.action_generar_cobros()
        with self.assertRaises(UserError):
            vieja.action_reactivar()

    def test_bloqueos(self):
        with self.assertRaises(UserError):
            self._orden(confirmar=False).action_generar_cobros()
        with self.assertRaises(UserError):
            self._orden(0).action_generar_cobros()
        facturada = self._orden()
        facturada.order_line.qty_delivered = 1
        facturada._create_invoices()
        with self.assertRaises(UserError):
            facturada.action_generar_cobros()
        otra = self.env["res.currency"].search(
            [("id", "!=", self.env.company.currency_id.id)], limit=1) or self.env.ref("base.EUR")
        otra.active = True
        lista = self.env["product.pricelist"].create({"name": "Otra moneda", "currency_id": otra.id})
        with self.assertRaises(UserError):
            self._orden(pricelist_id=lista.id).action_generar_cobros()

    def test_cancelar_orden(self):
        orden = self._orden(termino=self.mitades)
        orden.action_generar_cobros()
        primera, segunda = orden.cobro_cuenta_ids.sorted("fecha_vencimiento")
        self.env["cobro.pago"].create({"cuenta_id": primera.id, "monto": 10})
        orden._action_cancel()
        self.assertEqual((primera.state, segunda.state), ("parcial", "anulado"))

    def test_usuario_basico(self):
        vendedor = new_test_user(self.env, "vendedor_cobros",
                                 groups="sales_team.group_sale_salesman_all_leads,cobros_pyme.grupo_usuario")
        solo_ventas = new_test_user(self.env, "solo_ventas", groups="sales_team.group_sale_salesman_all_leads")
        orden = self._orden()
        orden.with_user(vendedor).action_generar_cobros()
        self.assertEqual(len(orden.cobro_cuenta_ids), 1)
        orden.with_user(solo_ventas)._action_cancel()
        self.assertEqual(orden.cobro_cuenta_ids.state, "anulado")
