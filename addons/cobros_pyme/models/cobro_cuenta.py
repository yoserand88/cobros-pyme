import re
from urllib.parse import quote

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import format_date
from odoo.tools.misc import formatLang


class CobroCuenta(models.Model):
    _name = "cobro.cuenta"
    _description = "Cuenta por cobrar"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "fecha_vencimiento, id"
    _check_company_auto = True

    name = fields.Char("Número", default="Nuevo", readonly=True, copy=False)
    partner_id = fields.Many2one(
        "res.partner", "Cliente", required=True, index=True, tracking=True, check_company=True)
    concepto = fields.Char(required=True, tracking=True)
    fecha = fields.Date(required=True, default=fields.Date.context_today)
    fecha_vencimiento = fields.Date(
        "Vencimiento", required=True, default=fields.Date.context_today, index=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", "Empresa", required=True, readonly=True,
        default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    monto = fields.Monetary("Monto total", required=True, tracking=True)
    pago_ids = fields.One2many("cobro.pago", "cuenta_id", "Pagos", copy=False)
    pagado = fields.Monetary(compute="_compute_saldo", store=True)
    saldo = fields.Monetary(compute="_compute_saldo", store=True)
    anulado = fields.Boolean(readonly=True, copy=False)
    state = fields.Selection(
        [("pendiente", "Pendiente"), ("parcial", "Pago parcial"),
         ("pagado", "Pagado"), ("anulado", "Anulado")],
        "Estado", compute="_compute_saldo", store=True, tracking=True, index=True)
    # No se almacenan: dependen de la fecha de hoy.
    vencido = fields.Boolean(compute="_compute_atraso", search="_search_vencido")
    dias_atraso = fields.Integer("Días de atraso", compute="_compute_atraso")
    notas = fields.Text()

    _monto_positivo = models.Constraint(
        "CHECK(monto > 0)", "El monto total debe ser mayor que cero.")
    _fechas_validas = models.Constraint(
        "CHECK(fecha_vencimiento >= fecha)",
        "El vencimiento no puede ser anterior a la fecha de la cuenta.")

    @api.depends("monto", "pago_ids.monto", "anulado", "currency_id")
    def _compute_saldo(self):
        for cuenta in self:
            moneda = cuenta.currency_id or self.env.company.currency_id
            cuenta.pagado = sum(cuenta.pago_ids.mapped("monto"))
            pendiente = moneda.round(cuenta.monto - cuenta.pagado)
            cuenta.saldo = 0 if cuenta.anulado else pendiente
            if cuenta.anulado:
                cuenta.state = "anulado"
            elif cuenta.monto and pendiente <= 0:
                cuenta.state = "pagado"
            elif cuenta.pagado:
                cuenta.state = "parcial"
            else:
                cuenta.state = "pendiente"

    @api.depends("fecha_vencimiento", "state")
    @api.depends_context("tz")
    def _compute_atraso(self):
        hoy = fields.Date.context_today(self)
        for cuenta in self:
            atrasada = (
                cuenta.state in ("pendiente", "parcial")
                and cuenta.fecha_vencimiento
                and cuenta.fecha_vencimiento < hoy
            )
            cuenta.vencido = bool(atrasada)
            cuenta.dias_atraso = (hoy - cuenta.fecha_vencimiento).days if atrasada else 0

    def _search_vencido(self, operator, value):
        if operator != "in":
            return NotImplemented
        # Odoo normaliza los filtros booleanos a ("in", [True]).
        return [
            ("state", "in", ("pendiente", "parcial")),
            ("fecha_vencimiento", "<", fields.Date.context_today(self)),
        ]

    @api.constrains("monto")
    def _check_monto_pagado(self):
        for cuenta in self:
            if cuenta.currency_id.compare_amounts(cuenta.pagado, cuenta.monto) > 0:
                raise ValidationError(_("El monto total no puede ser menor que lo ya pagado."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "Nuevo") == "Nuevo":
                vals["name"] = self.env["ir.sequence"].next_by_code("cobro.cuenta") or "Nuevo"
        return super().create(vals_list)

    @api.ondelete(at_uninstall=False)
    def _unlink_sin_pagos(self):
        if self.pago_ids:
            raise UserError(_("No se puede eliminar una cuenta con pagos."))

    def action_anular(self):
        if self.pago_ids:
            raise UserError(_("No se puede anular una cuenta con pagos registrados."))
        self.anulado = True

    def action_reactivar(self):
        self.anulado = False

    def action_registrar_pago(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Registrar pago"),
            "res_model": "cobro.pago",
            "view_mode": "form",
            "views": [(self.env.ref("cobros_pyme.cobro_pago_view_form_rapido").id, "form")],
            "target": "new",
            "context": {"default_cuenta_id": self.id, "default_monto": self.saldo},
        }

    def _telefono_whatsapp(self):
        """Devuelve el número solo con dígitos; asume Perú (51) si es un celular de 9 dígitos."""
        self.ensure_one()
        numero = re.sub(r"\D", "", self.partner_id.phone or "")
        return "51" + numero if len(numero) == 9 and numero.startswith("9") else numero

    def action_recordar_whatsapp(self):
        """Abre WhatsApp con el recordatorio escrito; el usuario decide si lo envía."""
        self.ensure_one()
        numero = self._telefono_whatsapp()
        if not numero:
            raise UserError(_("El cliente no tiene teléfono registrado."))
        mensaje = _(
            "Hola %(cliente)s, le recordamos el pago de %(saldo)s por %(concepto)s, "
            "con vencimiento el %(fecha)s. Si ya lo realizó, no tome en cuenta este mensaje. "
            "Gracias, %(empresa)s.",
            cliente=self.partner_id.name,
            saldo=formatLang(self.env, self.saldo, currency_obj=self.currency_id).replace("\xa0", " "),
            concepto=self.concepto,
            fecha=format_date(self.env, self.fecha_vencimiento, date_format="dd/MM/yyyy"),
            empresa=self.company_id.name,
        )
        return {
            "type": "ir.actions.act_url",
            "url": f"https://wa.me/{numero}?text={quote(mensaje)}",
            "target": "new",
        }
