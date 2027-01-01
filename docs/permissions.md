# Permissions in Claude

Claude asks for your approval before it runs a tool and lets you allow a tool permanently. Because
creating, updating, deleting and business steps are separate tools, a permanent permission for one
never covers another: whoever always allows `call_method` in order to confirm orders still gets
asked before a record is deleted.

- The reading tools (listed in the [tool reference](tools.md)) can safely be allowed permanently.
- Keep the approval for `delete_records`.

These permissions are a convenience, not a barrier; the real safeguard is the user's Odoo access
rights (see [Security](security.md)).
