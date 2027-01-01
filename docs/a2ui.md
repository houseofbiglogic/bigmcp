# A2UI and MCP Apps

Tables, cards, forms and summaries in the chat rest on two open standards. They solve different
problems:

| | What it is | Role in BigMCP |
| --- | --- | --- |
| **MCP Apps** | An extension of MCP that lets a tool bring its own HTML page, which the client opens in the chat | The channel: it opens the page and connects it to the tools |
| **A2UI** | A format that describes a screen as JSON: components, data and events | The language: the server says what to draw, the page draws it |

With MCP Apps alone, each screen would need its own HTML. With A2UI there is one page for all models and
all screens; Odoo composes the screens in Python, and adding a field to a card needs no JavaScript.

## From question to screen

1. The assistant calls `odoo_show`, `odoo_summary` or `create_with_form`.
2. BigMCP answers with two things: a short text for the assistant and the A2UI messages for the page.
3. The client reads the page (`resources/read`) and opens it in a sandboxed iframe.
4. The page draws the messages.
5. A click on a button becomes a tool call, sent through the client. BigMCP answers with new A2UI
   messages, which replace only the part that changed.
6. After a change the page tells the assistant what the user did, so the conversation can go on from
   there.

The page cannot reach Odoo or the internet. Everything it does passes through the client and the
[tools of the embedded view](view_tools.md), with the rights of the same user.

## What the assistant sees

The A2UI messages travel in the result's `_meta`, under the key `bigmcp/a2ui`. Clients do not pass
`_meta` to the model, so a table with pictures costs no extra tokens; the assistant reads the short
text only.

A client that does not declare the MCP Apps extension gets no view data at all, just the text. This is
what happens in Claude Code.

Some clients do not hand `_meta` to the page either. The page notices this and runs the tool again
itself, with the same arguments.

## Messages

A2UI **v0.9** is used, with three message types:

| Message | Use |
| --- | --- |
| `createSurface` | Starts the screen |
| `updateComponents` | Adds components or replaces those with the same id |
| `updateDataModel` | Writes values into the data the components are bound to |

Components and values are kept apart. A card's fields are bound to `/records/<card>/<field>`, and the
table row is bound to the same place, so a button pressed on a card also updates its row.

```json
[
  {"version": "v0.9", "updateComponents": {"surfaceId": "main", "components": [
    {"id": "sale-order-42_title", "component": "Text", "variant": "h4",
     "text": {"path": "/records/sale-order-42/display_name"}}
  ]}},
  {"version": "v0.9", "updateDataModel": {"surfaceId": "main",
    "path": "/records/sale-order-42", "value": {"display_name": "S00042"}}}
]
```

## Components

The screens use A2UI's basic catalog (Card, Column, Row, Text, Image, Button…). Components that Odoo
screens need and the catalog lacks are added in `a2ui_app/src`:

| Component | Draws |
| --- | --- |
| `RecordTable` | A table of records: sorting, pages, selection, cards that open under a row |
| `FieldList` | Labels and values of a card in two aligned columns |
| `LineTable` | Lines of a record, such as order lines |
| `LineEditor` | The same lines while editing: change, add, remove |
| `ChoicePicker` | Replaces the catalog's own: a dropdown, or a searchable list when there are many choices |
| `RecordPicker` | A search box for large models; looks up records while the user types |
| `LiveForm` | The form of an Odoo window; recalculates when a field changes |
| `Stats`, `GroupTable` | Figures and groups of the summary |
| `Link`, `ErrorText` | Links in the title line of a card; errors inside a card |

## Where the content comes from

The view holds no knowledge about single models. It follows Odoo:

- **Fields and buttons of a card** come from the [card layout](card_layouts.md), which starts from the
  model's list view.
- **Columns of lines** come from the list inside the model's form view.
- **What can be edited** is decided by the form view of that record at that moment: its `invisible`,
  `readonly` and `domain` expressions are evaluated on the server.
- **Labels, dates and amounts** follow the language and time zone of the user in Odoo.
- **Colours and fonts** follow the client's theme.

A condition that cannot be evaluated counts as met, so the field stays hidden or locked.

## The page and its address

The page is one file, `static/a2ui/index.html`, with all scripts and styles inside. Its address
contains the module version:

```text
ui://bigmcp/<module version>/records.html
```

Clients keep the page by its address. A new module version has a new address, so the new page is loaded
after an upgrade. Addresses of older versions still answer, with the current page.

Main libraries: `@a2ui/lit` and `@a2ui/web_core` 0.17, `@modelcontextprotocol/ext-apps` 1.7 and Lit 3.
To change the page, see [Development](development.md#changing-the-embedded-view).
