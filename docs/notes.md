# MCP notes

## What is a note and why is it needed?

The assistant discovers Odoo's technical structure by itself, but it cannot know **your** company's
rules: which customer tag you mean by "dealer", why orders must not be cancelled, what a field
really stands for. An **MCP note** is the way to pass that knowledge on: a short explanation you
write in Odoo that is shown to the assistant automatically when it looks at the related subject.

Think of the notes as a short "company handbook" written for the AI. No code is needed; plain
sentences are enough.

## The three scopes

Who sees a note and when is decided by whether the **Model** and **Method** fields are filled in:

| Scope | When it is shown |
| --- | --- |
| **Global** | Model empty. Shown as soon as the assistant connects, at the start of every conversation. For company-wide rules and terms. |
| **Model note** | Model filled, method empty. Shown when the assistant inspects that model (`describe_model`). For field meanings, state codes, "don't do this" warnings. |
| **Method note** | Model and method filled. Shown when the assistant inspects that method; the model note also flags that "this method has a note". For the rules of one single operation. |

## Writing a note

Notes live in the **Settings > Technical > BigMCP > MCP Notes** menu (developer mode must be active
for the Technical menu). Only users with the **MCP Admin** role can write and edit them.

1. Click **New**.
2. **Title**: the short name of the note. It is shown to the assistant as `- Title: content`, so the
   title carries information too; choose a meaningful one.
3. **Model**: pick the model concerned, or leave empty for a global note.
4. **Method**: appears once a model is chosen. To target a single method enter its technical name
   (e.g. `action_confirm`, `unlink`).
5. **Sequence**: display order of the notes in the same scope; the lower number comes first.
6. **Content**: what the assistant should know.
7. Save. The note takes effect at the assistant's next connection or model inspection; no server
   restart is needed.

The module ships with a global note called **ORM vocabulary** (create = insert, write = update,
unlink = delete…). You need not touch it; edit it if you wish.

## Examples

**Global note — company glossary**

- **Title:** Company glossary
- **Model:** *(empty)*
- **Content:** "Bayi" means a partner tagged with the category "Dealer" (res.partner.category). "Merkez" is the
  company "Biglogic Merkez" (company id 1). Amounts are in TRY unless the record says otherwise;
  prices exclude VAT.

**Global note — behaviour rule**

- **Title:** Ask before changing data
- **Model:** *(empty)*
- **Content:** Before creating, updating or deleting any record, summarise what will change and wait for the
  user's explicit confirmation. Never delete records: archive them instead (write active = false).

**Model note — sales order**

- **Title:** Order states
- **Model:** Sales Order (`sale.order`)
- **Content:** state 'draft' and 'sent' are quotations, 'sale' is a confirmed order, 'cancel' is cancelled. "Open
  orders" means state = 'sale' with invoice_status != 'invoiced'. The custom field x_project_code
  holds the customer's project reference and is mandatory for dealers.

**Model note — customer**

- **Title:** Customer vs vendor
- **Model:** Contact (`res.partner`)
- **Content:** Customers have customer_rank > 0, vendors have supplier_rank > 0. Use company_type = 'company' for
  companies; individual contacts of a company have parent_id set. Phone numbers are stored in
  'phone'; there is no separate mobile field.

**Method note — order confirmation**

- **Title:** Confirmation rule
- **Model:** Sales Order (`sale.order`)
- **Method:** `action_confirm`
- **Content:** Only confirm an order when the user asks for it explicitly and the order has at least one line.
  Confirmation creates a delivery and cannot be undone from the assistant; tell the user this first.

**Method note — deletion ban**

- **Title:** Do not delete invoices
- **Model:** Journal Entry (`account.move`)
- **Method:** `unlink`
- **Content:** Posted invoices must never be deleted; legal numbering would break. Use button_draft +
  button_cancel to cancel, or create a credit note with action_reverse.

## Tips for good notes

- **Be short and precise.** Every note's content takes up room in the assistant's memory; needlessly
  long notes cost money and distract.
- **Write in the assistant's language.** The assistant reads whichever language the note is written
  in; leave technical names (`sale.order`, `action_confirm`) as they are.
- **Pick the right scope.** Do not make a global note out of something not needed in every
  conversation; attach it to the model or method concerned. Global notes are sent with every
  connection.
- **State prohibitions explicitly.** "Do not do this" sentences are the instructions the assistant
  follows best. They are still requests, not real barriers; use Odoo access rights or blocked models
  for hard prohibitions (see [Security](security.md)).
- **Watch the users.** When the assistant misunderstands a question or uses the wrong field, write a
  note that corrects that mistake. Notes mature over time this way.
