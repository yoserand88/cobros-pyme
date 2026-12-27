from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestCobros(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hoy = fields.Date.today()
        cls.cliente = cls.env["res.partner"].create({"name": "Cliente", "phone": "900 111 222"})
        cls.usuario = new_test_user(cls.env, "cobrador", groups="cobros_pyme.grupo_usuario")

    def _cuenta(self, monto=100, dias=5):
        return self.env["cobro.cuenta"].create({
            "partner_id": self.cliente.id, "concepto": "Servicio", "monto": monto,
            "fecha": self.hoy - timedelta(days=30),
            "fecha_vencimiento": self.hoy + timedelta(days=dias),
        })

    def _pagar(self, cuenta, monto):
        return self.env["cobro.pago"].create({"cuenta_id": cuenta.id, "monto": monto})

    def test_estados_y_saldo(self):
        cuenta = self._cuenta()
        self.assertTrue(cuenta.name.startswith("CXC-"))
        self.assertEqual((cuenta.state, cuenta.saldo), ("pendiente", 100))
        self._pagar(cuenta, 40)
        self.assertEqual((cuenta.state, cuenta.saldo), ("parcial", 60))
        self._pagar(cuenta, 60)
        self.assertEqual((cuenta.state, cuenta.saldo), ("pagado", 0))

    def test_redondeo(self):
        cuenta = self._cuenta(0.3)
        self._pagar(cuenta, 0.1)
        self._pagar(cuenta, 0.2)
        self.assertEqual(cuenta.state, "pagado")

    def test_no_pagar_de_mas(self):
        with self.assertRaises(ValidationError):
            self._pagar(self._cuenta(), 100.01)

    def test_monto_no_menor_a_lo_pagado(self):
        cuenta = self._cuenta()
        self._pagar(cuenta, 50)
        with self.assertRaises(ValidationError):
            cuenta.monto = 40

    def test_montos_positivos(self):
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            self._cuenta(0)

    def test_vencidas(self):
        vencida, vigente, pagada = self._cuenta(dias=-3), self._cuenta(dias=0), self._cuenta(dias=-3)
        self._pagar(pagada, 100)
        todas = vencida | vigente | pagada
        self.assertEqual(vencida.dias_atraso, 3)
        Cuenta = self.env["cobro.cuenta"]
        self.assertEqual(Cuenta.search([("vencido", "=", True), ("id", "in", todas.ids)]), vencida)
        self.assertEqual(
            Cuenta.search([("vencido", "=", False), ("id", "in", todas.ids)]), vigente | pagada)

    def test_anular(self):
        cuenta = self._cuenta()
        cuenta.action_anular()
        self.assertEqual((cuenta.state, cuenta.saldo), ("anulado", 0))
        with self.assertRaises(ValidationError):
            self._pagar(cuenta, 10)
        con_pago = self._cuenta()
        self._pagar(con_pago, 10)
        with self.assertRaises(UserError):
            con_pago.action_anular()

    def test_whatsapp(self):
        cuenta = self._cuenta()
        self.assertIn("wa.me/51900111222?text=Hola", cuenta.action_recordar_whatsapp()["url"])
        self.cliente.phone = False
        with self.assertRaises(UserError):
            cuenta.action_recordar_whatsapp()

    def test_constancia(self):
        pago = self._pagar(self._cuenta(), 25)
        html, _tipo = self.env["ir.actions.report"]._render_qweb_html(
            "cobros_pyme.constancia_pago", pago.ids)
        self.assertIn("Constancia de pago", html.decode())
        self.assertIn(pago.cuenta_id.name, html.decode())

    def test_usuario_crea_clientes(self):
        self.assertTrue(self.env["res.partner"].with_user(self.usuario).create({"name": "Nuevo"}))

    def test_usuario_no_altera_pagos(self):
        """El usuario registra pagos, pero solo el administrador los corrige o elimina."""
        pago = self.env["cobro.pago"].with_user(self.usuario).create(
            {"cuenta_id": self._cuenta().id, "monto": 10})
        with self.assertRaises(AccessError):
            pago.monto = 5
        with self.assertRaises(AccessError):
            pago.unlink()
