# -*- coding: utf-8 -*-
from odoo import api, fields, models

from .mcp_server import TOOL_METHODS, _json_dumps, _mask_arguments

# Kayıtta saklanan araç sonucu metninin en fazla uzunluğu: değiştiren çağrıların sonucu genellikle kısadır
# (True, yeni kaydın kimliği, hata mesajı); sınır, beklenmedik büyük bir sonucun tabloyu şişirmesini önler.
RESULT_MAX_LENGTH = 2000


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
        okunur: call_method ve odoo_action ikisini de taşır. Yöntem adı almayan araçlarda (create_records...)
        çalıştırdıkları ORM yöntemi yazılır; böylece ör. bütün silmeler hangi araçla yapılırsa yapılsın "unlink" görünür.
        """
        text = "\n".join(block.get('text', '') for block in result.get('content', []) if block.get('type') == 'text')
        return self.create({
            'user_id': self.env.uid,
            'tool': tool,
            'model': arguments.get('model'),
            'method': arguments.get('method') or TOOL_METHODS.get(tool),
            'arguments': _json_dumps(_mask_arguments(arguments)),
            'is_error': bool(result.get('isError')),
            'result': text[:RESULT_MAX_LENGTH],
        })
