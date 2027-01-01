# -*- coding: utf-8 -*-
from odoo import fields, models

from .mcp_server import BLOCKED_MODELS_PARAM, DEFAULT_CACHE_TTL_MINUTES


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    bigmcp_cache_ttl_minutes = fields.Integer(
        string="MCP Cache Duration (minutes)",
        config_parameter='bigmcp.cache_ttl_minutes',
        default=DEFAULT_CACHE_TTL_MINUTES,
        help="How long MCP clients may reuse the tool list and the server instructions (global notes) "
             "before asking again. A new global note reaches the assistant after at most this delay. "
             "Empty or 0 restores the default.")
    bigmcp_allowed_origins = fields.Char(
        string="MCP Allowed Origins",
        config_parameter='bigmcp.allowed_origins',
        default='*',
        help="Browser origins allowed to call /mcp: '*' (the default) allows any, otherwise a comma separated "
             "list such as https://claude.ai. Odoo's own address is always allowed. "
             "Requests without an Origin header (server to server) are never blocked.")
    bigmcp_blocked_model_ids = fields.Many2many(
        comodel_name='ir.model', relation='bigmcp_settings_blocked_model_rel',
        column1='settings_id', column2='model_id', string="MCP Blocked Models",
        default=lambda self: self.env['ir.model'].search(
            [('model', 'in', list(self.env['mcp.server']._blocked_models()))]),
        help="Models MCP clients cannot reach at all, whatever the user's access rights: they are left out of "
             "the model list and every tool refuses them. Also applies to the in-Odoo AI assistant.")

    def set_values(self):
        """Ayarlar kaydedilirken kapalı modelleri sistem parametresine teknik adlarıyla yazar.

        Many2many alanı config_parameter ile doğrudan saklanamadığı için liste BLOCKED_MODELS_PARAM
        parametresine virgüllü teknik adlar olarak yazılır; ekran açılırken alanın default'u aynı
        parametreden okunur. Kayıt kimlikleri yerine teknik adlar saklanır, çünkü kimlikler veritabanından
        veritabanına değişir. Liste boşaltılırsa parametre silinmez, boş metin olarak kalır; silinseydi
        bir sonraki modül güncellemesinde başlangıç listesi (data/ir_config_parameter_data.xml) geri gelirdi.
        """
        super().set_values()
        self.env['ir.config_parameter'].sudo().set_param(
            BLOCKED_MODELS_PARAM, ','.join(self.bigmcp_blocked_model_ids.mapped('model')))
