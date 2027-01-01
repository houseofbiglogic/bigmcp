# -*- coding: utf-8 -*-
import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .mcp_server import McpInvalidParams

# Komut metnindeki doldurulacak yerler: {{ donem }}. Adın çevresindeki boşluklar önemsizdir.
PLACEHOLDER_PATTERN = re.compile(r'\{\{\s*(.*?)\s*\}\}')
# Komut kodunda izin verilen biçim. Bazı istemciler kodu doğrudan komut satırı komutuna çevirir
# (Claude Code: /mcp__odoo__haftalik-satis-ozeti); boşluk ve Türkçe karakter orada yazılamaz.
CODE_PATTERN = re.compile(r'[a-zA-Z0-9_-]{1,64}')
# Kullanıcının boş bıraktığı isteğe bağlı argümanın yerine metne yazılan ifade: cümle yarım kalmaz ve asistan
# bilginin bilerek verilmediğini anlar.
NOT_SPECIFIED = "(not specified)"


class McpPrompt(models.Model):
    """Kullanıcının Claude gibi bir MCP istemcisinde listeden seçip çalıştırdığı hazır komut.

    Yönetici sık sorulan bir işi ("Haftalık satış özeti" gibi) bir kez iyi yazar; kullanıcılar her seferinde
    aynı isteği yazmak yerine komutu seçer. Komut seçilince metni, kullanıcının kendi mesajı olarak sohbete
    gelir; asistan işi yine MCP araçlarıyla, o kullanıcının Odoo yetkileriyle yapar. Yani bir komut kimseye
    fazladan yetki vermez. Komutları bütün MCP kullanıcıları görür, yalnızca MCP Admin düzenler.
    """
    _name = 'mcp.prompt'
    _description = 'MCP Prompt'
    _order = 'sequence, id'

    name = fields.Char(string="Title", required=True, help="Shown to the user in the assistant's list of prompts.")
    code = fields.Char(
        compute='_compute_code', store=True, readonly=False, precompute=True, required=True, copy=False,
        help="Unique technical name; some assistants use it as a slash command. "
             "Letters without accents, digits, '-' and '_' only.")
    sequence = fields.Integer(default=10)
    description = fields.Char(help="One sentence telling the user what the prompt does.")
    content = fields.Text(
        string="Prompt Text", required=True,
        help="The message sent to the assistant on the user's behalf. "
             "Write {{ name }} where the value of an argument belongs.")
    argument_ids = fields.One2many(
        comodel_name='mcp.prompt.argument', inverse_name='prompt_id', string="Arguments", copy=True,
        help="Values the assistant asks the user for before running the prompt.")

    _code_uniq = models.Constraint('unique(code)', "Another prompt already uses this code.")

    @api.depends('name')
    def _compute_code(self):
        """Kodu boş olan komutun kodunu başlığından üretir ("Haftalık satış özeti" -> "haftalik-satis-ozeti").

        Dolu bir kod başlık değişse de korunur: kullanıcılar komutu Claude Code'da bu kodla çağırır.
        """
        for prompt in self:
            if not prompt.code:
                prompt.code = self.env['ir.http']._slugify(prompt.name or '', max_length=64)

    @api.constrains('code')
    def _check_code(self):
        """Kodun yalnızca her istemcide yazılabilen karakterlerden oluşmasını sağlar (bkz. CODE_PATTERN)."""
        for prompt in self:
            if not CODE_PATTERN.fullmatch(prompt.code or ''):
                raise ValidationError(self.env._(
                    "The code '%s' is not valid: use 1 to 64 letters without accents, digits, '-' or '_'.", prompt.code))

    @api.constrains('content', 'argument_ids')
    def _check_placeholders(self):
        """Metindeki {{ }} yerleri ile argüman satırlarının birebir eşleşmesini sağlar.

        Yazım hatası olan bir yer hiç doldurulamaz, metinde yeri olmayan bir argüman ise kullanıcıya boşuna
        sorulurdu. İkisi de kullanıcıda değil, komutu kaydederken yöneticide hata verir.
        """
        for prompt in self:
            placeholders = set(PLACEHOLDER_PATTERN.findall(prompt.content))
            arguments = set(prompt.argument_ids.mapped('name'))
            if undeclared := placeholders - arguments:
                raise ValidationError(self.env._(
                    "Add these placeholders of the prompt text to the arguments: %s", ", ".join(sorted(undeclared))))
            if unused := arguments - placeholders:
                raise ValidationError(self.env._(
                    "These arguments are not used in the prompt text: %(names)s. Write e.g. %(example)s where the value belongs.",
                    names=", ".join(sorted(unused)), example="{{ %s }}" % min(unused)))

    def copy_data(self, default=None):
        """Kopyanın başlığına "(copy)" ekler; kod başlıktan üretildiği ve benzersiz olduğu için aynı başlık kaydedilemezdi."""
        vals_list = super().copy_data(default)
        if 'name' in (default or {}):
            return vals_list
        return [dict(vals, name=self.env._("%s (copy)", prompt.name)) for prompt, vals in zip(self, vals_list)]

    @api.model
    def _prompt_definitions(self):
        """Bütün komutları MCP'nin prompts/list biçiminde döndürür: kod, başlık, açıklama ve istenecek argümanlar.

        Komutun metni listede yer almaz; istemci onu kullanıcı komutu seçince prompts/get ile ister.
        """
        return [{
            'name': prompt.code,
            'title': prompt.name,
            **({'description': prompt.description} if prompt.description else {}),
            'arguments': [{
                'name': argument.name,
                **({'description': argument.description} if argument.description else {}),
                'required': argument.required,
            } for argument in prompt.argument_ids],
        } for prompt in self.search([])]

    @api.model
    def _get_prompt(self, code, arguments):
        """Kodu verilen komutu, argümanları yerine konmuş olarak MCP'nin prompts/get biçiminde döndürür.

        'arguments', kullanıcının istemcide doldurduğu {ad: metin} sözlüğüdür. Bilinmeyen kod ya da boş
        bırakılmış zorunlu argüman McpInvalidParams fırlatır ve istemciye -32602 hatası olarak döner.
        """
        prompt = self.search([('code', '=', code)])
        if not prompt:
            raise McpInvalidParams(f"Unknown prompt: {code}")
        return {
            **({'description': prompt.description} if prompt.description else {}),
            'messages': [{'role': 'user', 'content': {'type': 'text', 'text': prompt._render_content(arguments)}}],
        }

    def _render_content(self, arguments):
        """Komut metnindeki {{ }} yerlerine argümanların değerlerini yazar.

        Değer olduğu gibi yerleştirilir, içinde {{ }} geçse bile yeniden işlenmez. Boş bırakılan isteğe bağlı
        argümanın yerine NOT_SPECIFIED yazılır; zorunlu argüman boşsa McpInvalidParams fırlatılır.
        """
        self.ensure_one()
        values = {name: str(value).strip() for name, value in arguments.items() if value is not None}
        missing = [argument.name for argument in self.argument_ids if argument.required and not values.get(argument.name)]
        if missing:
            raise McpInvalidParams(f"Missing required prompt arguments: {', '.join(missing)}")
        return PLACEHOLDER_PATTERN.sub(lambda match: values.get(match[1]) or NOT_SPECIFIED, self.content)
