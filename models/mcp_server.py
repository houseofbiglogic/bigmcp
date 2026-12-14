# -*- coding: utf-8 -*-
import inspect
import json
import logging
import re

from odoo import models
from odoo.exceptions import AccessError, UserError
from odoo.modules.module import get_manifest
from odoo.service.model import call_kw, get_public_method
from odoo.tools import file_open, json_default

from odoo.addons.api_doc.controllers.api_doc import is_public_method, parse_signature

_logger = logging.getLogger(__name__)

# Attributes of fields_get() worth sending to an assistant; falsy values are dropped.
FIELD_ATTRIBUTES = ('type', 'string', 'help', 'required', 'readonly', 'relation', 'selection')
# How long clients may reuse server/discover and tools/list results when 'bigmcp.cache_ttl_minutes' is not set.
DEFAULT_CACHE_TTL_MINUTES = 10
# Generic ORM methods that never change data; with @api.readonly they tell which call_method calls are harmless.
READ_ONLY_METHODS = frozenset({
    'read', 'search', 'search_read', 'search_count', 'name_search',
    'default_get', 'fields_get', 'read_group', 'formatted_read_group', 'get_metadata',
    'web_read', 'web_search_read', 'get_views',
})
# Tools whose schema is exact enough for Claude's strict tool use; call_method takes free-form kwargs and stays out.
STRICT_TOOLS = frozenset({'list_models', 'describe_model', 'describe_method', 'search_read'})
# Context keys an assistant may pass to search_read; a closed set keeps the schema strict.
CONTEXT_SCHEMA = {
    "type": "object",
    "description": "Extra context keys. Pass {'active_test': false} to include archived records, only when the user explicitly asks for them.",
    "properties": {
        "lang": {"type": "string", "description": "Language code for translated values, e.g. 'tr_TR'."},
        "tz": {"type": "string"},
        "active_test": {"type": "boolean"},
        "bin_size": {"type": "boolean"},
        "allowed_company_ids": {"type": "array", "items": {"type": "integer"}},
    },
    "required": [],
    "additionalProperties": False,
}
# One value of a domain triplet: scalars or a flat list of ids/strings, typed without recursion for strict mode.
DOMAIN_VALUE_SCHEMA = {"anyOf": [
    {"type": "string"}, {"type": "number"}, {"type": "boolean"}, {"type": "null"},
    {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "number"}]}},
]}
# An Odoo domain: prefix operators ('&', '|', '!') and [field, operator, value] triplets.
DOMAIN_SCHEMA = {
    "type": "array",
    "default": [],
    "description": "Odoo domain, e.g. [['customer_rank', '>', 0], ['country_id.code', '=', 'TR']].",
    "items": {"anyOf": [{"type": "string"}, {"type": "array", "items": DOMAIN_VALUE_SCHEMA}]},
}

# MCP Apps: Claude'un sandbox iframe içinde açtığı tek dosyalık HTML uygulamasının kaynak adresi ve MIME türü.
# Adres modül sürümünü taşır: Claude HTML'i adrese göre önbelleğe alır ve aynı adresi yeniden okumaz,
# bu yüzden her sürüm yeni bir adres ilan eder. Önceki sürümlerin adresleri de okunmaya devam eder
# (UI_RESOURCE_PATTERN): sürümü ne olursa olsun "records.html" ve ilk sürümlerin "a2ui..." adresleri.
UI_RESOURCE_URI = f"ui://bigmcp/{get_manifest('bigmcp')['version']}/records.html"
UI_RESOURCE_PATTERN = re.compile(r"ui://bigmcp/(a2ui[\w.-]*|[\w.]+/records\.html)")
UI_MIME_TYPE = "text/html;profile=mcp-app"
# Arayüz araçlarının sonucunda A2UI mesajlarını taşıyan _meta anahtarı. Mesajlar structuredContent'e konmaz:
# MCP'ye göre structuredContent modele yönelik bir veridir ve bazı host'lar (MCPJam) onu, base64 resimler dahil,
# modelin bağlamına koyar. _meta ise protokolün yan bilgi alanıdır; host'lar onu modele vermez.
A2UI_META_KEY = "bigmcp/a2ui"
# Uygulamanın derlenmiş hali; kaynağı a2ui_app/ klasöründedir ve "npm run build" ile buraya üretilir.
UI_RESOURCE_FILE = "bigmcp/static/a2ui/index.html"
# odoo_show tek çağrıda en fazla bu kadar kayıt gösterir: kart ekranı uzun listeler için değildir ve
# sonuç boyutu sınırsız büyümemelidir.
MAX_SHOWN_RECORDS = 50
# MCP istemcilerine kapatılan modellerin teknik adlarını virgülle ayrılmış olarak tutan sistem parametresi. Ayarlar
# ekranındaki "MCP Blocked Models" alanı buraya yazar; başlangıç listesi data/ir_config_parameter_data.xml'dedir.
BLOCKED_MODELS_PARAM = "bigmcp.blocked_models"

INSTRUCTIONS = """You are connected to an Odoo ERP through its ORM.
Workflow: list_models -> describe_model -> (describe_method) -> search_read / call_method.
Every model supports the standard ORM methods even when describe_model does not list them:
search_read, search_count, read, create, write, unlink, name_search, default_get, copy,
formatted_read_group, fields_get. Domains are lists of [field, operator, value] triplets combined
with prefix operators '&', '|', '!'. Relational fields are written as ids; x2many fields
use command tuples such as [4, id], [3, id], [6, 0, [ids]], [0, 0, {values}].
For counts, totals and rankings never add up search_read rows, they stop at 'limit': call
search_count, or formatted_read_group with kwargs such as {"domain": [...],
"groupby": ["partner_id", "date_order:month"], "aggregates": ["amount_total:sum", "__count"]}.
All calls run as the authenticated Odoo user: access rights and record rules apply."""

TOOLS = [
    {
        "name": "list_models",
        "title": "List models",
        "description": "Every model the current user can read, grouped by the module that defines it: {module: {model: label}}. "
                       "All matches are returned, there is no limit: narrow the list with 'query' and/or 'module'. "
                       "When a business term finds nothing, try another word or list the whole module "
                       "(e.g. invoices are 'account.move', labelled 'Journal Entry').",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Substring matched against the technical name (e.g. 'sale.order') and the label."},
                "module": {"type": "string", "description": "Technical module name as shown in the result keys, e.g. 'sale': only the models that module defines."},
            },
            "required": [],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "describe_model",
        "title": "Describe model",
        "description": "Fields (type, label, relation, selection) and public methods of a model, plus the administrator notes attached to it. "
                       "Without 'fields' every field is listed without its help text. "
                       "Fields marked searchable=false are computed on the fly: they can be read but not filtered, sorted or grouped on.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string", "description": "Technical model name, e.g. 'res.partner'."},
                "fields": {"type": "array", "items": {"type": "string"}, "description": "Only describe these fields, help text included."},
                "include_fields": {"type": "boolean", "default": True},
                "include_methods": {"type": "boolean", "default": True},
                "include_orm_methods": {"type": "boolean", "default": False, "description": "Also list the generic ORM methods every model inherits."},
            },
            "required": ["model"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "describe_method",
        "title": "Describe method",
        "description": "Signature, parameters, docstring and administrator notes of one public method.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string"},
                "method": {"type": "string"},
            },
            "required": ["model", "method"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "search_read",
        "title": "Search and read records",
        "description": "Search records with an Odoo domain and return {total, records}: 'total' counts every record matching the domain, "
                       "'records' holds one page of them with the requested fields (see 'limit' and 'offset'). "
                       "Archived records are left out. Binary fields come back as their size, not their content.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string"},
                "domain": DOMAIN_SCHEMA,
                "fields": {"type": "array", "items": {"type": "string"}, "description": "Fields to return; defaults to display_name only."},
                "limit": {"type": "integer", "default": 80},
                "offset": {"type": "integer", "default": 0},
                "order": {"type": "string", "description": "e.g. 'create_date desc'."},
                "context": CONTEXT_SCHEMA,
            },
            "required": ["model"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "call_method",
        "title": "Call a model method",
        "description": "Call any public method of a model: create, write, unlink, action_confirm, ... "
                       "Pass record ids in 'ids' for record methods; leave it empty for model-level methods such as create or default_get. "
                       "Recordset results are returned as ids. Read-only methods such as read return binary fields as their size; "
                       "pass context {'bin_size': false} to get the base64 content.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string"},
                "method": {"type": "string"},
                "ids": {"type": "array", "items": {"type": "integer"}, "default": []},
                "args": {"type": "array", "items": {}, "default": [], "description": "Positional arguments after the recordset."},
                "kwargs": {"type": "object", "default": {}},
                "context": {"type": "object", "default": {}, "description": "Extra context keys, e.g. {'lang': 'tr_TR'}."},
            },
            "required": ["model", "method"],
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True},
    },
    {
        "name": "odoo_show",
        "title": "Show records",
        "description": "Show records to the user as interactive cards in an embedded view, with action buttons "
                       "where the model has them (e.g. Confirm on quotations). Use it when the user wants to see or act on records; "
                       "use search_read when you only need the data yourself. The result also summarizes what is displayed.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string", "description": "Technical model name, e.g. 'sale.order'."},
                "domain": DOMAIN_SCHEMA,
                "limit": {"type": "integer", "default": 10, "maximum": MAX_SHOWN_RECORDS},
                "order": {"type": "string", "description": "e.g. 'create_date desc'."},
            },
            "required": ["model"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
        # Uygulama da çağırabilir ("app"): ekran verisini alamayan iframe aracı aynı argümanlarla kendisi yineler.
        # Düz "ui/resourceUri" anahtarı, yalnızca eski biçimi okuyan host'lar için tekrarlanır.
        "_meta": {"ui": {"resourceUri": UI_RESOURCE_URI, "visibility": ["model", "app"]},
                  "ui/resourceUri": UI_RESOURCE_URI},
    },
    {
        "name": "odoo_action",
        "title": "Run a record action",
        "description": "Run one of the buttons offered on a record card and return the refreshed card. Called by the embedded view only.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string"},
                "res_id": {"type": "integer"},
                "method": {"type": "string"},
            },
            "required": ["model", "res_id", "method"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
]
TOOLS_BY_NAME = {tool['name']: tool for tool in TOOLS}


class McpInvalidParams(Exception):
    """Raised when tools/call names an unknown tool or omits a required argument."""


def _json_dumps(value):
    """Serialize a tool result without whitespace; dates become strings and anything unknown falls back to str()."""
    return json.dumps(value, default=json_default, ensure_ascii=False, separators=(',', ':'))


class McpServer(models.AbstractModel):
    _name = 'mcp.server'
    _description = 'MCP Server'

    # ------------------------------------------------------------------
    # Protocol-facing helpers used by the controller
    # ------------------------------------------------------------------
    def _instructions(self):
        """Server instructions sent at initialize: the static workflow text plus every global note."""
        return INSTRUCTIONS + self._notes_section()

    def _notes_section(self):
        """The global administrator notes as a prompt section; empty when there are none.

        Kept apart from the static text so a caller can cache the static part separately: notes change, the workflow does not.
        """
        notes = self.env['mcp.note']._notes_text()
        return f"\n\nNotes from the administrator:\n{notes}" if notes else ""

    def _tool_definitions(self):
        """Tool list advertised by tools/list."""
        return TOOLS

    def _anthropic_tools(self):
        """The same tools in Claude Messages API shape: name, description, input_schema, strict where the schema allows it."""
        return [{
            'name': tool['name'],
            'description': tool['description'],
            'input_schema': tool['inputSchema'],
            **({'strict': True} if tool['name'] in STRICT_TOOLS else {}),
        # Arayüz araçları (_meta.ui) bir MCP Apps host'u gerektirir; Messages API çağıranı bunları çizemez.
        } for tool in self._tool_definitions() if 'ui' not in tool.get('_meta', {})]

    def _is_readonly_call(self, model, method):
        """Whether call_method with this model and method cannot change data: a generic read method or one flagged @api.readonly."""
        if method in READ_ONLY_METHODS:
            return True
        return model in self.env and self._is_readonly_method(self.env[model], method)

    def _call_tool(self, name, arguments):
        """Validate the arguments, run the tool inside a savepoint and wrap the outcome as an MCP result."""
        tool = TOOLS_BY_NAME.get(name)
        if tool is None:
            raise McpInvalidParams(f"Unknown tool: {name}")
        missing = [k for k in tool['inputSchema'].get('required', []) if k not in arguments]
        if missing:
            raise McpInvalidParams(f"Missing required arguments: {', '.join(missing)}")
        _logger.info("MCP tool %s by uid %s: %s", name, self.env.uid, arguments)
        may_change = False
        try:
            may_change = self._may_change_data(name, arguments)
            with self.env.cr.savepoint():
                if may_change:
                    self._check_write_allowed(name)
                result = getattr(self, f"_tool_{name}")(**arguments)
        except Exception as exc:  # noqa: BLE001 - the assistant must see the error text
            _logger.info("MCP tool %s failed: %s", name, exc)
            result = {"content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}], "isError": True}
        else:
            # Arayüz araçları sonucun tamamını kendileri kurar: model için metin (content) ve
            # iframe uygulaması için A2UI mesajları (_meta içinde, A2UI_META_KEY anahtarıyla).
            if 'ui' not in tool.get('_meta', {}):
                result = {"content": [{"type": "text", "text": _json_dumps(result)}]}
        if may_change:
            # Kayıt aracın savepoint'inin dışında yazılır: araç hata verip geri alınsa da deneme kayıtta kalır.
            self.env['mcp.change.log'].sudo()._log_call(name, arguments, result)
        return result

    def _may_change_data(self, name, arguments):
        """Bir araç çağrısının veri değiştirebilip değiştiremeyeceğini döndürür.

        Okuma araçları (annotations.readOnlyHint) hiçbir zaman değiştirmez. call_method yalnızca okuma
        yöntemlerinde (genel ORM okumaları ve @api.readonly yöntemleri, bkz. _is_readonly_call) okuma
        sayılır; kart butonlarını çalıştıran odoo_action her zaman değiştirebilir sayılır. _call_tool bu
        sonuca göre salt okunur kullanıcıyı durdurur (_check_write_allowed) ve çağrıyı mcp.change.log'a yazar.
        """
        if TOOLS_BY_NAME[name]['annotations'].get('readOnlyHint'):
            return False
        return not (name == 'call_method' and self._is_readonly_call(arguments['model'], arguments['method']))

    def _is_readonly_user(self):
        """Bağlanan kullanıcının MCP erişiminin salt okunur olup olmadığını döndürür.

        Salt okunur kullanıcı, MCP Read-only grubunda olup MCP User grubunda olmayandır (MCP User ve MCP Admin
        bu grubu kapsar). Hiçbir MCP grubunda olmayan kullanıcı salt okunur sayılmaz: bigai gibi araçları
        doğrudan çağıran modüllerin kullanıcıları bigmcp grubunda olmak zorunda değildir ve onların
        davranışı değişmemelidir. /mcp uç noktasına ise grubu olmayan kullanıcı zaten giremez.
        """
        user = self.env.user
        return user.has_group('bigmcp.group_readonly') and not user.has_group('bigmcp.group_user')

    def _check_write_allowed(self, name):
        """Salt okunur kullanıcının veri değiştirebilecek bir araç çağrısını reddeder.

        _call_tool yalnızca veri değiştirebilecek çağrılar için çağırır (_may_change_data). Kural Odoo erişim
        haklarının üstüne eklenir: kullanıcının Odoo'da yazma hakkı olsa bile MCP üzerinden yazamaz. Aynı API
        anahtarıyla XML-RPC'den yapılan çağrıları kapsamaz; yalnızca MCP araçlarını sınırlar.
        """
        if not self._is_readonly_user():
            return
        raise AccessError(self.env._(
            "Your MCP access is read-only, so %(tool)s was not run: it may change data. "
            "Use reading tools and methods only, or ask an administrator for the MCP User role.",
            tool=name))

    def _blocked_models(self):
        """Yöneticinin MCP istemcilerine kapattığı modellerin teknik adlarını küme olarak döndürür.

        Liste BLOCKED_MODELS_PARAM sistem parametresinden okunur; boş ya da hiç olmayan parametre boş küme
        demektir. Parametre sudo ile okunur, çünkü salt okunur ya da yönetici olmayan kullanıcılar da bu
        kısıtlamaya tabidir.
        """
        value = self.env['ir.config_parameter'].sudo().get_param(BLOCKED_MODELS_PARAM) or ''
        return {name.strip() for name in value.split(',') if name.strip()}

    def _resource_definitions(self):
        """resources/list ile ilan edilen kaynaklar: yalnızca A2UI ekranlarını çizen MCP Apps HTML uygulaması."""
        return [{
            "uri": UI_RESOURCE_URI,
            "name": "bigmcp-a2ui",
            "title": "Odoo records view",
            "description": "Embedded view that renders Odoo records and their action buttons.",
            "mimeType": UI_MIME_TYPE,
        }]

    def _read_resource(self, uri):
        """resources/read cevabı: derlenmiş tek dosyalık HTML uygulamasını metin olarak döndürür.

        Host bu HTML'i sandbox iframe içinde açar. Önceki sürümlerin adresleri de kabul edilir (hepsi güncel
        uygulamayı döndürür), böylece eski bir araç listesini tutan istemci kırılmaz.
        Bilinmeyen bir adres istenirse McpInvalidParams fırlatır.
        """
        if not UI_RESOURCE_PATTERN.fullmatch(uri):
            raise McpInvalidParams(f"Unknown resource: {uri}")
        with file_open(UI_RESOURCE_FILE) as html_file:
            return {"contents": [{"uri": uri, "mimeType": UI_MIME_TYPE, "text": html_file.read()}]}

    def _cache_hints(self):
        """Freshness hints of the cacheable results (server/discover, tools/list): the configured TTL, public scope as nothing in them is user specific."""
        # Settings drops the parameter when the field is emptied or set to 0: the default applies again.
        minutes = int(self.env['ir.config_parameter'].sudo().get_param(
            'bigmcp.cache_ttl_minutes', DEFAULT_CACHE_TTL_MINUTES))
        return {"ttlMs": max(minutes, 0) * 60000, "cacheScope": "public"}

    def _origin_allowed(self, origin, own_origin):
        """Whether a browser Origin may call /mcp: any by default ('*'), otherwise the configured list plus Odoo's own addresses."""
        allowed = self.env['ir.config_parameter'].sudo().get_param('bigmcp.allowed_origins', '*')
        allowed = {item.strip().rstrip('/').lower() for item in allowed.split(',') if item.strip()}
        if '*' in allowed:
            return True
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        own = {own_origin.rstrip('/').lower(), base_url.rstrip('/').lower()}
        return origin.rstrip('/').lower() in own | allowed

    # ------------------------------------------------------------------
    # Tools
    # ------------------------------------------------------------------
    def _tool_list_models(self, query=None, module=None):
        """Every model readable by the user that matches the query, as {defining module: {model: label}}.

        Models created from the interface belong to no module and are grouped under 'custom'.
        """
        domain = ['|', ('model', 'ilike', query), ('name', 'ilike', query)] if query else []
        result = {}
        blocked = self._blocked_models()
        for ir_model in self.env['ir.model'].sudo().search(domain, order='model'):
            if ir_model.model not in self.env or ir_model.model in blocked:
                continue
            Model = self.env[ir_model.model]
            defining_module = Model._original_module or 'custom'
            if module and module != defining_module:
                continue
            if Model.has_access('read'):
                result.setdefault(defining_module, {})[ir_model.model] = ir_model.name
        return result

    def _tool_describe_model(self, model, fields=None, include_fields=True, include_methods=True, include_orm_methods=False):
        """Field descriptions, public method signatures and the notes attached to the model."""
        Model = self._model(model)
        Model.check_access('read')
        Note = self.env['mcp.note']
        result = {
            'model': model,
            'name': self.env['ir.model']._get(model).name,
            'notes': Note._notes_text(model),
        }
        if include_fields:
            result['fields'] = self._describe_fields(Model, fields)
        if include_methods:
            result['methods'] = self._public_methods(Model, include_orm_methods)
            result['method_notes'] = Note._method_notes(model)
        return result

    def _tool_describe_method(self, model, method):
        """api_doc reflection of one public method plus the notes attached to it."""
        Model = self._model(model)
        get_public_method(Model, method)  # raises for private, unknown or unsafe names
        introducing = self._introducing_class(Model, method)
        info = parse_signature(getattr(introducing, method)).as_dict()
        info.update({
            'model': model,
            'method': method,
            'defined_in': introducing._name or 'core',
            'module': introducing._module or 'core',
            'notes': self.env['mcp.note']._notes_text(model, method),
        })
        return info

    def _tool_search_read(self, model, domain=None, fields=None, limit=80, offset=0, order=None, context=None):
        """One page of search_read with binaries as sizes, next to the number of records matching the domain.

        The total lets the assistant tell a complete result from a page cut at the limit. Without an
        explicit field list only display_name is returned.
        """
        Model = self._model(model).with_context(**{'bin_size': True, **(context or {})})
        domain = domain or []
        return {
            'total': Model.search_count(domain),
            'records': Model.search_read(domain, fields or ['display_name'], offset=offset, limit=limit, order=order),
        }

    def _tool_call_method(self, model, method, ids=None, args=None, kwargs=None, context=None):
        """Generic RPC call with the same semantics as Odoo's /json/2 endpoint."""
        Model = self._model(model)
        kwargs = dict(kwargs or {})
        context = dict(context or {})
        if self._is_readonly_method(Model, method):
            context.setdefault('bin_size', True)
        if context:
            # call_kw replaces the whole context: keep the caller's language, timezone and companies.
            kwargs['context'] = {**self.env.context, **context}
        args = list(args or [])
        if not getattr(get_public_method(Model, method), '_api_model', False):
            args.insert(0, list(ids or []))
        return call_kw(Model, method, args, kwargs)

    def _tool_odoo_show(self, model, domain=None, limit=10, order=None):
        """Kayıtları Claude'un içindeki iframe'de etkileşimli kartlar olarak gösterir (MCP Apps giriş aracı).

        Sonucun iki parçası vardır: modelin (Claude'un) ekranda ne gösterildiğini bilmesi için kısa bir
        JSON özeti (content) ve iframe uygulamasının çizeceği A2UI mesajları (_meta[A2UI_META_KEY]).
        A2UI mesajları bilerek content ya da structuredContent içine konmaz: ikisi de modelin bağlamına
        girebilir ve token harcar. Bazı host'lar (Claude Desktop, MCPJam) araç sonucunu iframe'e eksik
        iletir; o durumda iframe uygulaması bu aracı aynı argümanlarla kendisi yeniden çağırır ve veriyi
        o cevaptan alır.
        Model için düzen yoksa otomatik düzen burada oluşur (mcp.a2ui._layout). 'limit',
        MAX_SHOWN_RECORDS ile sınırlanır. Arama, çağıran kullanıcının erişim hakları ve kayıt
        kurallarıyla yapılır.
        """
        self = self._with_user_locale()
        Model = self._model(model)
        domain = domain or []
        records = Model.search(domain, limit=max(1, min(limit, MAX_SHOWN_RECORDS)), order=order)
        total = Model.search_count(domain)
        A2ui = self.env['mcp.a2ui']
        layout = A2ui._layout(model)
        summary = {
            'total': total,
            'records': [{'id': record.id, **A2ui._summary_values(record, layout)} for record in records],
        }
        return {
            "content": [{"type": "text", "text": _json_dumps(summary)}],
            "_meta": {A2UI_META_KEY: A2ui._list_messages(records, total)},
        }

    def _tool_odoo_action(self, model, res_id, method):
        """Karttaki bir butonu kayıt üzerinde çalıştırır ve kartın güncel halini döndürür.

        Yalnızca iframe uygulaması çağırır (visibility: app). Yöntem, modelin kart düzeninde buton
        olarak tanımlı olmalı ve butonun görünme koşulu bu kayıt için sağlanmalıdır (_check_button);
        çağrı call_method ile aynı yoldan, kullanıcının yetkileriyle yapılır.
        Dönen A2UI mesajları yalnızca ilgili kartı yerinde günceller.
        """
        self = self._with_user_locale()
        A2ui = self.env['mcp.a2ui']
        record = self._model(model).browse(res_id)
        A2ui._check_button(record, method)
        self._tool_call_method(model, method, ids=[res_id])
        return {
            "content": [{"type": "text", "text": f"{method} done on {model} {res_id}."}],
            "_meta": {A2UI_META_KEY: A2ui._record_messages(record)},
        }

    def _with_user_locale(self):
        """Ortamı, bağlanan kullanıcının dili ve saat dilimiyle döndürür.

        API anahtarıyla gelen isteklerde bağlamda dil bulunmaz ve her şey İngilizce üretilir. Kartlar
        kullanıcının göreceği bir ekran olduğundan alan etiketleri, seçim değerleri, tarihler ve
        tutarlar onun Odoo tercihleriyle biçimlenmelidir.
        """
        user = self.env.user
        return self.with_context(lang=user.lang, tz=user.tz)

    # ------------------------------------------------------------------
    # Reflection helpers
    # ------------------------------------------------------------------
    def _model(self, model):
        """Return the model recordset or raise a readable error for the assistant.

        Yöneticinin kapattığı modeller (_blocked_models) burada reddedilir. Model adı alan bütün araçlar
        modele bu yöntemden ulaştığı için kısıtlama hepsinde birden geçerli olur.
        """
        if model not in self.env:
            raise UserError(self.env._("Unknown model %s. Use list_models to find the technical name.", model))
        if model in self._blocked_models():
            raise AccessError(self.env._(
                "Model %s is closed to MCP clients by the administrator (Settings > BigMCP > Blocked Models).", model))
        return self.env[model]

    def _describe_fields(self, Model, names):
        """fields_get() without falsy values; the help text is only sent for fields requested by name.

        'searchable' works the other way round: it is only sent when False, to flag the
        non-stored fields without a search method that a domain cannot use.
        """
        attributes = FIELD_ATTRIBUTES if names else [a for a in FIELD_ATTRIBUTES if a != 'help']
        result = {}
        for name, attrs in Model.fields_get(allfields=names, attributes=[*attributes, 'searchable']).items():
            searchable = attrs.pop('searchable')
            result[name] = {k: v for k, v in attrs.items() if v not in (False, None, '', [])}
            if not searchable:
                result[name]['searchable'] = False
        return result

    @staticmethod
    def _is_readonly_method(Model, method):
        """Whether the method is flagged @api.readonly somewhere in the MRO, as /web/dataset/call_kw checks it."""
        for cls in type(Model).mro():
            func = getattr(cls, method, None)
            if func is not None and hasattr(func, '_readonly'):
                return func._readonly
        return False

    @staticmethod
    def _introducing_class(Model, method):
        """The class that first defines the method in the MRO, as api_doc does for grouping."""
        return next(cls for cls in reversed(type(Model).mro()) if hasattr(cls, method))

    def _public_methods(self, Model, include_orm_methods):
        """Map public method names to one-line signatures; generic methods are skipped unless asked.

        Generic means present on every model: defined by BaseModel itself or added to it by a module
        through the 'base' model (web_read, get_views...).
        """
        cls = type(Model)
        result = {}
        for name in dir(cls):
            if not is_public_method(Model, name):
                continue
            introducing = self._introducing_class(Model, name)
            if not include_orm_methods and getattr(introducing, '_name', None) in (None, 'base'):
                continue
            result[name] = self._signature(getattr(cls, name))
        return result

    @staticmethod
    def _signature(method):
        """Render '(arg1, arg2=default)' without self/cls; '(...)' when introspection is impossible."""
        try:
            params = inspect.signature(method).parameters.values()
        except (TypeError, ValueError):
            return '(...)'
        return '(' + ', '.join(str(p) for p in params if p.name not in ('self', 'cls')) + ')'
