from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CobroPago(models.Model):
    _name = "cobro.pago"
    _description = "Pago recibido"
    _order = "fecha desc, id desc"
    _rec_name = "cuenta_id"

    cuenta_id = fields.Many2one(
        "cobro.cuenta", "Cuenta", required=True, ondelete="restrict", index=True)
    partner_id = fields.Many2one(related="cuenta_id.partner_id", store=True, string="Cliente")
    company_id = fields.Many2one(related="cuenta_id.company_id", store=True, string="Empresa")
    currency_id = fields.Many2one(related="cuenta_id.currency_id")
    fecha = fields.Date(required=True, default=fields.Date.context_today)
    monto = fields.Monetary(required=True)
    medio = fields.Selection(
        [("efectivo", "Efectivo"), ("yape", "Yape"), ("plin", "Plin"),
         ("transferencia", "Transferencia"), ("tarjeta", "Tarjeta")],
        "Medio de pago", required=True, default="efectivo")
    referencia = fields.Char("N.º de operación")

    _monto_positivo = models.Constraint(
        "CHECK(monto > 0)", "El monto del pago debe ser mayor que cero.")

    @api.constrains("monto", "cuenta_id")
    def _check_saldo(self):
        for pago in self:
            cuenta = pago.cuenta_id
            if cuenta.anulado:
                raise ValidationError(_("No se puede pagar una cuenta anulada."))
            if cuenta.currency_id.compare_amounts(cuenta.pagado, cuenta.monto) > 0:
                raise ValidationError(_("El pago supera el saldo pendiente de la cuenta."))

    def action_guardar(self):
        """El botón guarda el registro antes de llamar al método; aquí solo se cierra."""
        return {"type": "ir.actions.act_window_close"}
