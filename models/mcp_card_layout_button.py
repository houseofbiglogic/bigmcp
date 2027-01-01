# -*- coding: utf-8 -*-
import ast

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class McpCardLayoutButton(models.Model):
    """Bir kart düzenindeki tek bir buton: kayıt üzerinde çalıştırılacak yöntem, etiketi ve görünme koşulu.

    Buton, gömülü kart ekranında tıklandığında odoo_action aracı üzerinden yöntemi kullanıcının
    kendi yetkileriyle çalıştırır. Yalnızca burada tanımlı yöntemler çalıştırılabilir. Yöntem yerine, bilgi isteyen
    bir Odoo penceresinin dış kimliği de yazılabilir; pencere kartın içinde açılır (mcp.wizard).
    """
    _name = 'mcp.card.layout.button'
    _description = 'MCP Card Layout Button'
    _rec_name = 'label'
    _order = 'sequence, id'

    layout_id = fields.Many2one(comodel_name='mcp.card.layout', required=True, ondelete='cascade', index=True)
    # Formdaki domain düzenleyicisinin hangi model üzerinde çalışacağını bilmesi için gerekir.
    model_name = fields.Char(related='layout_id.model_name')
    sequence = fields.Integer(default=10)
    method = fields.Char(
        required=True,
        help="Technical name of the public method the button runs on the record, e.g. action_confirm, or the "
             "external ID of the window it opens, e.g. crm.crm_lead_lost_action.")
    label = fields.Char(required=True, translate=True)
    domain = fields.Char(
        string="Visible On", default='[]',
        help="The button is offered only on records matching this filter; empty shows it on every record.")

    @api.constrains('domain')
    def _check_domain(self):
        """Görünme koşulunun, düzenin modelinde gerçekten uygulanabilen bir domain olduğunu doğrular.

        Bozuk bir koşul kart çizilirken hata verip bütün ekranı düşürürdü; bu yüzden kaydederken yakalanır.
        """
        for button in self:
            try:
                self.env[button.model_name].sudo()._search(button._domain())
            except Exception as exc:  # noqa: BLE001 - her türlü bozuk domain aynı mesajla reddedilir
                raise ValidationError(self.env._(
                    "The filter of button %(label)s is not valid: %(error)s",
                    label=button.label, error=exc)) from exc

    def _domain(self):
        """Görünme koşulunu metinden domain listesine çevirir; boş koşul her kaydı kapsar."""
        self.ensure_one()
        return ast.literal_eval(self.domain or '[]')
