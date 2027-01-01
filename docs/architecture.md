# Architecture

BigMCP is an ordinary Odoo module. It adds one HTTP endpoint, `/mcp`, and a set of generic tools that
call the Odoo ORM. There is no separate service, no queue and no copy of your data.

## The path of a request

```text
Claude ──HTTPS──▶ /mcp                     controllers/mcp.py
                    │  API key → Odoo user, MCP role, Origin
                    │  modern or legacy protocol
                    ▼
                  mcp.server               models/mcp_server.py
                    │  arguments checked against the tool's schema
                    │  read-only role, closed models
                    │  savepoint around the tool
                    ▼
                  Odoo ORM                 access rights and record rules of the user
                    │
                    ▼
                  result: text for the assistant
                          + A2UI messages for the embedded view
```

- **The endpoint is stateless.** Nothing is kept between two requests, so it works with any number of
  Odoo workers and behind a load balancer.
- **Each tool call is one Odoo transaction.** The tool runs inside a savepoint: when it fails, its
  changes are rolled back and the error text goes to the assistant as the result.
- **Concurrent changes are retried by Odoo.** When two transactions collide on the same record, the
  whole request is run again, as Odoo does for its own web client.

## Generic tools, not one per workflow

The assistant gets a small set of tools that take a model name, instead of a tool such as "create a
sales order". It learns the rest by looking: `list_models`, then `describe_model`, then the actual
call. This is why custom modules and Odoo Studio fields work without any extra code.

Tools are split by **what they do to data**, because users grant permission in Claude tool by tool:
reading, creating, updating, deleting and business steps each have their own tool. See the
[tool reference](tools.md).

What cannot be read from the structure, such as your terms and rules, comes from
[MCP notes](notes.md). Global notes travel with the server instructions, model and method notes with
`describe_model` and `describe_method`.

## Parts of the module

| Model or folder | Responsibility |
| --- | --- |
| `controllers/mcp.py` | The `/mcp` endpoint: protocol versions, headers, error codes |
| `controllers/card_preview.py` | The **Preview** page of a card layout |
| `mcp.server` | Tool definitions, argument check, running the tools, closed models, instructions |
| `mcp.a2ui` | Turns records into tables and cards (A2UI messages) |
| `mcp.form` | New-record forms and editing on a card |
| `mcp.line.form` | Editing lines, such as order lines |
| `mcp.wizard` | Odoo windows that open inside a card; buttons offered on a record |
| `mcp.summary` | The summary view |
| `mcp.chatter` | Notes and activities on a card; change history of a record |
| `mcp.card.layout` | What a card shows, per model |
| `mcp.note`, `mcp.prompt` | Notes and prompts written by the administrator |
| `mcp.change.log` | The log of calls that could change data |
| `a2ui_app/` | Source of the embedded view |
| `static/a2ui/index.html` | The built view, a single file |

`mcp.server`, `mcp.a2ui`, `mcp.line.form`, `mcp.wizard`, `mcp.summary` and `mcp.chatter` are abstract
models: they hold code and have no table.

## Dependencies

| Module | Used for |
| --- | --- |
| `api_doc` | Which methods are public, and the signature and docstring of a method |
| `attachment_indexation` | Text of PDF, Office and OpenDocument files |

`mail` is not required. Notes, activities and the change history appear only on models that have them.
BigMCP sends no request to any outside service: Claude connects to Odoo, never the other way round.
