# Tools of the embedded view

The screens in the chat call these tools when the user clicks. They are declared with the visibility
`app`, which asks the client to keep them away from the assistant. Each answers with A2UI messages for
the part of the screen that changed.

::: tip NOTE
Visibility is a request to the client, not a barrier. These tools therefore check everything on the
server as if anyone could call them.
:::

| Tool | Called when the user… | Changes data |
| --- | --- | :---: |
| `list_page` | sorts a table, turns a page or opens a figure of a summary | |
| `search_choices` | types in a search box of a form | |
| `odoo_action` | presses a button on a card | ✓ |
| `odoo_bulk_action` | presses a button below a table with ticked rows | ✓ |
| `wizard_change` | changes a field in an Odoo window; nothing is saved | |
| `run_wizard` | presses the button of an Odoo window | ✓ |
| `submit_form` | saves a new-record form | ✓ |
| `edit_record` | presses **Edit** | |
| `save_record` | saves an edited card | ✓ |
| `record_notes` | opens **Notes** | |
| `add_note` | adds an internal note | ✓ |
| `schedule_activity` | schedules an activity | ✓ |
| `complete_activity` | marks an activity as done | ✓ |

Calls that can change data are refused for **MCP Read-only** users and written to the
[change log](change_log.md).

## Buttons

`odoo_action` runs only what the card offers: the method must be listed in the
[card layout](card_layouts.md), and its **Visible On** filter must match the record at that moment.

What Odoo returns decides what happens next:

| The button returns | The card shows |
| --- | --- |
| nothing | its new state |
| a message | its new state and the message |
| a window that asks for details | the window, inside the card |
| another record, a page or a screen that cannot be drawn | a link to continue in Odoo |

`odoo_bulk_action` handles each record in its own savepoint: one error does not undo the others. It
takes up to 50 records. A button that opens a window cannot be run in bulk.

## Odoo windows

A window (a transient model in Odoo) is drawn from its own form view. When the user changes a field, the
server runs the same `onchange` as Odoo's web client and sends the window again.

- **Nothing is stored while the window is open.** Which window belongs to which record travels in a
  signed token. It is valid for 24 hours and only for the user who opened the window.
- **A window runs once.** Pressing its button a second time gives an error instead of a second invoice
  or payment.
- A window with lines or files that must be filled in cannot be drawn. The card then links to Odoo.

## Saving a card

`save_record` receives the values as they are now and as they were when the form opened, and compares
them with the record:

1. Only fields the user changed are written.
2. If someone else changed the same field in the meantime, nothing is saved and the user is told.
3. The server checks again that each field may be edited on that record.

## Saving twice

A chat can be reopened the next day with the form still in it. Each form therefore has an id, and the
ids of saved forms are kept in the model `mcp.form`. Saving a new-record form again shows the record that
was already created. An edit that adds lines is protected in the same way.
