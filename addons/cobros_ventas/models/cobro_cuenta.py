from odoo import _, fields, models
from odoo.exceptions import UserError


class CobroCuenta(models.Model):
    _inherit = "cobro.cuenta"

    sale_order_id = fields.Many2one(
        "sale.order", "Orden de venta", readonly=True, copy=False, index="btree_not_null",
        ondelete="restrict", check_company=True)

    def action_reactivar(self):
        # Si la orden ya generó otras cuentas, reactivar una anulada duplicaría la deuda.
        for cuenta in self.filtered("sale_order_id"):
            if cuenta.sale_order_id.sudo().cobro_cuenta_ids.filtered(lambda c: not c.anulado):
                raise UserError(_(
                    "La orden %s ya tiene cuentas por cobrar vigentes.", cuenta.sale_order_id.name))
        return super().action_reactivar()
