from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    cobro_cuenta_ids = fields.One2many(
        "cobro.cuenta", "sale_order_id", "Cuentas por cobrar",
        groups="cobros_pyme.grupo_usuario")
    cobro_vigentes = fields.Integer(
        "Cuentas vigentes", compute="_compute_cobros", compute_sudo=True)
    cobro_saldo = fields.Monetary("Por cobrar", compute="_compute_cobros", compute_sudo=True)

    @api.depends("cobro_cuenta_ids.anulado", "cobro_cuenta_ids.saldo")
    def _compute_cobros(self):
        for orden in self:
            vigentes = orden.cobro_cuenta_ids.filtered(lambda c: not c.anulado)
            orden.cobro_vigentes = len(vigentes)
            orden.cobro_saldo = sum(vigentes.mapped("saldo"))

    def _cuotas_por_cobrar(self):
        """Devuelve [(vencimiento, monto)] según el término de pago; sin término, vence el mismo día."""
        self.ensure_one()
        fecha = fields.Date.context_today(self, self.date_order)
        if not self.payment_term_id:
            return [(fecha, self.amount_total)]
        terminos = self.payment_term_id._compute_terms(
            date_ref=fecha, currency=self.currency_id, company=self.company_id, sign=1,
            tax_amount=self.amount_tax, tax_amount_currency=self.amount_tax,
            untaxed_amount=self.amount_untaxed, untaxed_amount_currency=self.amount_untaxed)
        return [
            (linea["date"], linea["foreign_amount"]) for linea in terminos["line_ids"]
            if not self.currency_id.is_zero(linea["foreign_amount"])
        ]

    def action_generar_cobros(self):
        self.ensure_one()
        # Evita cuentas duplicadas si dos personas pulsan el botón a la vez.
        self.sudo().lock_for_update()
        self.invalidate_recordset(["cobro_cuenta_ids", "cobro_vigentes"])
        if self.state != "sale":
            raise UserError(_("Confirma la orden antes de generar la cuenta por cobrar."))
        if self.cobro_vigentes:
            raise UserError(_("Esta orden ya tiene cuentas por cobrar."))
        if self.sudo().invoice_ids.filtered(lambda f: f.state != "cancel"):
            raise UserError(_(
                "Esta orden ya tiene una factura. Cóbrala desde Facturación o cancela la factura "
                "para no registrar la misma deuda dos veces."))
        if self.currency_id != self.company_id.currency_id:
            raise UserError(_(
                "La orden está en %(orden)s y Cobros trabaja en %(empresa)s. "
                "Usa una lista de precios en %(empresa)s.",
                orden=self.currency_id.name, empresa=self.company_id.currency_id.name))
        cuotas = self._cuotas_por_cobrar()
        if not cuotas or any(monto <= 0 for _fecha, monto in cuotas):
            raise UserError(_("Revisa el total de la orden y sus términos de pago: cada cuota debe ser mayor que cero."))
        fecha = fields.Date.context_today(self, self.date_order)
        self.env["cobro.cuenta"].create([{
            "partner_id": self.partner_invoice_id.id,
            "concepto": _("Orden %s", self.name) + (
                _(" - cuota %(n)s de %(total)s", n=n, total=len(cuotas)) if len(cuotas) > 1 else ""),
            "fecha": fecha,
            "fecha_vencimiento": vencimiento,
            "monto": monto,
            "company_id": self.company_id.id,
            "sale_order_id": self.id,
        } for n, (vencimiento, monto) in enumerate(cuotas, 1)])
        return self.action_ver_cobros()

    def action_ver_cobros(self):
        self.ensure_one()
        accion = self.env["ir.actions.actions"]._for_xml_id("cobros_pyme.accion_cuentas")
        accion.update(domain=[("sale_order_id", "=", self.id)], context={"create": False})
        cuentas = self.cobro_cuenta_ids.filtered(lambda c: not c.anulado)
        if len(cuentas) == 1:
            accion.update(res_id=cuentas.id, views=[(False, "form")], view_mode="form")
        return accion

    def _action_cancel(self):
        """Al cancelar la orden se anulan sus cuentas sin pagos; las que tienen pagos se avisan."""
        resultado = super()._action_cancel()
        for orden in self:
            vigentes = orden.sudo().cobro_cuenta_ids.filtered(lambda c: not c.anulado)
            con_pagos = vigentes.filtered("pago_ids")
            (vigentes - con_pagos).action_anular()
            if con_pagos:
                orden.message_post(body=_(
                    "La orden se canceló, pero estas cuentas ya tienen pagos y siguen vigentes: %s. "
                    "Revisa si corresponde devolver el dinero.", ", ".join(con_pagos.mapped("name"))))
        return resultado
