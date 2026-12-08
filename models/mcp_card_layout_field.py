# -*- coding: utf-8 -*-
from odoo import fields, models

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
