# Tool reference

The tools the assistant sees. Each works on every model the user may use, except
[closed models](settings.md#blocked-models). The screens in the chat use a second set of tools, listed
in [Tools of the embedded view](view_tools.md).

| Tool | Purpose | Changes data |
| --- | --- | :---: |
| [`list_models`](#list_models) | Find a model | |
| [`describe_model`](#describe_model) | Fields, methods, rights and notes of a model | |
| [`describe_method`](#describe_method) | Parameters and description of a method | |
| [`search_read`](#search_read) | Search and read records | |
| [`call_read_method`](#call_read_method) | Counts, totals and other reading methods | |
| [`read_file`](#read_file) | Text of a file | |
| [`record_actions`](#record_actions) | Steps available on a record now | |
| [`record_history`](#record_history) | Who changed which field, and when | |
| [`odoo_show`](#odoo_show) | Show records as a table or cards | |
| [`odoo_summary`](#odoo_summary) | Show totals and groups | |
| [`create_with_form`](#create_with_form) | Open a form for a new record | |
| [`create_records`](#create_records) | Create records | ✓ |
| [`update_records`](#update_records) | Change records | ✓ |
| [`delete_records`](#delete_records) | Delete records | ✓ |
| [`call_method`](#call_method) | Run a business step | ✓ |

The first eleven are declared with `readOnlyHint`, so a client can run them without asking.

**Common rules**

- In the tables below \* marks a required argument.
- Arguments are checked before the tool runs: missing and unknown names, types and fixed choices. All
  problems are reported in one message.
- An argument sent as `null` counts as not sent.
- Domains, x2many commands and context keys are those of the Odoo ORM.
- Archived records are left out unless the context holds `{"active_test": false}`.

## Discovering

### list_models

Models the user can read, grouped by the module that defines them: `{module: {model: label}}`. There
is no limit; all matches are returned.

| Argument | Description |
| --- | --- |
| `query` | Part of the technical name or the label |
| `module` | Only the models this module defines |

Models made in the interface are listed under `custom`.

### describe_model

| Argument | Default | Description |
| --- | --- | --- |
| `model` * | | Technical name, e.g. `res.partner` |
| `fields` | all | Only these fields, with their help text |
| `include_fields` | `true` | |
| `include_methods` | `true` | |
| `include_orm_methods` | `false` | Also list the methods every model has |

Returns:

- `access`: whether the user may `create`, `update` and `delete`. All three are `false` for an
  **MCP Read-only** user. Record rules can still close single records.
- `fields`: type, label, required, read-only, relation and choices. `searchable: false` marks a field
  that can be read but not used in a domain, an order or a grouping.
- `methods`: the public methods with their signature.
- `notes` and `method_notes`: the [MCP notes](notes.md) of the model.

### describe_method

Takes `model` * and `method` *. Returns the parameters, the docstring, the module that introduced the
method and the MCP notes written for it.

## Reading

### search_read

| Argument | Default | Description |
| --- | --- | --- |
| `model` * | | |
| `domain` | `[]` | e.g. `[["state", "=", "sale"]]` |
| `fields` | `display_name` | Fields to return |
| `limit` | `80` | |
| `offset` | `0` | |
| `order` | model order | e.g. `create_date desc` |
| `context` | | Only `lang`, `tz`, `active_test`, `bin_size`, `allowed_company_ids` |

Returns `{total, records}`. `total` counts all matches, so the assistant can tell a full answer from a
page that was cut. Files and images come back as their size.

### call_read_method

Runs a method that only reads: `search_count`, `formatted_read_group`, `read`, `name_search`,
`default_get`, `fields_get` and a few other ORM methods, as well as any method marked `@api.readonly`.
Other methods are refused, with the name of the right tool.

| Argument | Default | Description |
| --- | --- | --- |
| `model` *, `method` * | | |
| `ids` | `[]` | Records to call the method on; empty for model methods |
| `args`, `kwargs` | | Arguments of the method |
| `context` | | Extra context keys |

Sales per customer and month:

```json
{
  "model": "sale.order",
  "method": "formatted_read_group",
  "kwargs": {
    "domain": [["state", "=", "sale"]],
    "groupby": ["partner_id", "date_order:month"],
    "aggregates": ["amount_total:sum", "__count"]
  }
}
```

### read_file

| Argument | Default | Description |
| --- | --- | --- |
| `res_id` * | | Id of the attachment, or of the record when `model` is given |
| `model` | `ir.attachment` | |
| `field` | `raw` | Binary field that holds the file |
| `offset` | `0` | Where to start; the previous part returns it as `next_offset` |

Reads PDF, `.docx`, `.xlsx`, `.pptx`, OpenDocument, CSV, XML, JSON and plain text. The text is taken out
in Odoo; the file itself is not sent. A part holds up to 50,000 characters.

- A file without text (a scan, an image, `.doc`, `.xls`) gives an error, never an empty text.
- When some pages of a PDF have little or no text, the first part carries a `warning` with their
  numbers.
- Plain text that is not UTF-8 is read as Windows-1254 (Turkish).

### record_actions

Takes `model` * and `res_id` *. Returns the buttons Odoo shows this user in the header of the record's
form at that moment, hidden ones left out.

| Key | Meaning |
| --- | --- |
| `label` | The text on the button |
| `method` | Run it with `call_method`, passing `context` |
| `window` | The button opens a window of this model that asks for details |
| `context` | Context of the button |
| `confirm` | The question Odoo asks first |

Buttons that lead to a list or a report are not included.

### record_history

| Argument | Default | Description |
| --- | --- | --- |
| `model` *, `res_id` * | | |
| `field` | | Only the changes of this field |
| `limit` | `50` | |

Returns the changes, newest first: date (UTC), user, field, old and new value. Odoo keeps the history of
some fields only; `tracked_fields` lists them, so "never changed" can be told from "not recorded". The
model must have a chatter.

## Showing

These open the [embedded view](a2ui.md). The assistant itself receives a short text with the same data.

### odoo_show

| Argument | Default | Description |
| --- | --- | --- |
| `model` * | | |
| `domain` | `[]` | |
| `limit` | `10` | At most 50 |
| `order` | model order | |
| `view` | automatic | `table` or `cards`. Automatic: several records as a table, one as its card |

What is shown comes from the [card layout](card_layouts.md) of the model.

### odoo_summary

Takes a `title` * and 1 to 6 `blocks` *. A block without `groupby` shows large figures, a block with it
shows one row per group.

| Key of a block | Default | Description |
| --- | --- | --- |
| `model` * | | |
| `title` | model name | |
| `domain` | `[]` | |
| `groupby` | | One field; dates with a period, e.g. `date_order:month` |
| `measures` | `["__count"]` | `__count` or `field:function` with `sum`, `avg`, `min`, `max`, `count`, `count_distinct` |
| `order` | largest first, dates in time order | |
| `limit` | `10` | Number of groups, at most 30 |

```json
{
  "title": "Sales this month",
  "blocks": [
    {"model": "sale.order", "domain": [["state", "=", "sale"]],
     "measures": ["amount_total:sum", "__count"]},
    {"model": "sale.order", "domain": [["state", "=", "sale"]],
     "groupby": "partner_id", "measures": ["amount_total:sum"], "limit": 5}
  ]
}
```

The figures are computed by Odoo. When amounts in different currencies are added up, the view says so.

### create_with_form

| Argument | Description |
| --- | --- |
| `model` * | |
| `values` | What is already known; the user can still change it |
| `fields` | Other fields worth asking |
| `form_id` | Set by the view only |

Required fields without a value are added by themselves. Opening the form creates nothing. Lines, files
and read-only fields cannot be asked; lines given in `values` are saved with the record.

## Changing

Every call to these tools is written to the [change log](change_log.md), refused ones included.

### create_records

| Argument | Description |
| --- | --- |
| `model` * | |
| `values` * | A list with one object per new record |
| `context` | |

Returns the ids of the new records.

### update_records

Takes `model` *, an optional `context`, and the changes in one of two forms:

| Form | Arguments |
| --- | --- |
| The same values on all records | `ids` and `values` |
| Different values per record | `records`: a list of `{"id": …, "values": {…}}` |

```json
{
  "model": "product.template",
  "records": [
    {"id": 12, "values": {"list_price": 149.90}},
    {"id": 15, "values": {"list_price": 89.50}}
  ]
}
```

It is all or nothing: if one record is refused, none is changed and the error names the record.

### delete_records

Takes `model` * and `ids` *. The deletion is permanent. Where a model can be archived, the assistant is
told to prefer that.

`update_records` and `delete_records` refuse an empty list and ids that do not exist. The ORM accepts
both silently, and the assistant would report a change that never happened.

### call_method

Same arguments as [`call_read_method`](#call_read_method). Runs business steps such as
`action_confirm` or `action_post`, and any other public method of the model.

`create`, `write`, `unlink`, the writing methods of the web client and the reading methods are refused
here, with the name of the tool to use. Otherwise a permanent permission given for confirming orders
would also cover deleting.

Methods whose name starts with an underscore can never be called.
