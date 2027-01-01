# Installation

## Prerequisites

- Odoo 19.
- An Odoo address reachable from where the assistant runs (e.g. `https://odoo.yourcompany.com`). For
  cloud assistants such as claude.ai this address must be reachable from the internet; with Claude
  Desktop or Claude Code you can also connect to an Odoo on your own network.
- **HTTPS** is strongly recommended: the API key travels with every request.

## Installing the module

1. Copy the `bigmcp` folder into Odoo's addons path.
2. Restart the Odoo server.
3. Activate developer mode (**Settings > Activate the developer mode**) and click
   **Apps > Update Apps List**.
4. Search for **BigMCP** in Apps and click **Activate**.

Two modules that ship with Odoo are enabled automatically alongside it: `api_doc` (API
documentation) and `attachment_indexation` (reads the text of files).

Reading PDF files needs the Python package `pdfminer.six`. When it is missing, Odoo writes a warning
to its server log and PDF files cannot be read; everything else works.

## Next steps

1. Give each user an [MCP role](roles.md).
2. Let each user create an [API key](api_keys.md).
3. [Connect the assistant](connect.md) and try a first question.
4. Optional but recommended: teach the assistant your company's rules with [MCP notes](notes.md).

## Updating the module

1. Replace the `bigmcp` folder with the new version.
2. Restart the Odoo server.
3. Click **Upgrade** on BigMCP in Apps.
4. Start a new chat. If tables and cards do not open, or an old screen appears, reconnect the
   connector: the client may still hold the tool list of the previous version.

The [change log of the module](https://github.com/houseofbiglogic/bigmcp/blob/19.0/CHANGELOG.rst)
(in Turkish) lists what each version brings.
