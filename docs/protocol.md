# MCP protocol support

BigMCP speaks the [Model Context Protocol](https://modelcontextprotocol.io) over Streamable HTTP, as
JSON-RPC 2.0 messages sent with `POST /mcp`. Two generations of the protocol are served at the same
address; the client decides which one is used.

## Versions

| Client | How it connects |
| --- | --- |
| **2026-07-28** (modern) | No handshake. Each request carries its version and capabilities in `params._meta`; `server/discover` returns the versions, capabilities and instructions |
| **2025-11-25**, **2025-06-18**, **2025-03-26** (legacy) | Starts with `initialize`. The version the client asks for is echoed back; an unknown one is answered with 2025-06-18 |

A request is modern when its `_meta` names a protocol version, or when its `MCP-Protocol-Version`
header is not one of the legacy versions. `initialize` without `_meta` is always legacy.

## Methods

| Method | Modern | Legacy |
| --- | :---: | :---: |
| `server/discover` | ✓ | |
| `initialize`, `ping` | | ✓ |
| `tools/list`, `tools/call` | ✓ | ✓ |
| `prompts/list`, `prompts/get` | ✓ | ✓ |
| `resources/list`, `resources/read` | ✓ | ✓ |
| `resources/templates/list` (always empty) | ✓ | ✓ |
| Several messages in one request (batch) | | ✓ |

The only resource is the HTML page of the [embedded view](a2ui.md). Odoo records are not offered as
resources.

Declared capabilities: `tools`, `resources`, `prompts` and the MCP Apps extension
`io.modelcontextprotocol/ui`.

**Not offered:** OAuth, requests from the server to the client (sampling, elicitation), notifications,
subscriptions and an event stream. `GET /mcp` is therefore refused.

## A modern request

The HTTP headers must repeat what the body says. A gateway may route or limit by header, and a request
whose header and body differ would slip past it, so BigMCP refuses such a request.

| Header | Must equal | Required for |
| --- | --- | --- |
| `MCP-Protocol-Version` | `_meta["io.modelcontextprotocol/protocolVersion"]` | every request |
| `Mcp-Method` | `method` | every request |
| `Mcp-Name` | `params.name`, or `params.uri` for `resources/read` | `tools/call`, `prompts/get`, `resources/read` |

```bash
curl -X POST https://odoo.yourcompany.com/mcp \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -H "MCP-Protocol-Version: 2026-07-28" \
  -H "Mcp-Method: tools/call" \
  -H "Mcp-Name: search_read" \
  -d '{
    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
    "params": {
      "name": "search_read",
      "arguments": {"model": "res.partner", "fields": ["name", "city"], "limit": 5},
      "_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}
      }
    }
  }'
```

A header value that is not plain ASCII is sent as `=?base64?…?=`.

## Sessions

There are no sessions on the server. In the legacy protocol a client states only once, in
`initialize`, whether it can draw embedded views. BigMCP writes that answer into the `Mcp-Session-Id`
it returns (`ui-…` or `plain-…`), and the client sends the id back with each request. Without such an
id the view data is left out of the results.

## Caching

Modern clients get `ttlMs` and `cacheScope` with the results they may reuse. The time comes from
[MCP Cache Duration](settings.md#cache-duration).

| Result | Scope |
| --- | --- |
| Tool list, resource list, the HTML of the view | `public` |
| `server/discover`, prompt list: they hold your notes and prompts | `private` |

## Errors

A mistake **inside a tool call** (wrong argument, missing right, an Odoo validation error) is a normal
result with `isError: true` and the error text. The assistant reads it and can correct its call. The
errors below concern the request itself.

| HTTP | Code | Meaning |
| --- | --- | --- |
| 401 | | API key missing, wrong or expired (answered by Odoo) |
| 403 | -32600 | The user has no MCP role, or the Origin is not allowed |
| 400 | -32700 | The body is not valid JSON |
| 400 | -32600 | Not a valid JSON-RPC message, or a batch in the modern protocol |
| 400 | -32602 | A required `_meta` field is missing |
| 400 | -32020 | A header does not match the body |
| 400 | -32022 | Unsupported protocol version; `data.supported` lists the supported ones |
| 404 | -32601 | Unknown method |
| 200 | -32602 | Unknown tool, prompt or resource, or a malformed `params` |

In the legacy protocol, errors found after the JSON is read come with HTTP 200. A notification (a
message without `id`) is answered with 202 and no body.
