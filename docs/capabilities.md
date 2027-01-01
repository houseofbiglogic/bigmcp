# What the assistant can do

You ask in your own words; the assistant finds the right models and fields in Odoo by itself. When you
ask "What is the total of the invoices issued this month to customers in Istanbul?", it first looks up
the invoice model, inspects its fields and then builds the query. Nobody has to prepare anything for
each question.

Within the rights of the connected user, the assistant can:

- **Read:** search, list, count, group and sum records (e.g. revenue per customer, stock per
  product).
- **Show:** open records in the chat as tables, cards and summaries on which the user can work
  directly (see [Records in the chat](records_in_chat.md)).
- **Write:** create and update records (a new customer, a quotation line, a note).
- **Run workflows:** call the methods behind Odoo's buttons, such as confirming a quotation,
  validating an invoice or completing a transfer.
- **Look back:** tell who changed a field of a record and when, for the fields whose history Odoo
  keeps.
- **Read files:** answer questions about documents stored in Odoo (see [Reading files](files.md)).
- **Delete:** if the user can delete in Odoo, so can the assistant.

Archived records are left out of searches unless you explicitly ask for them. Image and file fields
come back as their size rather than their content, so large files do not weigh the assistant down.

## What you can ask

| Goal | Example |
| --- | --- |
| Find | "Which quotations have been waiting for more than two weeks?" |
| Count and compare | "Compare this month's sales with last month's, per salesperson." |
| See and work | "Show me my open tasks." |
| Overview | "Give me a summary of this month's sales per customer." |
| Create | "Create a customer called Ada Ltd. in Izmir." |
| Change | "Set the delivery date of order S00042 to Friday." |
| Change many at once | "Raise the prices of these products by 5%." |
| Run a step | "Confirm order S00042." |
| Ask for the possible steps | "What can I do with this order now?" |
| History | "Who changed the delivery date of this order?" |
| Documents | "What is the payment term in the contract attached to this order?" |

## What it cannot do

- Anything you cannot do in Odoo yourself: your access rights apply to every step.
- Reach the models your administrator has [closed to assistants](settings.md#blocked-models).
- Change data when your role is [MCP Read-only](roles.md).
- Act on its own: it works only while you are talking to it. It does not watch Odoo or notify you.
