# Settings

The **Settings > BigMCP** page holds three settings (listed in the left menu with the module's icon;
only users with the **MCP Admin** role see it):

- **MCP Cache Duration (minutes)** — how long a client may reuse the tool list, the global notes and
  the prompts before asking again (see [Cache duration](#cache-duration)).
- **MCP Allowed Origins** — which websites may connect from a browser (see [Allowed origins](#allowed-origins)).
- **MCP Blocked Models** — which models are closed to assistants altogether (see [Blocked models](#blocked-models)).

## Cache duration

The assistant client asks "which tools exist, what are the server instructions?" in every
conversation, sometimes with every message. Those answers rarely change, so BigMCP tells the client
"keep this answer for so many minutes, do not ask again". The default is **10 minutes**.

The duration affects the tool list (which changes only with a new version of the module), the
**global MCP notes** and the **prompts**. So a new global note or prompt reaches the assistant with
at most this delay. Model and method notes are not affected; they go out fresh with every
inspection.

- If you edit notes often and want to see the effect at once, shorten the duration (e.g. 1).
- If notes rarely change and you want to reduce client traffic, lengthen it (e.g. 60).
- Leaving the field empty or entering `0` restores the default of 10 minutes; there is no way to
  switch caching off entirely, 1 minute is the shortest practical value.

The duration is only used by clients of 2026-07-28 and later; older clients do not receive it and
keep asking every time.

## Allowed origins

A web page can send requests to the `/mcp` address through the user's browser; the browser attaches
the page's address (**Origin**) to such a request. The MCP security rule expects the server to check
this address and reject (`403`) requests from unknown sites, so that a malicious site cannot reach
your Odoo through the session in your browser. BigMCP keeps this check **off by default** and leaves
the decision to you:

- **Star (``*``, default):** every site is accepted; the check is effectively off. Leaving the field
  empty means the same.
- **Address list:** comma separated sites, e.g. `https://claude.ai, https://app.yourcompany.com`.
  Only the listed sites and Odoo's own address are accepted. To restrict browser access to Odoo's
  own address alone, put just that address in the list.

Claude Desktop, Claude Code and server-to-server connectors do not send an Origin header; they are
never affected by this setting. If you switch the check on (by entering an address list), remember
to add the addresses of the browser-based MCP clients you use; otherwise they get `403`.

## Blocked models

Assistants cannot reach the models in this list at all, whatever the user's Odoo rights: the models
are missing from the model list and every tool refuses them. The rule also applies to MCP Admins and
to the AI assistant inside Odoo (the `bigai` module).

The module ships with a safe starting list: system parameters, API keys, scheduled actions, record
rules, access rights, server actions, modules, outgoing mail servers and user-defined defaults. Add
the models your assistants should never see, such as payroll. A model you remove from the list does
not come back with an update.
