# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .mcp_card_layout import CARD_FIELD_TYPES


class McpCardLayoutField(models.Model):
    """Bir kart düzeninde gösterilen tek bir alan satırı; satırların sırası karttaki sırayı belirler."""
    _name = 'mcp.card.layout.field'
    _description = 'MCP Card Layout Field'
    _rec_name = 'field_id'
    _order = 'sequence, id'

    layout_id = fields.Many2one(comodel_name='mcp.card.layout', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    field_id = fields.Many2one(
        comodel_name='ir.model.fields', string="Field", required=True, ondelete='cascade',
        domain=[('ttype', 'in', CARD_FIELD_TYPES)])

    @api.constrains('field_id')
    def _check_binary_is_image(self):
        """İkili (binary) alanlardan yalnızca resim alanlarının (fields.Image) karta konmasına izin verir.

        Alan seçicide tür süzgeci resim ile düz dosyayı ayıramaz (ikisi de 'binary'); düz bir dosya
        kartta çizilemeyeceği için burada reddedilir.
        """
        for line in self.filtered(lambda line: line.field_id.ttype == 'binary'):
            field = self.env[line.field_id.model]._fields.get(line.field_id.name)
            if not isinstance(field, fields.Image):
                raise ValidationError(self.env._(
                    "Field %(field)s is a file, not an image: only image fields can be shown on a card.",
                    field=line.field_id.field_description))
