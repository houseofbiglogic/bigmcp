# API keys

An API key is a password that lets the assistant tell Odoo "I am this user". Each user generates
their own key from their own profile:

1. Click your user name at the top right and open **Preferences** (*My Profile*).
2. Switch to the **Security** tab.
3. Click **Add API Key**; Odoo asks for your password again first.
4. Enter a **description** (e.g. `Claude Desktop`) and pick a **duration**. When the duration
   expires the key stops working by itself; just generate a new one. Only administrators can create
   keys that never expire.
5. Odoo shows the key **only once**. Copy it and keep it somewhere safe; it cannot be displayed
   again once the window is closed.

If you lose the key or suspect it has been compromised, delete it on the same screen and generate a
new one.

::: warning
An API key is as valuable as your password. Do not share it by e-mail or chat; enter it only in the
settings of the assistant you connect.
:::
