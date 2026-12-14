# -*- coding: utf-8 -*-
import re

from odoo import api, fields, models

from .mcp_server import _json_dumps

# Kayıtta saklanan araç sonucu metninin en fazla uzunluğu: değiştiren çağrıların sonucu genellikle kısadır
# (True, yeni kaydın kimliği, hata mesajı); sınır, beklenmedik büyük bir sonucun tabloyu şişirmesini önler.
RESULT_MAX_LENGTH = 2000
# Adı bu desene uyan argüman anahtarlarının değeri kayda "***" olarak yazılır (ör. kullanıcı şifresi değiştiren
# bir write çağrısı); kayıtları okuyan yönetici şifreyi görmemelidir.
SECRET_KEY_PATTERN = re.compile(r'password|secret|token|api_key', re.IGNORECASE)


def _mask_secrets(value):
    """Sözlük ve listelerin içinde, anahtarı SECRET_KEY_PATTERN'e uyan değerleri "***" ile değiştirerek kopyalar."""
    if isinstance(value, dict):
        return {key: '***' if isinstance(key, str) and SECRET_KEY_PATTERN.search(key) else _mask_secrets(item)
                for key, item in value.items()}
    if isinstance(value, list):
        return [_mask_secrets(item) for item in value]
    return value


class McpChangeLog(models.Model):
    """MCP araçlarıyla yapılan ya da denenen, veri değiştirebilecek her çağrının kaydı.

    Odoo'nun kendi geçmişinde yalnızca değişikliği yapan kullanıcı görünür; değişikliğin bir asistan
    üzerinden (Claude gibi bir MCP istemcisi ya da Odoo içindeki bigai) yapıldığı anlaşılmaz. Bu kayıt onu
    gösterir: kim, ne zaman, hangi araçla, hangi modelde, hangi yöntemi, hangi argümanlarla çağırdı ve
    sonuç ne oldu. Okuma çağrıları kaydedilmez. Kayıtları yalnızca kod oluşturur (mcp.server._call_tool,
    sudo ile); kullanıcılar, MCP Admin dahil, yalnızca okuyabilir, değiştiremez ve silemez.
    """
    _name = 'mcp.change.log'
    _description = 'MCP Change Log'
    _order = 'id desc'
    _rec_name = 'method'

    user_id = fields.Many2one(comodel_name='res.users', string="User", readonly=True, index=True)
    tool = fields.Char(string="Tool", required=True, readonly=True)
    model = fields.Char(string="Model", readonly=True, index=True)
    method = fields.Char(string="Method", readonly=True)
    arguments = fields.Text(string="Arguments", readonly=True,
                            help="Arguments of the call as JSON; values of password, secret and token keys are masked.")
    is_error = fields.Boolean(string="Failed", readonly=True,
                              help="The call was refused or raised an error; nothing was changed.")
    result = fields.Text(string="Result", readonly=True)

    @api.model
    def _log_call(self, tool, arguments, result):
        """Bir araç çağrısını ve MCP sonucunu kaydeder; mcp.server._call_tool, veri değiştirebilecek her çağrıdan sonra sudo ile çağırır.

        Kullanıcı self.env.uid'dir (sudo kullanıcıyı değiştirmez). Argümanlardaki gizli değerler
        maskelenir; sonuç metni RESULT_MAX_LENGTH karakterde kesilir. Model ve yöntem adları argümanlardan
        okunur: call_method ve odoo_action ikisini de taşır.
        """
        text = "\n".join(block.get('text', '') for block in result.get('content', []) if block.get('type') == 'text')
        return self.create({
            'user_id': self.env.uid,
            'tool': tool,
            'model': arguments.get('model'),
            'method': arguments.get('method'),
            'arguments': _json_dumps(_mask_secrets(arguments)),
            'is_error': bool(result.get('isError')),
            'result': text[:RESULT_MAX_LENGTH],
        })
