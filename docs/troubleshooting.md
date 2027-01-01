# Troubleshooting

| Symptom | Fix |
| --- | --- |
| `401 Invalid apikey` | The key is wrong, deleted or expired. Generate a new one. Make sure the header has the form `Bearer` + space + key. |
| `401 User not authenticated` | The request carries no Authorization header at all. Check the header in the client settings. |
| `403 User has no MCP role` | Give the user a role (see [MCP roles](roles.md)). |
| `403 Origin not allowed` | The request comes from a browser and its site is not allowed. Add the address to the **MCP Allowed Origins** setting (see [Allowed origins](settings.md#allowed-origins)). |
| `400 Unsupported protocol version` | The client asks for an MCP version BigMCP does not know. The `supported` list in the answer shows the supported ones; update the client. |
| `400 Header mismatch` | The client sends the mandatory headers of the modern revision missing or wrong; a client-side problem. |
| `404 Method not found` | A modern client asked for a feature BigMCP does not offer (e.g. subscriptions). It offers tools, prompts and the embedded screens. |
| "Your MCP access is read-only" | The user has the **MCP Read-only** role. Give them **MCP User** if they should be able to change data. |
| "…closed to MCP clients" | The model is in **MCP Blocked Models** (see [Blocked models](settings.md#blocked-models)). |
| Claude cannot reach the server | A connector needs an address that is open to the internet on port 443 (see [Connecting the assistant](connect.md)). |
| Records come as text, not as a table or card | The client does not support embedded screens (e.g. Claude Code), or the connection is older than the last update: reconnect and start a new chat. |
| A button is missing on the card | It is not in the card layout, its **Visible On** filter does not match the record, or the user is read-only (see [Card layouts](card_layouts.md)). |
| No **Edit** on the card | The user cannot edit the record in Odoo, or none of the fields on the card is editable at the moment. |
| "This window was already used" or "has expired" | Press the button on the card again to open a new window. |
| Assistant cannot read a file | The file is scanned, an image or an old `.doc` / `.xls` file (see [Reading files](files.md)). |
| Assistant cannot find a model | The user has no read access to that model, it is blocked (see [Blocked models](settings.md#blocked-models)), or the assistant searches with the wrong term. Give the technical name (e.g. invoices are `account.move`) or define the term in a global note. |
| Assistant does not know company rules | Write the knowledge as an MCP note (see [MCP notes](notes.md)). |
| Claude Desktop does not show the server | Make sure the config file is valid JSON, Node.js is installed and the app was fully quit and reopened. |
