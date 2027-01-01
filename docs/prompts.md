# Prompts

A **prompt** is a ready-made request that users pick from a list in their assistant instead of
typing it every time, e.g. "Weekly sales summary". You write it well once; everybody gets the same
quality. A prompt grants no extra rights: the assistant does the work with the rights of the user
who runs it.

Every MCP user sees the prompts; only **MCP Admins** edit them, under
**Settings > Technical > BigMCP > MCP Prompts**:

1. **Title**: the name shown to users. The **Code** is derived from it.
2. **Description**: one sentence on what the prompt does.
3. **Prompt Text**: the message sent to the assistant. Write `{{ period }}` where a value belongs.
4. **Arguments**: one line for each `{{ … }}` in the text, with a description for the user and
   whether it is required.

Example:

- **Title:** Weekly sales summary
- **Prompt Text:** Summarize the sales orders confirmed in <span v-pre>{{ period }}</span>: total amount, top 5
  customers and the change from the period before.
- **Arguments:** `period` — Period, such as this week or last month

In Claude Code a prompt is a slash command: `/mcp__odoo__weekly-sales-summary`, where `odoo` is the
name you gave the server.
