# Security

- **Every call runs as the user who owns the key.** Access rights and record rules apply as in the
  Odoo interface. The more privileged the account given to the assistant, the more it can do; prefer
  the least privileged suitable account.
- **An MCP role is mandatory.** A user without one is refused even with a valid key. To cut a user's
  assistant access, clearing the role is enough; deleting the key is not required.
- **Use MCP Read-only for those who only need answers.** The role limits the MCP tools only; the
  same API key used in another way, such as XML-RPC, still follows the user's Odoo rights.
- **Block sensitive models.** What no assistant should see belongs in **MCP Blocked Models**
  (see [Blocked models](settings.md#blocked-models)).
- **Mind shared keys.** On Claude's Team and Enterprise plans the whole organization uses the key of
  one connector (see [Connecting the assistant](connect.md)).
- **Give keys an expiry.** An expired key switches itself off. When an employee leaves or a device
  is lost, delete the key from the profile screen.
- **Use HTTPS.** The key travels as a header with every request.
- **MCP notes are not a barrier.** The assistant may ignore a note; build real restrictions with
  Odoo access rights.
- **Changes are traceable.** Calls that may change data are kept in the change log (see [Change log](change_log.md));
  every tool call is also written to the Odoo server log with the user, the tool and the parameters.
  Secret values are masked in both.
