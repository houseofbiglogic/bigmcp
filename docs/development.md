# Development and tests

## Making your own modules easy to use

Custom models work without extra code. A few habits make them work **well**, and safely:

- **Name public methods with care.** Any method without a leading underscore can be called by the
  assistant. Name helpers `_like_this`.
- **Give each business step one clear method**, such as `action_approve`, that checks the state and the
  rights itself. Hiding a button in the view protects nothing.
- **Write docstrings.** `describe_method` passes them on.
- **Mark reading methods with `@api.readonly`.** They then work through `call_read_method`, also for
  read-only users.
- **Write error messages that say what to do.** The assistant reads them and corrects its call.
- **Put buttons in the form header.** `record_actions` and **Add Form Buttons** look there.

### Shipping notes with a module

Knowledge that belongs to a module can be installed with it. Add `bigmcp` to `depends` and create
records of `mcp.note`:

```xml
<odoo noupdate="1">
    <record id="note_rental_close" model="mcp.note">
        <field name="name">Closing a rental</field>
        <field name="model_id" ref="model_my_rental"/>
        <field name="method">action_close</field>
        <field name="content">Ask for the return date first. Closing creates the invoice.</field>
    </record>
</odoo>
```

Without `model_id` the note is global, without `method` it belongs to the model. Prompts
(`mcp.prompt`) and card layouts (`mcp.card.layout`) can be shipped in the same way.

## Adding a tool

Think twice first: a public method plus a note is usually enough, and each tool takes room in every
conversation. When a tool is needed, it goes into `models/mcp_server.py`:

1. Add its definition to `TOOLS`, with a description that tells the assistant **when** to use it.
   Set `readOnlyHint` correctly: the read-only role and the change log depend on it.
2. Write the method `_tool_<name>` with the same arguments. Reach models through `self._model(…)`, which
   refuses closed models.
3. If the tool changes data and has no `method` argument, add the ORM method to `TOOL_METHODS` for the
   change log.
4. A tool for the view returns `_view_result(text, messages)` and carries `_meta.ui`.
5. Write a test.

A tool may raise any exception; its text reaches the assistant. Use `UserError` with a message that says
what to do next.

## Changing the embedded view

The source is in `a2ui_app/`, the result in `static/a2ui/index.html`. Node.js is needed only for
building, not on the Odoo server.

```bash
cd a2ui_app
npm ci
npm run build
```

Commit the built file together with the source. Clients keep the page by module version, so a change
reaches users only with a **new version number** in the manifest.

To look at the result without Claude, open a [card layout](card_layouts.md) and press **Preview**. It
shows the real page with real records; buttons do not work there.

## Running the tests

On a test database:

```bash
odoo -c /etc/odoo/odoo.conf -d test_database -u bigmcp --test-tags /bigmcp --stop-after-init
```

| File | Covers |
| --- | --- |
| `tests/test_mcp.py` | Endpoint in both protocol generations, tools, roles, settings, prompts, preview |
| `tests/test_mcp_tools.py` | Creating, updating, deleting, actions, history, read-only users |
| `tests/test_mcp_screens.py` | Cards, editing, forms, bulk actions, summary, windows, notes |
| `tests/common.py` | Users and test views; `McpScreen`, which plays the page without a browser |

`McpScreen` applies the A2UI messages as the real page does and calls the tools behind the buttons, so the
screens are tested together with the server.

## This documentation

The pages are Markdown files in `docs/`, English at the root and Turkish in `docs/tr/`, built with
[VitePress](https://vitepress.dev).

```bash
cd docs
npm ci
npm run dev
```

To add a page, create the file in both languages and add one line to `GROUPS` in
`.vitepress/config.mts`. At each release set `VERSION` in the same file to the version in the manifest.
