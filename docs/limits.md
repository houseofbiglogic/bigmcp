# Limits

Fixed limits keep screens readable and results small. They are constants in the code, not settings.

## Reading

| What | Limit |
| --- | --- |
| `search_read` | 80 records by default; the caller can ask for more |
| `read_file` | 50,000 characters per part |
| `record_history` | 50 changes by default |
| `list_models` | none |

## Tables and cards

| What | Limit |
| --- | --- |
| Records per page | 10 by default, 50 at most |
| Records in one bulk action | 50 |
| Lines shown on a card | 20; the number of the others is written below |
| Columns of the lines | 6 |
| Lines that can be edited on a card | records with up to 50 lines |
| Pictures on a card | scaled down to 256 pixels |
| Fields of an automatic layout | 6, plus picture and lines |

## Forms and windows

| What | Limit |
| --- | --- |
| Choices loaded with the form | 500; above that they are searched while typing |
| Results of such a search | 20 |
| An open Odoo window | valid for 24 hours |

## Summary and notes

| What | Limit |
| --- | --- |
| Blocks in a summary | 6 |
| Groups in a block | 10 by default, 30 at most; the total covers all groups |
| Records behind a figure | 10 per page |
| Messages on the notes screen | the latest 5 with text, 600 characters each |
| Activities on the notes screen | 10 |

## Not supported

- OAuth sign-in. Clients must be able to send an API key in the `Authorization` header.
- Scanned documents, images and the old `.doc` and `.xls` formats in `read_file`.
- Lines and files in the new-record form, and windows that need them.
- Notifications from Odoo to the assistant.
- Uploading files from the chat through a form.
