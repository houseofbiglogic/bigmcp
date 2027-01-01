# -*- coding: utf-8 -*-
import os

from odoo import http
from odoo.http import request
from odoo.tools import file_path

from odoo.addons.bigmcp.models.mcp_server import A2UI_META_KEY, UI_RESOURCE_FILE, _json_dumps

# Önizlemede gösterilen kayıt sayısı: düzenin nasıl göründüğünü anlamak için birkaç kart yeterlidir.
PREVIEW_RECORDS = 5


class McpCardPreview(http.Controller):
    """Bir kart düzeninin Claude'da nasıl görüneceğini Odoo içinde gösteren önizleme sayfası."""

    @http.route('/bigmcp/card_preview/<int:layout_id>', type='http', auth='user')
    def card_preview(self, layout_id):
        """Düzenin modelindeki ilk kayıtları, gömülü kart ekranının aynısıyla çizen sayfayı döndürür.

        Kart düzeni formundaki "Preview" butonu yeni sekmede açar. Sayfa, asistanın kullandığı HTML
        uygulamasını (static/a2ui/index.html) bir iframe'e yükler ve ona host gibi davranarak odoo_show
        aracının gerçek sonucunu verir; böylece görünen ekran Claude'dakiyle aynıdır. Veri, sayfayı açan
        kullanıcının dili, yetkileri ve kayıt kurallarıyla üretilir. Düzeni okuma hakkı olmayan kullanıcı
        (MCP Admin dışındakiler) erişim hatası alır; olmayan bir düzen 404 döndürür.
        """
        layout = request.env['mcp.card.layout'].browse(layout_id).exists()
        if not layout:
            raise request.not_found()
        layout.check_access('read')
        result = request.env['mcp.server']._tool_odoo_show(layout.model_name, limit=PREVIEW_RECORDS)
        # Tarayıcı statik dosyaları bir hafta saklar. Adres dosyanın değişme zamanını taşır; yoksa güncellemeden sonra
        # eski uygulama yeni veriyi çizmeye çalışır ve tanımadığı bileşenleri boş bırakır.
        version = int(os.path.getmtime(file_path(UI_RESOURCE_FILE)))
        return request.render('bigmcp.card_preview', {
            'layout': layout,
            'view_url': f'/{UI_RESOURCE_FILE}?v={version}',
            'messages': _json_dumps(result['_meta'][A2UI_META_KEY]),
        })
