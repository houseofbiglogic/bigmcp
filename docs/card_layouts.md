# Card layouts

What a card shows is set under **Settings > Technical > BigMCP > MCP Card Layouts** (developer mode,
**MCP Admin** role). You need not start from scratch: the first time a model is shown, a layout is
created with the columns of its list view.

- **Fields:** add, remove and sort. Images and line fields (such as order lines) are possible too.
  Lines are included in new layouts of sales orders, purchase orders, invoices and transfers; add
  them by hand for other models and for older layouts.
- **Buttons:** **Add Form Buttons** brings in the buttons of the model's Odoo form, including those
  that open a window. Delete the ones you do not need and use **Visible On** to choose the records a
  button appears on; empty means every record. Only the buttons listed here can be pressed on a
  card.
- **Preview** shows the card with real records in a new tab. Buttons do not work in the preview.

::: tip NOTE
Layouts created before version 19.0.2.0.19 do not have the buttons that open windows. Press
**Add Form Buttons** once on those layouts.
:::
