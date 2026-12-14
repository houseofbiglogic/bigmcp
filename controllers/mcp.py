# -*- coding: utf-8 -*-
import base64
import json
import logging
import uuid

from odoo import http
from odoo.http import request
from odoo.modules.module import get_manifest

from odoo.addons.bigmcp.models.mcp_server import A2UI_META_KEY, McpInvalidParams

_logger = logging.getLogger(__name__)

# Modern revisions carry the protocol version in every request's _meta and need no handshake.
MODERN_VERSIONS = ("2026-07-28",)
# Legacy revisions open with an initialize handshake; the client's choice is echoed when known.
LEGACY_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
DEFAULT_LEGACY_VERSION = "2025-06-18"
META_PROTOCOL_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CLIENT_CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"
# MCP Apps (gömülü ekran) uzantısının adı: sunucu bunu ilan eder, ekranı çizebilen istemci de kendi yeteneklerinde bildirir.
UI_EXTENSION = "io.modelcontextprotocol/ui"
# Eski dönemde initialize cevabıyla verilen oturum kimliğinin HTTP başlığı; istemci sonraki her istekte onu aynen geri gönderir.
SESSION_HEADER = "Mcp-Session-Id"
# Ekran uzantısını initialize'da bildiren istemcinin oturum kimliği bu önekle başlar; diğerlerininki "plain-" ile.
UI_SESSION_PREFIX = "ui-"
# Kart ekranının kendi araç çağrılarına koyduğu _meta anahtarı (a2ui_app/src/main.js); yalnızca günlükte çağıranı
# ayırt etmek için okunur, hiçbir davranışı değiştirmez.
CALLER_META_KEY = "bigmcp/caller"
# The server version follows the module version so it never drifts from the manifest.
SERVER_INFO = {"name": "odoo-bigmcp", "version": get_manifest('bigmcp')['version']}
# Error codes reserved by the MCP specification (2026-07-28).
HEADER_MISMATCH = -32020
UNSUPPORTED_PROTOCOL_VERSION = -32022


# İlan edilen yetenekler: araçlar, kaynaklar ve MCP Apps (arayüz) uzantısı; iki protokol dönemi de aynısını kullanır.
CAPABILITIES = {
    "tools": {},
    "resources": {},
    "extensions": {UI_EXTENSION: {"mimeTypes": ["text/html;profile=mcp-app"]}},
}


class McpHttpError(Exception):
    """A JSON-RPC error that must be delivered with a specific HTTP status (modern requests only)."""

    def __init__(self, status, code, message, data=None):
        super().__init__(message)
        self.status, self.code, self.message, self.data = status, code, message, data


def _error(msg_id, code, message, data=None):
    """Build a JSON-RPC 2.0 error envelope."""
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": msg_id, "error": error}


def _decode_header(value):
    """Undo the '=?base64?...?=' sentinel encoding clients use for non-ASCII header values."""
    if value and value.startswith("=?base64?") and value.endswith("?="):
        try:
            return base64.b64decode(value[9:-2]).decode()
        except (ValueError, UnicodeDecodeError):
            return None
    return value


def _is_modern(message):
    """A modern request names its protocol version in params._meta; anything else is legacy."""
    params = message.get('params') if isinstance(message, dict) else None
    meta = params.get('_meta') if isinstance(params, dict) else None
    return isinstance(meta, dict) and META_PROTOCOL_VERSION in meta


class McpController(http.Controller):
    """Streamable HTTP transport for MCP: a single stateless JSON-RPC 2.0 endpoint serving two eras.

    Modern clients (2026-07-28) carry version and capabilities in every request;
    legacy clients open with ``initialize`` and are served the revision they ask for.
    Authentication is Odoo's bearer scheme (``Authorization: Bearer <api key>``),
    so every call runs with the access rights of the key's owner.
    """

    @http.route('/mcp', type='http', auth='bearer', methods=['POST'], csrf=False)
    def mcp(self, **kwargs):
        """Check group and Origin, parse the body and dispatch it to the era it belongs to."""
        if not request.env.user.has_group('bigmcp.group_readonly'):
            return self._json_response(
                _error(None, -32000, "User has no MCP role (MCP Read-only, MCP User or MCP Admin)."), status=403)
        origin = request.httprequest.headers.get('Origin')
        if origin and not request.env['mcp.server']._origin_allowed(origin, request.httprequest.host_url):
            _logger.warning("MCP request rejected: origin %s is not allowed", origin)
            return self._json_response(_error(None, -32600, "Origin not allowed."), status=403)
        try:
            body = json.loads(request.httprequest.get_data())
        except ValueError:
            return self._json_response(_error(None, -32700, "Parse error"), status=400)

        self._log_request(body, origin)
        if isinstance(body, list):
            if any(_is_modern(message) for message in body):
                return self._json_response(
                    _error(None, -32600, "Batching is not supported since protocol version 2026-07-28."), status=400)
            responses = [r for r in map(self._handle_legacy, body) if r is not None]
            if not responses:
                # Notifications only: the spec asks for 202 Accepted with no body.
                return request.make_response('', status=202)
            return self._json_response(responses)
        if _is_modern(body):
            return self._handle_modern(body)
        response = self._handle_legacy(body)
        if response is None:
            return request.make_response('', status=202)
        http_response = self._json_response(response)
        if 'result' in response and body.get('method') == 'initialize':
            http_response.headers[SESSION_HEADER] = self._new_session_id(body.get('params'))
        return http_response

    @staticmethod
    def _new_session_id(params):
        """Eski dönemdeki initialize için, istemcinin ekran desteğini içinde taşıyan bir oturum kimliği üretir.

        Eski dönemde istemci MCP Apps desteğini yalnızca initialize'daki capabilities.extensions içinde bildirir;
        sonraki tools/call isteklerinde bu bilgi yoktur ve sunucu hiçbir şey saklamaz. Protokol, sunucunun
        initialize cevabında verdiği Mcp-Session-Id'yi istemcinin sonraki her istekte geri göndermesini şart
        koşar; bu yüzden bilgi kimliğin önekine yazılır ("ui-..." ya da "plain-..."). Tablo ya da önbellek
        gerekmez, çok worker'lı kurulumda da çalışır. Kimliği değiştiren bir istemci yalnızca kendi aldığı
        cevabı bozar; bu yüzden imza gerekmez. initialize'ın toplu istek (batch) içinde gelmesini protokol
        yasakladığından kimlik yalnızca tekil istekte verilir.
        """
        capabilities = params.get('capabilities') if isinstance(params, dict) else None
        extensions = capabilities.get('extensions') if isinstance(capabilities, dict) else None
        prefix = UI_SESSION_PREFIX if isinstance(extensions, dict) and UI_EXTENSION in extensions else "plain-"
        return f"{prefix}{uuid.uuid4().hex}"

    @staticmethod
    def _log_request(body, origin):
        """Gelen her MCP isteğini tek satırla günlüğe yazar: yöntem, hedef (araç adı ya da kaynak adresi), sürüm,
        istemcinin gömülü ekran desteği ve Origin.

        Bir istemci gömülü ekranı açamadığında, kaynağı (resources/read) gerçekten isteyip istemediği
        ve hangi adresle istediği sunucu günlüğünden buradan anlaşılır. Argümanlar yazılmaz.
        "ui" alanı istemcinin bildirdiği MCP Apps uzantısını gösterir: modern istekte her isteğin
        _meta'sındaki clientCapabilities'ten, eski dönemde yalnızca initialize'daki capabilities'ten okunur.
        "-" istemcinin o istekte hiç yetenek bildirmediği, "none" ise yetenek bildirip ekran uzantısını
        bildirmediği anlamına gelir; ikincisi istemcinin bu bağlantıda ekran çizmeyeceğini gösterir.
        "caller" alanı çağrıyı kimin başlattığını gösterir: kart ekranı kendi çağrılarına _meta içinde
        CALLER_META_KEY = "view" koyar ve host bunu sunucuya iletirse "view" yazılır; asistanın (modelin)
        çağrılarında ve _meta'yı iletmeyen host'larda "-" yazılır. Yalnızca teşhis içindir: değer istemciden
        geldiği için hiçbir yetki kararında kullanılmaz.
        """
        for message in body if isinstance(body, list) else [body]:
            if not isinstance(message, dict):
                continue
            params = message.get('params') if isinstance(message.get('params'), dict) else {}
            meta = params.get('_meta') if isinstance(params.get('_meta'), dict) else {}
            capabilities = meta.get(META_CLIENT_CAPABILITIES) or params.get('capabilities')
            extensions = capabilities.get('extensions') if isinstance(capabilities, dict) else None
            ui = (extensions or {}).get(UI_EXTENSION, 'none') if isinstance(capabilities, dict) else '-'
            _logger.info(
                "MCP request %s target=%s version=%s ui=%s caller=%s origin=%s uid=%s",
                message.get('method'), params.get('name') or params.get('uri') or '-',
                meta.get(META_PROTOCOL_VERSION) or params.get('protocolVersion') or '-', ui,
                meta.get(CALLER_META_KEY) or '-', origin or '-', request.env.uid)

    @staticmethod
    def _json_response(payload, status=200):
        """Serialize the JSON-RPC payload with the given HTTP status."""
        return request.make_json_response(payload, status=status)

    # ------------------------------------------------------------------
    # Legacy era: initialize handshake, protocol versions up to 2025-11-25
    # ------------------------------------------------------------------
    def _handle_legacy(self, message):
        """Route one legacy JSON-RPC message to its handler; notifications (no id) return None."""
        if not isinstance(message, dict) or message.get('jsonrpc') != '2.0':
            return _error(None, -32600, "Invalid Request")
        msg_id = message.get('id')
        method = message.get('method')
        params = message.get('params') or {}
        if not isinstance(method, str):
            return _error(msg_id, -32600, "Invalid Request")
        if method.startswith('notifications/'):
            return None
        handler = self._LEGACY_HANDLERS.get(method)
        if handler is None:
            return _error(msg_id, -32601, f"Method not found: {method}")
        try:
            return {"jsonrpc": "2.0", "id": msg_id, "result": handler(self, params)}
        except McpInvalidParams as exc:
            return _error(msg_id, -32602, str(exc))

    def _initialize(self, params):
        """Handshake: echo the requested revision when known, advertise the tools capability and the instructions."""
        requested = params.get('protocolVersion')
        return {
            "protocolVersion": requested if requested in LEGACY_VERSIONS else DEFAULT_LEGACY_VERSION,
            "capabilities": CAPABILITIES,
            "serverInfo": SERVER_INFO,
            "instructions": request.env['mcp.server']._instructions(),
        }

    def _ping(self, params):
        """Liveness check."""
        return {}

    def _tools_list(self, params):
        """Return the static tool definitions."""
        return {"tools": request.env['mcp.server']._tool_definitions()}

    def _tools_call(self, params):
        """Execute one tool; execution errors come back as a tool result, not a JSON-RPC error."""
        name = params.get('name')
        arguments = params.get('arguments') or {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            raise McpInvalidParams("tools/call needs a 'name' string and an 'arguments' object.")
        return request.env['mcp.server']._call_tool(name, arguments)

    def _tools_call_legacy(self, params):
        """Aracı çalıştırır; oturum kimliği ekran desteğini göstermiyorsa ekran verisini sonuçtan çıkarır.

        Ekran verisi (_meta[A2UI_META_KEY]) yalnızca initialize'da MCP Apps uzantısını bildiren istemciye, yani
        oturum kimliği UI_SESSION_PREFIX ile başlayana gider (bkz. _new_session_id). Ekranı çizemeyen istemci
        bu veriyi kullanamaz; base64 resimler dahil boşuna taşınır ve istemci onu modele verirse token harcar.
        Kimlik hiç gelmezse (güncellemeden önce açılmış bağlantılar, kurala uymayan istemciler) de veri
        gönderilmez: token israfını önlemek, kartın geçici olarak görünmemesinden önceliklidir.
        """
        result = self._tools_call(params)
        if not (request.httprequest.headers.get(SESSION_HEADER) or '').startswith(UI_SESSION_PREFIX):
            result.get('_meta', {}).pop(A2UI_META_KEY, None)
        return result

    def _resources_list(self, params):
        """İlan edilen kaynakları döndürür: A2UI ekranlarını çizen MCP Apps HTML uygulaması."""
        return {"resources": request.env['mcp.server']._resource_definitions()}

    def _resources_read(self, params):
        """Adresi verilen kaynağın içeriğini döndürür; host, arayüz aracını çizmeden önce HTML'i buradan okur."""
        uri = params.get('uri')
        if not isinstance(uri, str):
            raise McpInvalidParams("resources/read needs a 'uri' string.")
        return request.env['mcp.server']._read_resource(uri)

    _LEGACY_HANDLERS = {
        'initialize': _initialize,
        'ping': _ping,
        'tools/list': _tools_list,
        'tools/call': _tools_call_legacy,
        'resources/list': _resources_list,
        'resources/read': _resources_read,
        'resources/templates/list': lambda self, params: {"resourceTemplates": []},
        'prompts/list': lambda self, params: {"prompts": []},
    }

    # ------------------------------------------------------------------
    # Modern era: per-request metadata, protocol version 2026-07-28
    # ------------------------------------------------------------------
    def _handle_modern(self, message):
        """Validate a modern request, run its handler and return the HTTP response the spec prescribes."""
        msg_id = message.get('id')
        method = message.get('method')
        if message.get('jsonrpc') != '2.0' or not isinstance(method, str):
            return self._json_response(_error(msg_id, -32600, "Invalid Request"), status=400)
        if msg_id is None:
            # Notifications get 202 Accepted with no body.
            return request.make_response('', status=202)
        try:
            self._check_modern_request(message)
            handler = self._MODERN_HANDLERS.get(method)
            if handler is None:
                raise McpHttpError(404, -32601, f"Method not found: {method}")
            result = handler(self, message['params'])
        except McpHttpError as exc:
            return self._json_response(_error(msg_id, exc.code, exc.message, exc.data), status=exc.status)
        except McpInvalidParams as exc:
            return self._json_response(_error(msg_id, -32602, str(exc)))
        # _meta birleştirilir: bir aracın sonucuna koyduğu kendi _meta anahtarları ezilmemelidir.
        result.update(resultType="complete", _meta={**result.get('_meta', {}), META_SERVER_INFO: SERVER_INFO})
        return self._json_response({"jsonrpc": "2.0", "id": msg_id, "result": result})

    def _check_modern_request(self, message):
        """Enforce the required _meta fields, a supported protocol version and the mirrored HTTP headers."""
        params = message['params']
        meta = params['_meta']
        missing = [key for key in (META_PROTOCOL_VERSION, META_CLIENT_CAPABILITIES) if key not in meta]
        if missing:
            raise McpHttpError(400, -32602, f"Missing required _meta fields: {', '.join(missing)}")
        version = meta[META_PROTOCOL_VERSION]
        if version not in MODERN_VERSIONS:
            raise McpHttpError(400, UNSUPPORTED_PROTOCOL_VERSION, "Unsupported protocol version",
                               {"supported": list(MODERN_VERSIONS), "requested": version})
        expected = {'MCP-Protocol-Version': version, 'Mcp-Method': message['method']}
        if message['method'] == 'tools/call':
            expected['Mcp-Name'] = params.get('name')
        headers = request.httprequest.headers
        for name, value in expected.items():
            got = _decode_header(headers.get(name))
            if got != value:
                raise McpHttpError(400, HEADER_MISMATCH,
                                   f"Header mismatch: {name} header value {got!r} does not match body value {value!r}")

    def _discover(self, params):
        """Supported versions, capabilities, identity and instructions in one cacheable result."""
        server = request.env['mcp.server']
        return {
            "supportedVersions": list(MODERN_VERSIONS),
            "capabilities": CAPABILITIES,
            "instructions": server._instructions(),
            **server._cache_hints(),
        }

    def _tools_list_modern(self, params):
        """The static tool definitions with their cache hints."""
        return {**self._tools_list(params), **request.env['mcp.server']._cache_hints()}

    def _resources_list_modern(self, params):
        """Kaynak listesi, önbellek ipuçlarıyla birlikte."""
        return {**self._resources_list(params), **request.env['mcp.server']._cache_hints()}

    def _resources_read_modern(self, params):
        """Kaynak içeriği, önbellek ipuçlarıyla (ttlMs, cacheScope) birlikte.

        2026-07-28 sürümünde resources/read sonucu önbelleğe alınabilir bir sonuçtur ve bu iki alan
        zorunludur; eksik olursa sıkı doğrulama yapan bir istemci (claude.ai modern protokolle bağlanıyor)
        HTML'i reddedip gömülü ekranı açmayabilir. Eski dönemdeki resources/read bu alanları taşımaz.
        """
        return {**self._resources_read(params), **request.env['mcp.server']._cache_hints()}

    def _tools_call_modern(self, params):
        """Aracı eski dönemdeki gibi çalıştırır; istemci gömülü ekran çizemiyorsa ekran verisini sonuçtan çıkarır.

        Modern dönemde her istek istemcinin yeteneklerini _meta.clientCapabilities içinde taşır. MCP Apps
        uzantısını (UI_EXTENSION) bildirmeyen istemci iframe açmaz; ekran verisi (_meta[A2UI_META_KEY]) ona,
        base64 resimler dahil, boşuna taşınır ve istemci onu modele verirse token harcar. Bu yüzden böyle bir
        istemciye yalnızca content içindeki kısa özet döner. Eski dönemdeki karşılığı _tools_call_legacy'dir.
        """
        result = self._tools_call(params)
        extensions = params['_meta'][META_CLIENT_CAPABILITIES].get('extensions') or {}
        if UI_EXTENSION not in extensions:
            result.get('_meta', {}).pop(A2UI_META_KEY, None)
        return result

    _MODERN_HANDLERS = {
        'server/discover': _discover,
        'tools/list': _tools_list_modern,
        'tools/call': _tools_call_modern,
        'resources/list': _resources_list_modern,
        'resources/read': _resources_read_modern,
        'resources/templates/list': lambda self, params: {
            "resourceTemplates": [], **request.env['mcp.server']._cache_hints()},
    }
