# MCP roles

Every user who will connect through an assistant needs the MCP role; a user without it cannot
connect even with a valid key.

1. Open **Settings > Users & Companies > Users**.
2. On the user form, pick the **MCP Role** under the **MCP Server** heading:

   | Role | Rights |
   | --- | --- |
   | *(empty)* | Cannot connect through MCP. |
   | **MCP Read-only** | Can connect, but only to read. Calls that may change data are refused even where the user could make the change in Odoo; cards have no action buttons. |
   | **MCP User** | Can also change data. Odoo access rights apply unchanged to every call. |
   | **MCP Admin** | Everything an MCP User can do, plus managing the settings, notes, prompts and card layouts and reading the change log. |
3. Save.

Administrators with full access to the **Settings** app become **MCP Admin** automatically; nothing
else is needed for them.

::: tip NOTE
The MCP role does **not** grant any new data access. Whatever records the user can see and edit in
the Odoo interface, the assistant can see and edit exactly those. That is why the safest approach is
to connect the assistant to a user account with just the rights it really needs rather than a
broadly privileged administrator account.
:::
