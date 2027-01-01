=========================
BigMCP — Odoo MCP Server
=========================

**English** | `Türkçe <README.tr.rst>`_

    The bridge that opens your Odoo to AI assistants such as Claude. The
    assistant discovers the models and fields in Odoo by itself; it searches
    and reads records, shows them in the chat as tables and cards, and — as
    far as you allow — creates or updates them.
    Every operation runs with the connected user's **own Odoo access rights**:
    whatever the user cannot see, the assistant cannot see either.

- **Technical name:** ``bigmcp``
- **Odoo version:** 19 (changes per release: ``CHANGELOG.rst``)
- **Dependencies:** ``api_doc`` and ``attachment_indexation`` (both ship with
  Odoo)
- **License:** LGPL-3
- **Author:** BigLogic — https://biglogic.tech

.. contents::
   :local:
   :depth: 2

----

1. What Is MCP and What Does This Module Do?
============================================

**MCP (Model Context Protocol)** is a common language that lets AI assistants
connect to external systems. Just as a printer driver lets every program print
to the same printer, MCP lets Claude Desktop, Claude Code or any other
MCP-capable assistant connect to the same Odoo.

BigMCP opens such a connection point at the ``/mcp`` address of your Odoo. When
an assistant connects it sees generic tools that work on every model:

======================  =======================================================
Tool                    What it does
======================  =======================================================
``list_models``         Lists the models the user can see (Customer, Sales
                        Order, Invoice…) grouped by module.
``describe_model``      Shows the fields and methods of a model, what the user
                        may do with it (create, update, delete) and the MCP
                        notes written for it.
``describe_method``     Explains what a single method does and its parameters.
``search_read``         Searches and reads records (total count + one page).
``call_read_method``    Counts, totals, rankings and other methods that only
                        read.
``read_file``           Reads the text of a file stored in Odoo (PDF, Word,
                        Excel…).
``record_actions``      Lists the steps Odoo offers on a record at that moment
                        (the buttons at the top of its form).
``record_history``      Shows who changed which field of a record and when,
                        with the old and the new value. Only for fields whose
                        history Odoo keeps.
``odoo_show``           Shows records to the user in the chat as a table or
                        cards (section 5).
``odoo_summary``        Shows totals and groups in the chat (section 5.6).
``create_with_form``    Opens a form in the chat for a new record with missing
                        details (section 5.5).
``create_records``      Creates records.
``update_records``      Changes field values of existing records: the same
                        values for all of them or different ones for each.
``delete_records``      Deletes records permanently.
``call_method``         Runs business steps such as confirming an order or
                        posting an invoice.
======================  =======================================================

The last four **change data**. Each kind of change has its own tool so that you
can allow them separately in Claude (section 4.2).

So when you ask "What is the total of the invoices issued this month to
customers in Istanbul?", the assistant first finds the invoice model, inspects
its fields and then builds the right query itself. No tool has to be written
for each workflow.

There are three things for you to do:

1. Install the module and give users the **MCP role**.
2. Generate an **API key** for each user and register it with the assistant.
3. (Optional but recommended) Teach the assistant your company's rules with
   **MCP notes** (see section 6).

----

2. Installation
===============

2.1 Prerequisites
-----------------

- Odoo 19.
- An Odoo address reachable from where the assistant runs
  (e.g. ``https://odoo.yourcompany.com``). For cloud assistants such as
  claude.ai this address must be reachable from the internet; with Claude
  Desktop or Claude Code you can also connect to an Odoo on your own network.
- **HTTPS** is strongly recommended: the API key travels with every request.

2.2 Installing the module
-------------------------

1. Copy the ``bigmcp`` folder into Odoo's addons path.
2. Restart the Odoo server.
3. Activate developer mode (**Settings > Activate the developer mode**) and
   click **Apps > Update Apps List**.
4. Search for **BigMCP** in Apps and click **Activate**.

Two modules that ship with Odoo are enabled automatically alongside it:
``api_doc`` (API documentation) and ``attachment_indexation`` (reads the text
of files).

When you update the module later, restart the Odoo server and then click
**Upgrade** on BigMCP in Apps.

2.3 Giving a user the MCP role
------------------------------

Every user who will connect through an assistant needs the MCP role; a user
without it cannot connect even with a valid key.

1. Open **Settings > Users & Companies > Users**.
2. On the user form, pick the **MCP Role** under the **MCP Server** heading:

   =================  ============================================================
   Role               Rights
   =================  ============================================================
   *(empty)*          Cannot connect through MCP.
   **MCP Read-only**  Can connect, but only to read. Calls that may change data
                      are refused even where the user could make the change in
                      Odoo; cards have no action buttons.
   **MCP User**       Can also change data. Odoo access rights apply unchanged
                      to every call.
   **MCP Admin**      Everything an MCP User can do, plus managing the settings,
                      notes, prompts and card layouts and reading the change
                      log.
   =================  ============================================================

3. Save.

Administrators with full access to the **Settings** app become **MCP Admin**
automatically; nothing else is needed for them.

.. note::

   The MCP role does **not** grant any new data access. Whatever records the
   user can see and edit in the Odoo interface, the assistant can see and edit
   exactly those. That is why the safest approach is to connect the assistant
   to a user account with just the rights it really needs rather than a
   broadly privileged administrator account.

2.4 Generating an API key
-------------------------

An API key is a password that lets the assistant tell Odoo "I am this user".
Each user generates their own key from their own profile:

1. Click your user name at the top right and open **Preferences**
   (*My Profile*).
2. Switch to the **Security** tab.
3. Click **Add API Key**; Odoo asks for your password again first.
4. Enter a **description** (e.g. ``Claude Desktop``) and pick a **duration**.
   When the duration expires the key stops working by itself; just generate a
   new one. Only administrators can create keys that never expire.
5. Odoo shows the key **only once**. Copy it and keep it somewhere safe; it
   cannot be displayed again once the window is closed.

If you lose the key or suspect it has been compromised, delete it on the same
screen and generate a new one.

.. warning::

   An API key is as valuable as your password. Do not share it by e-mail or
   chat; enter it only in the settings of the assistant you connect.

2.5 Connecting the assistant to Odoo
------------------------------------

The assistant needs three pieces of information:

=================  ============================================================
Item               Value
=================  ============================================================
Server address     ``https://odoo.yourcompany.com/mcp``
Transport          Streamable HTTP (some clients just say "HTTP")
Authentication     the ``Authorization: Bearer <your API key>`` header
=================  ============================================================

**claude.ai and Claude Desktop (connector).** Claude connects from its own
servers, so your Odoo must be reachable **from the internet over HTTPS on port
443** — for Claude Desktop too.

1. In Claude open **Settings > Connectors**, click **+ Add** and choose
   **Add custom connector**.
2. Enter the server address (``https://odoo.yourcompany.com/mcp``) and
   continue.
3. Choose **API key** as the **Sign-in method**, paste your key and pick
   **Authorization: Bearer** under **Send as**. If your screen shows **Request
   headers** instead, choose ``Authorization`` and enter
   ``Bearer YOUR_API_KEY``, including the word ``Bearer``.
4. Click **Add**.

The key cannot be changed afterwards: when it expires, remove the connector
and add it again with the new key.

.. warning::

   On Claude's **Team and Enterprise** plans an owner adds the connector for
   the whole organization and **everyone uses that one key**. All colleagues
   then work with the rights, and under the name, of the same Odoo user. Use an
   account with just the rights everyone may have, preferably **MCP
   Read-only**. If each person must work with their own rights, let them
   connect with their own key as described below.

**Claude Code** (terminal) needs a single command::

    claude mcp add --transport http odoo https://odoo.yourcompany.com/mcp \
        --header "Authorization: Bearer YOUR_API_KEY"

**Claude Desktop on your own network.** If your Odoo is not reachable from the
internet, add the block below to ``claude_desktop_config.json``
(Settings > Developer > Edit Config). The connection is then made from your
computer, on which Node.js must be installed::

    {
      "mcpServers": {
        "odoo": {
          "command": "npx",
          "args": [
            "-y", "mcp-remote",
            "https://odoo.yourcompany.com/mcp",
            "--header", "Authorization:${ODOO_AUTH}"
          ],
          "env": {
            "ODOO_AUTH": "Bearer YOUR_API_KEY"
          }
        }
      }
    }

Save the file and fully quit and reopen Claude Desktop. The tools menu of the
chat screen should show a server named ``odoo``.

If you use another MCP client, enter the three items above in that client's
"remote MCP server" screen. The client must be able to send a custom
**Authorization** header; clients that only support OAuth cannot connect to
BigMCP directly.

2.6 Testing the connection
--------------------------

To try the connection before setting up an assistant, from a terminal::

    curl -X POST https://odoo.yourcompany.com/mcp \
      -H "Authorization: Bearer YOUR_API_KEY" \
      -H "Content-Type: application/json" \
      -d '{"jsonrpc":"2.0","id":1,"method":"ping"}'

If all is well the answer is ``{"jsonrpc": "2.0", "id": 1, "result": {}}``.
See section 10 for possible errors.

On the assistant side, good first questions are:

- "Which modules are installed in Odoo? List the sales-related models."
- "Show the 5 most recently created customers with their name and city."
- "Show me this month's sales orders." (opens a table in the chat)
- "Summarize this month's sales per customer."

2.7 Supported MCP versions
--------------------------

With the 2026-07-28 revision the MCP protocol moved to a handshake-free model
in which every request carries its own version. BigMCP serves both models at
the same address; whichever one the connecting client speaks is the one it
gets:

=======================================  ================================================
Client                                   Outcome
=======================================  ================================================
2026-07-28 and later (modern)            Works. Version and capabilities are fetched
                                         with ``server/discover``; every request is
                                         validated on its own.
2025-11-25, 2025-06-18, 2025-03-26       Works. The ``initialize`` handshake is
(handshake based)                        performed and the version the client asked
                                         for is echoed back.
Clients that try both (dual-era)         Works. The client tries the modern request
                                         first and succeeds; no fallback is needed.
=======================================  ================================================

There is nothing for you to do as a user; the choice is settled between client
and server automatically.

----

3. Settings
===========

The **Settings > BigMCP** page holds three settings (listed in the left menu
with the module's icon; only users with the **MCP Admin** role see it):

- **MCP Cache Duration (minutes)** — how long a client may reuse the tool
  list, the global notes and the prompts before asking again (3.1).
- **MCP Allowed Origins** — which websites may connect from a browser (3.2).
- **MCP Blocked Models** — which models are closed to assistants altogether
  (3.3).

3.1 Cache duration (MCP Cache Duration)
---------------------------------------

The assistant client asks "which tools exist, what are the server
instructions?" in every conversation, sometimes with every message. Those
answers rarely change, so BigMCP tells the client "keep this answer for so
many minutes, do not ask again". The default is **10 minutes**.

The duration affects the tool list (which changes only with a new version of
the module), the **global MCP notes** and the **prompts**. So a new global note
or prompt reaches the assistant with at most this delay. Model and method notes
are not affected; they go out fresh with every inspection.

- If you edit notes often and want to see the effect at once, shorten the
  duration (e.g. 1).
- If notes rarely change and you want to reduce client traffic, lengthen it
  (e.g. 60).
- Leaving the field empty or entering ``0`` restores the default of 10
  minutes; there is no way to switch caching off entirely, 1 minute is the
  shortest practical value.

The duration is only used by clients of 2026-07-28 and later; older clients do
not receive it and keep asking every time.

3.2 Allowed origins (MCP Allowed Origins)
-----------------------------------------

A web page can send requests to the ``/mcp`` address through the user's
browser; the browser attaches the page's address (**Origin**) to such a
request. The MCP security rule expects the server to check this address and
reject (``403``) requests from unknown sites, so that a malicious site cannot
reach your Odoo through the session in your browser. BigMCP keeps this check
**off by default** and leaves the decision to you:

- **Star (``*``, default):** every site is accepted; the check is effectively
  off. Leaving the field empty means the same.
- **Address list:** comma separated sites, e.g.
  ``https://claude.ai, https://app.yourcompany.com``. Only the listed sites and
  Odoo's own address are accepted. To restrict browser access to Odoo's own
  address alone, put just that address in the list.

Claude Desktop, Claude Code and server-to-server connectors do not send an
Origin header; they are never affected by this setting. If you switch the
check on (by entering an address list), remember to add the addresses of the
browser-based MCP clients you use; otherwise they get ``403``.

3.3 Blocked models (MCP Blocked Models)
---------------------------------------

Assistants cannot reach the models in this list at all, whatever the user's
Odoo rights: the models are missing from the model list and every tool refuses
them. The rule also applies to MCP Admins and to the AI assistant inside Odoo
(the ``bigai`` module).

The module ships with a safe starting list: system parameters, API keys,
scheduled actions, record rules, access rights, server actions, modules,
outgoing mail servers and user-defined defaults. Add the models your assistants
should never see, such as payroll. A model you remove from the list does not
come back with an update.

----

4. What Can the Assistant Do in Odoo?
=====================================

4.1 Overview
------------

Within the rights of the connected user, the assistant can:

- **Read:** search, list, count, group and sum records (e.g. revenue per
  customer, stock per product).
- **Show:** open records in the chat as tables, cards and summaries on which
  the user can work directly (section 5).
- **Write:** create and update records (a new customer, a quotation line, a
  note).
- **Run workflows:** call the methods behind Odoo's buttons, such as
  confirming a quotation, validating an invoice or completing a transfer.
- **Delete:** if the user can delete in Odoo, so can the assistant.

Archived records are left out of searches unless you explicitly ask for them.
Image and file fields come back as their size rather than their content, so
large files do not weigh the assistant down.

4.2 Permissions in Claude
-------------------------

Claude asks for your approval before it runs a tool and lets you allow a tool
permanently. Because creating, updating, deleting and business steps are
separate tools, a permanent permission for one never covers another: whoever
always allows ``call_method`` in order to confirm orders still gets asked
before a record is deleted.

- The reading tools can safely be allowed permanently.
- Keep the approval for ``delete_records``.

These permissions are a convenience, not a barrier; the real safeguard is the
user's Odoo access rights (section 9).

4.3 Reading files
-----------------

The assistant can read the text of files stored in Odoo: PDF, Word (``.docx``),
Excel (``.xlsx``), PowerPoint (``.pptx``), OpenDocument, CSV, XML and plain
text. You can ask, for example, "What is the delivery date in the contract
attached to order S00042?". Long files are read in parts.

It cannot read **scanned documents and images**, nor the old ``.doc`` and
``.xls`` formats. When only some pages of a PDF are scanned, the assistant is
told their page numbers so that it does not take the document as fully read.

----

5. Working with Records in the Chat
===================================

Claude can open Odoo records **inside the conversation**. The screen is drawn
from Odoo's own data, not written by the assistant, and everything you do on it
runs with your own Odoo rights. The screens appear in clients that support MCP
Apps, such as claude.ai and Claude Desktop; others, such as Claude Code, get a
short text summary instead.

5.1 Tables and cards
--------------------

Ask to *see* records: "Show me the open quotations". Several records open as a
table, a single one as its card; say "show them as cards" if you prefer cards.

- Click a **row** to open the card of that record below it.
- Click a **column header** to sort; click it again to reverse the order.
- **Previous** and **Next** move through longer lists.
- **Open in Odoo** at the top right of a card opens the record in Odoo.

5.2 Buttons and windows
-----------------------

Cards carry the action buttons an administrator chose for the model, e.g.
**Confirm** on quotations. A button appears only while it applies to the
record, and the card refreshes after the action.

A button that needs more information opens its Odoo window **inside the card**,
such as the invoicing options of an order or the reason a deal was lost. As in
Odoo, the other fields follow when you change one. Nothing happens until you
press the button in that window.

Windows that contain lines or files cannot be shown in the chat; the card then
offers a link to continue in Odoo.

5.3 One action on several records
---------------------------------

Tick the rows in the table and press the button below it, e.g. **Confirm (3)**.
The number shows how many of the ticked records the action applies to. An error
on one record does not stop the others; the result and the errors are listed
above the table. Buttons that open a window work on one record at a time.

5.4 Editing from the card
-------------------------

**Edit** turns the card into a form with the fields of the card. You can change
those that are visible and editable in Odoo's own form at that moment; what is
locked on a confirmed order is locked here too.

- **Lines** of orders, invoices and transfers can be changed, added and removed
  if the card shows them (records with up to 50 lines). Leave the price of a new
  line empty to have Odoo fill it in. Totals are updated when you save.
- **Nobody's work is overwritten.** Only the fields you changed are saved. If
  someone else changed the same field in the meantime, nothing is saved and you
  are told so.

5.5 Form for a new record
-------------------------

When you ask for a new record but leave out details ("create a customer called
Ada Ltd."), the assistant can open a form with what it knows already filled in.
The record is created only when you press **Save**. Saving the same form twice
does not create a second record. Order lines and files are not asked in this
form; tell the assistant the lines in the chat.

5.6 Summaries
-------------

Questions such as "Summarize this month's sales per customer" open a summary
with large figures and groups. Click a figure or a group to see the records
behind it. The figures are computed by Odoo, not by the assistant.

5.7 Notes and activities
------------------------

**Notes** on a card shows the latest messages and the planned activities of the
record. You can add an internal note, schedule an activity and mark one as
done. Internal notes are not e-mailed to the customer.

5.8 Card layouts (for administrators)
-------------------------------------

What a card shows is set under **Settings > Technical > BigMCP > MCP Card
Layouts** (developer mode, **MCP Admin** role). You need not start from
scratch: the first time a model is shown, a layout is created with the columns
of its list view.

- **Fields:** add, remove and sort. Images and line fields (such as order lines)
  are possible too. Lines are included in new layouts of sales orders, purchase
  orders, invoices and transfers; add them by hand for other models and for
  older layouts.
- **Buttons:** **Add Form Buttons** brings in the buttons of the model's Odoo
  form, including those that open a window. Delete the ones you do not need and
  use **Visible On** to choose the records a button appears on; empty means
  every record. Only the buttons listed here can be pressed on a card.
- **Preview** shows the card with real records in a new tab. Buttons do not
  work in the preview.

.. note::

   Layouts created before version 19.0.2.0.19 do not have the buttons that open
   windows. Press **Add Form Buttons** once on those layouts.

----

6. MCP Notes
============

6.1 What is a note and why is it needed?
----------------------------------------

The assistant discovers Odoo's technical structure by itself, but it cannot
know **your** company's rules: which customer tag you mean by "dealer", why
orders must not be cancelled, what a field really stands for. An **MCP note**
is the way to pass that knowledge on: a short explanation you write in Odoo
that is shown to the assistant automatically when it looks at the related
subject.

Think of the notes as a short "company handbook" written for the AI. No code
is needed; plain sentences are enough.

6.2 The three scopes
--------------------

Who sees a note and when is decided by whether the **Model** and **Method**
fields are filled in:

======================  ==========================================================
Scope                   When it is shown
======================  ==========================================================
**Global**              Model empty. Shown as soon as the assistant connects,
(no model)              at the start of every conversation. For company-wide
                        rules and terms.
**Model note**          Model filled, method empty. Shown when the assistant
                        inspects that model (``describe_model``). For field
                        meanings, state codes, "don't do this" warnings.
**Method note**         Model and method filled. Shown when the assistant
                        inspects that method; the model note also flags that
                        "this method has a note". For the rules of one single
                        operation.
======================  ==========================================================

6.3 Writing a note
------------------

Notes live in the **Settings > Technical > BigMCP > MCP Notes** menu (developer
mode must be active for the Technical menu). Only users with the **MCP Admin** role
can write and edit them.

1. Click **New**.
2. **Title**: the short name of the note. It is shown to the assistant as
   ``- Title: content``, so the title carries information too; choose a
   meaningful one.
3. **Model**: pick the model concerned, or leave empty for a global note.
4. **Method**: appears once a model is chosen. To target a single method enter
   its technical name (e.g. ``action_confirm``, ``unlink``).
5. **Sequence**: display order of the notes in the same scope; the lower
   number comes first.
6. **Content**: what the assistant should know.
7. Save. The note takes effect at the assistant's next connection or model
   inspection; no server restart is needed.

The module ships with a global note called **ORM vocabulary** (create = insert,
write = update, unlink = delete…). You need not touch it; edit it if you wish.

6.4 Examples
------------

**Global note — company glossary**

  :Title: Company glossary
  :Model: *(empty)*
  :Content: "Bayi" means a partner tagged with the category "Dealer"
            (res.partner.category). "Merkez" is the company
            "Biglogic Merkez" (company id 1). Amounts are in TRY unless the
            record says otherwise; prices exclude VAT.

**Global note — behaviour rule**

  :Title: Ask before changing data
  :Model: *(empty)*
  :Content: Before creating, updating or deleting any record, summarise what
            will change and wait for the user's explicit confirmation. Never
            delete records: archive them instead (write active = false).

**Model note — sales order**

  :Title: Order states
  :Model: Sales Order (``sale.order``)
  :Content: state 'draft' and 'sent' are quotations, 'sale' is a confirmed
            order, 'cancel' is cancelled. "Open orders" means state = 'sale'
            with invoice_status != 'invoiced'. The custom field
            x_project_code holds the customer's project reference and is
            mandatory for dealers.

**Model note — customer**

  :Title: Customer vs vendor
  :Model: Contact (``res.partner``)
  :Content: Customers have customer_rank > 0, vendors have supplier_rank > 0.
            Use company_type = 'company' for companies; individual contacts of
            a company have parent_id set. Phone numbers are stored in 'phone';
            there is no separate mobile field.

**Method note — order confirmation**

  :Title: Confirmation rule
  :Model: Sales Order (``sale.order``)
  :Method: ``action_confirm``
  :Content: Only confirm an order when the user asks for it explicitly and the
            order has at least one line. Confirmation creates a delivery and
            cannot be undone from the assistant; tell the user this first.

**Method note — deletion ban**

  :Title: Do not delete invoices
  :Model: Journal Entry (``account.move``)
  :Method: ``unlink``
  :Content: Posted invoices must never be deleted; legal numbering would break.
            Use button_draft + button_cancel to cancel, or create a credit note
            with action_reverse.

6.5 Tips for good notes
-----------------------

- **Be short and precise.** Every note's content takes up room in the
  assistant's memory; needlessly long notes cost money and distract.
- **Write in the assistant's language.** The assistant reads whichever
  language the note is written in; leave technical names (``sale.order``,
  ``action_confirm``) as they are.
- **Pick the right scope.** Do not make a global note out of something not
  needed in every conversation; attach it to the model or method concerned.
  Global notes are sent with every connection.
- **State prohibitions explicitly.** "Do not do this" sentences are the
  instructions the assistant follows best. They are still requests, not real
  barriers; use Odoo access rights or blocked models for hard prohibitions
  (section 9).
- **Watch the users.** When the assistant misunderstands a question or uses
  the wrong field, write a note that corrects that mistake. Notes mature over
  time this way.

----

7. Prompts
==========

A **prompt** is a ready-made request that users pick from a list in their
assistant instead of typing it every time, e.g. "Weekly sales summary". You
write it well once; everybody gets the same quality. A prompt grants no extra
rights: the assistant does the work with the rights of the user who runs it.

Every MCP user sees the prompts; only **MCP Admins** edit them, under
**Settings > Technical > BigMCP > MCP Prompts**:

1. **Title**: the name shown to users. The **Code** is derived from it.
2. **Description**: one sentence on what the prompt does.
3. **Prompt Text**: the message sent to the assistant. Write ``{{ period }}``
   where a value belongs.
4. **Arguments**: one line for each ``{{ … }}`` in the text, with a description
   for the user and whether it is required.

Example:

  :Title: Weekly sales summary
  :Prompt Text: Summarize the sales orders confirmed in {{ period }}: total
                amount, top 5 customers and the change from the period before.
  :Arguments: ``period`` — Period, such as this week or last month

In Claude Code a prompt is a slash command:
``/mcp__odoo__weekly-sales-summary``, where ``odoo`` is the name you gave the
server.

----

8. Change Log
=============

**Settings > Technical > BigMCP > MCP Change Log** lists every call made through
an assistant that changed data or could have: date, user, tool, model, method,
arguments and result. Refused and failed attempts are included and shown in
red; reading calls are not logged. Changes made by the AI assistant inside Odoo
appear here as well.

Odoo's own history shows only *who* changed a record; this list also shows that
it was done through an assistant. Passwords and keys are masked. Only MCP Admins
can see the log, and nobody can edit or delete its entries.

----

9. Security Notes
=================

- **Every call runs as the user who owns the key.** Access rights and record
  rules apply as in the Odoo interface. The more privileged the account given
  to the assistant, the more it can do; prefer the least privileged suitable
  account.
- **An MCP role is mandatory.** A user without one is refused even with a valid
  key. To cut a user's assistant access, clearing the role is enough; deleting
  the key is not required.
- **Use MCP Read-only for those who only need answers.** The role limits the
  MCP tools only; the same API key used in another way, such as XML-RPC, still
  follows the user's Odoo rights.
- **Block sensitive models.** What no assistant should see belongs in **MCP
  Blocked Models** (section 3.3).
- **Mind shared keys.** On Claude's Team and Enterprise plans the whole
  organization uses the key of one connector (section 2.5).
- **Give keys an expiry.** An expired key switches itself off. When an
  employee leaves or a device is lost, delete the key from the profile screen.
- **Use HTTPS.** The key travels as a header with every request.
- **MCP notes are not a barrier.** The assistant may ignore a note; build real
  restrictions with Odoo access rights.
- **Changes are traceable.** Calls that may change data are kept in the change
  log (section 8); every tool call is also written to the Odoo server log with
  the user, the tool and the parameters. Secret values are masked in both.

----

10. Troubleshooting
===================

=====================================================  ==============================================
Symptom                                                Fix
=====================================================  ==============================================
``401 Invalid apikey``                                 The key is wrong, deleted or expired.
                                                       Generate a new one. Make sure the header
                                                       has the form ``Bearer`` + space + key.
``401 User not authenticated``                         The request carries no Authorization
                                                       header at all. Check the header in the
                                                       client settings.
``403 User has no MCP role``                           Give the user a role (section 2.3).
``403 Origin not allowed``                             The request comes from a browser and its
                                                       site is not allowed. Add the address to
                                                       the **MCP Allowed Origins** setting
                                                       (section 3.2).
``400 Unsupported protocol version``                   The client asks for an MCP version BigMCP
                                                       does not know. The ``supported`` list in
                                                       the answer shows the supported ones;
                                                       update the client.
``400 Header mismatch``                                The client sends the mandatory headers of
                                                       the modern revision missing or wrong; a
                                                       client-side problem.
``404 Method not found``                               A modern client asked for a feature BigMCP
                                                       does not offer (e.g. subscriptions). It
                                                       offers tools, prompts and the embedded
                                                       screens.
"Your MCP access is read-only"                         The user has the **MCP Read-only** role.
                                                       Give them **MCP User** if they should be
                                                       able to change data.
"…closed to MCP clients"                               The model is in **MCP Blocked Models**
                                                       (section 3.3).
Claude cannot reach the server                         A connector needs an address that is open
                                                       to the internet on port 443 (section 2.5).
Records come as text, not as a table or card           The client does not support embedded
                                                       screens (e.g. Claude Code), or the
                                                       connection is older than the last update:
                                                       reconnect and start a new chat.
A button is missing on the card                        It is not in the card layout, its
                                                       **Visible On** filter does not match the
                                                       record, or the user is read-only (5.8).
No **Edit** on the card                                The user cannot edit the record in Odoo,
                                                       or none of the fields on the card is
                                                       editable at the moment.
"This window was already used" or "has expired"        Press the button on the card again to open
                                                       a new window.
Assistant cannot read a file                           The file is scanned, an image or an old
                                                       ``.doc`` / ``.xls`` file (section 4.3).
Assistant cannot find a model                          The user has no read access to that model,
                                                       it is blocked (section 3.3), or the
                                                       assistant searches with the wrong
                                                       term. Give the technical name (e.g.
                                                       invoices are ``account.move``) or define
                                                       the term in a global note.
Assistant does not know company rules                  Write the knowledge as an MCP note
                                                       (section 6).
Claude Desktop does not show the server                Make sure the config file is valid JSON,
                                                       Node.js is installed and the app was fully
                                                       quit and reopened.
=====================================================  ==============================================
