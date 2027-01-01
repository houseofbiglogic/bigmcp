# Records in the chat

Claude can open Odoo records **inside the conversation**. The screen is drawn from Odoo's own data,
not written by the assistant, and everything you do on it runs with your own Odoo rights. The
screens appear in clients that support MCP Apps, such as claude.ai and Claude Desktop; others, such
as Claude Code, get a short text summary instead.

## Tables and cards

Ask to *see* records: "Show me the open quotations". Several records open as a table, a single one
as its card; say "show them as cards" if you prefer cards.

- Click a **row** to open the card of that record below it.
- Click a **column header** to sort; click it again to reverse the order.
- **Previous** and **Next** move through longer lists.
- **Open in Odoo** at the top right of a card opens the record in Odoo.

## Buttons and windows

Cards carry the action buttons an administrator chose for the model, e.g. **Confirm** on quotations.
A button appears only while it applies to the record, and the card refreshes after the action.

A button that needs more information opens its Odoo window **inside the card**, such as the
invoicing options of an order or the reason a deal was lost. As in Odoo, the other fields follow
when you change one. Nothing happens until you press the button in that window.

Windows that contain lines or files cannot be shown in the chat; the card then offers a link to
continue in Odoo.

## One action on several records

Tick the rows in the table and press the button below it, e.g. **Confirm (3)**. The number shows how
many of the ticked records the action applies to. An error on one record does not stop the others;
the result and the errors are listed above the table. Buttons that open a window work on one record
at a time.

## Editing from the card

**Edit** turns the card into a form with the fields of the card. You can change those that are
visible and editable in Odoo's own form at that moment; what is locked on a confirmed order is
locked here too.

- **Lines** of orders, invoices and transfers can be changed, added and removed if the card shows
  them (records with up to 50 lines). Leave the price of a new line empty to have Odoo fill it in.
  Totals are updated when you save.
- **Nobody's work is overwritten.** Only the fields you changed are saved. If someone else changed
  the same field in the meantime, nothing is saved and you are told so.

## Form for a new record

When you ask for a new record but leave out details ("create a customer called Ada Ltd."), the
assistant can open a form with what it knows already filled in. The record is created only when you
press **Save**. Saving the same form twice does not create a second record. Order lines and files
are not asked in this form; tell the assistant the lines in the chat.

## Summaries

Questions such as "Summarize this month's sales per customer" open a summary with large figures and
groups. Click a figure or a group to see the records behind it. The figures are computed by Odoo,
not by the assistant.

## Notes and activities

**Notes** on a card shows the latest messages and the planned activities of the record. You can add
an internal note, schedule an activity and mark one as done. Internal notes are not e-mailed to the
customer.
