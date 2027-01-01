# Connecting the assistant

The assistant needs three pieces of information:

| Item | Value |
| --- | --- |
| Server address | `https://odoo.yourcompany.com/mcp` |
| Transport | Streamable HTTP (some clients just say "HTTP") |
| Authentication | the `Authorization: Bearer <your API key>` header |

## claude.ai and Claude Desktop

Add Odoo as a connector. Claude connects from its own servers, so your Odoo
must be reachable **from the internet over HTTPS on port 443** — for Claude Desktop too.

1. In Claude open **Settings > Connectors**, click **+ Add** and choose **Add custom connector**.
2. Enter the server address (`https://odoo.yourcompany.com/mcp`) and continue.
3. Choose **API key** as the **Sign-in method**, paste your key and pick **Authorization: Bearer**
   under **Send as**. If your screen shows **Request headers** instead, choose `Authorization` and
   enter `Bearer YOUR_API_KEY`, including the word `Bearer`.
4. Click **Add**.

The key cannot be changed afterwards: when it expires, remove the connector and add it again with
the new key.

::: warning
On Claude's **Team and Enterprise** plans an owner adds the connector for the whole organization and
**everyone uses that one key**. All colleagues then work with the rights, and under the name, of the
same Odoo user. Use an account with just the rights everyone may have, preferably **MCP Read-only**.
If each person must work with their own rights, let them connect with their own key as described
under [Claude Code](#claude-code) and [Claude Desktop on your own network](#claude-desktop-on-your-own-network).
:::

## Claude Code

Claude Code (terminal) needs a single command:

```bash
claude mcp add --transport http odoo https://odoo.yourcompany.com/mcp \
    --header "Authorization: Bearer YOUR_API_KEY"
```

## Claude Desktop on your own network

If your Odoo is not reachable from the internet, add the
block below to `claude_desktop_config.json` (Settings > Developer > Edit Config). The connection is
then made from your computer, on which Node.js must be installed:

```json
{
  "mcpServers": {
    "odoo": {
      "command": "npx",
      "args": [
        "-y", "mcp-remote",
        "https://odoo.yourcompany.com/mcp",
        "--header", "Authorization:${ODOO_AUTH}"
      ],
      "env": {
        "ODOO_AUTH": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```

Save the file and fully quit and reopen Claude Desktop. The tools menu of the chat screen should
show a server named `odoo`.

## Other MCP clients

If you use another MCP client, enter the three items above in that client's "remote MCP server"
screen. The client must be able to send a custom **Authorization** header; clients that only support
OAuth cannot connect to BigMCP directly.

## Testing the connection

To try the connection before setting up an assistant, from a terminal:

```bash
curl -X POST https://odoo.yourcompany.com/mcp \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"ping"}'
```

If all is well the answer is `{"jsonrpc": "2.0", "id": 1, "result": {}}`. If you get an
error, see [Troubleshooting](troubleshooting.md).

On the assistant side, good first questions are:

- "Which modules are installed in Odoo? List the sales-related models."
- "Show the 5 most recently created customers with their name and city."
- "Show me this month's sales orders." (opens a table in the chat)
- "Summarize this month's sales per customer."
