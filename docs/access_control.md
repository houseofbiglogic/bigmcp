# Access control and logging

Which checks a call passes, in which order, and what is written down. For practical advice to
administrators see [Security](security.md).

## The checks

| # | Check | Where | Refused with |
| --- | --- | --- | --- |
| 1 | The API key is valid and belongs to a user | Odoo (`auth="bearer"`) | HTTP 401 |
| 2 | The user has an MCP role | endpoint | HTTP 403 |
| 3 | The browser address (Origin) is allowed | endpoint | HTTP 403 |
| 4 | The arguments fit the tool | `mcp.server` | tool error |
| 5 | The role allows changes | `mcp.server` | tool error |
| 6 | The model is not closed | `mcp.server` | tool error |
| 7 | Access rights, record rules, field groups | Odoo ORM | tool error |

All tools run as the owner of the key. In a few places the code reads with higher rights, for its own
settings, card layouts and the change history; what goes out is filtered by the user's rights.

## Roles

| Role | Technical name | Includes |
| --- | --- | --- |
| MCP Read-only | `bigmcp.group_readonly` | |
| MCP User | `bigmcp.group_user` | MCP Read-only |
| MCP Admin | `bigmcp.group_admin` | MCP User |

`base.group_system` (Settings administrators) includes MCP Admin.

For a read-only user a call counts as reading when the tool itself only reads. Methods count as reading
when they are on a fixed list of ORM methods or marked `@api.readonly`. Any other method is refused,
also when it would in fact change nothing.

## Closed models

The list is stored in the system parameter `bigmcp.blocked_models` as technical names separated by
commas. The starting list:

`ir.config_parameter`, `res.users.apikeys`, `ir.cron`, `ir.rule`, `ir.model.access`,
`ir.actions.server`, `ir.module.module`, `ir.mail_server`, `ir.default`

A closed model is missing from `list_models`, and every tool that is given its name refuses it. Two
limits to know:

- The **name** of a linked record can still appear in a field of an open model.
- A business method may use a closed model internally, as it does in Odoo.

Use access rights when the information itself must stay hidden.

## Methods

Only public methods can be called: names that start with an underscore are refused by Odoo. This makes
the [method names in your own modules](development.md#making-your-own-modules-easy-to-use) part of your
security.

## System parameters

| Parameter | Setting | Default |
| --- | --- | --- |
| `bigmcp.cache_ttl_minutes` | MCP Cache Duration | 10 |
| `bigmcp.allowed_origins` | MCP Allowed Origins | `*` |
| `bigmcp.blocked_models` | MCP Blocked Models | the list above |

## Change log

Each call that could change data adds one row to `mcp.change.log`, whether it succeeds, fails or is
refused by the role:

| Field | Content |
| --- | --- |
| User, date | Who and when |
| Tool | e.g. `update_records` |
| Model, Method | The ORM method behind the tool: every deletion shows as `unlink` |
| Arguments | As JSON, secrets masked |
| Failed, Result | Error or result text, up to 2,000 characters |

The row is written outside the tool's savepoint, so a failed attempt stays in the log. Only code writes
the log; no role can change or delete rows. There is no automatic clean-up.

Not logged, because nothing was tried: a call whose arguments do not fit the tool, and a call that
`call_method` turns away because another tool is responsible.

## Server log

Each request and each tool call writes a line at level `INFO`:

```text
MCP request tools/call target=search_read version=2026-07-28 ui=none caller=- origin=- uid=7
MCP tool search_read by uid 7: {'model': 'res.partner', 'limit': 5}
```

| Key | Meaning |
| --- | --- |
| `ui` | Whether the client can draw embedded views: its declaration, `none` if it cannot, `-` if not stated in this request |
| `caller` | `view` when the click came from a screen in the chat and the client passes this on |

## Masking

In both logs the value of any argument whose name contains `passw`, `secret`, `token` or `api_key` is
written as `***`. When the **method** name matches, for example `change_password`, all its arguments are
masked.
