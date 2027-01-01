# -*- coding: utf-8 -*-
import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError

# Argüman adı, metinde {{ }} arasına yazılan addır; küçük harfle başlar, boşluk ve Türkçe karakter içermez.
NAME_PATTERN = re.compile(r'[a-z][a-z0-9_]*')


class McpPromptArgument(models.Model):
    """Bir hazır komutun, çalıştırılmadan önce kullanıcıdan istediği tek bir değer (dönem, müşteri adı...)."""
    _name = 'mcp.prompt.argument'
    _description = 'MCP Prompt Argument'
    _order = 'sequence, id'

    prompt_id = fields.Many2one(comodel_name='mcp.prompt', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(
        required=True, help="Name written between {{ }} in the prompt text: lowercase letters, digits and '_'.")
    description = fields.Char(help="Tells the user what to enter, e.g. 'Period, such as this week or last month'.")
    required = fields.Boolean(default=True, help="The prompt cannot run until the user fills this value.")

    _name_uniq = models.Constraint('unique(prompt_id, name)', "An argument can appear only once in a prompt.")

    @api.constrains('name')
    def _check_name(self):
        """Adın, istemcilerin ve metindeki {{ }} yerlerinin sorunsuz taşıyabildiği biçimde olmasını sağlar."""
        for argument in self:
            if not NAME_PATTERN.fullmatch(argument.name or ''):
                raise ValidationError(self.env._(
                    "The argument name '%s' is not valid: start with a lowercase letter and use only "
                    "lowercase letters without accents, digits and '_'.", argument.name))
