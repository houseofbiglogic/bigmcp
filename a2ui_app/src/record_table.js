/**
 * Table of Odoo records, one row per record; the A2UI basic catalog has no table of its own.
 *
 * Clicking a row opens the record's card below it, so a list stays compact while the fields, pictures and
 * buttons of every record remain one click away. Cells are bound to the same data as the cards: when a button
 * changes a record, its row follows. Which rows are open or selected is known to this element only.
 *
 * Column headers sort and the pager moves through the whole result: both write the wanted order and offset to the data
 * model and fire 'pageAction', on which the server replaces this component. Selected rows can be given to one of the
 * 'bulk' buttons; a button counts and processes only the selected records it applies to.
 */
import {A2uiLitElement} from '@a2ui/lit/v0_9';
import {ActionSchema, ComponentIdSchema, DynamicStringSchema, DynamicValueSchema} from '@a2ui/web_core/v0_9';
import {css, html, nothing} from 'lit';
import {z} from 'zod';

class RecordTableElement extends A2uiLitElement {
  static tagName = 'odoo-record-table';

  static properties = {open: {state: true}, selected: {state: true}};

  static styles = css`
    :host {
      display: block;
      width: 100%;
      min-width: 0;
    }
    .odoo-table-scroll {
      overflow-x: auto;
      container-type: inline-size;
    }
    /* A wide table scrolls sideways under an open card: the card keeps the visible width and stays in place. */
    .odoo-table-card {
      position: sticky;
      left: 8px;
      box-sizing: border-box;
      width: calc(100cqw - 16px);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }
    th,
    td {
      padding: 8px;
      text-align: left;
      border-bottom: 1px solid var(--a2ui-color-border, #ccc);
    }
    th {
      font-size: 12px;
      white-space: nowrap;
      opacity: 0.75;
    }
    .odoo-table-row {
      cursor: pointer;
    }
    .odoo-table-row:hover {
      background: rgba(127, 127, 127, 0.12);
    }
    .odoo-table-row td {
      max-width: 220px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .odoo-table-number {
      text-align: right;
    }
    .odoo-table-check {
      width: 1px;
      cursor: default;
    }
    .odoo-table-sort {
      padding: 0;
      font: inherit;
      color: inherit;
      cursor: pointer;
      background: none;
      border: none;
    }
    .odoo-table-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: flex-end;
      padding: 8px 0;
      font-size: 13px;
    }
    .odoo-table-bar button {
      padding: 4px 12px;
      font: inherit;
      color: inherit;
      cursor: pointer;
      background: none;
      border: 1px solid var(--a2ui-color-border, #ccc);
      border-radius: 6px;
    }
    .odoo-table-bar button:disabled {
      cursor: default;
      opacity: 0.4;
    }
    .odoo-table-bar .odoo-table-bulk {
      color: var(--a2ui-color-on-primary, #fff);
      background: var(--a2ui-color-primary, #17e);
      border-color: transparent;
    }
    .odoo-table-notice {
      padding: 8px 0;
      font-size: 13px;
      white-space: pre-line;
    }
    .odoo-table-toggle {
      padding: 0;
      font: inherit;
      font-weight: 600;
      color: inherit;
      cursor: pointer;
      background: none;
      border: none;
    }
  `;

  constructor() {
    super();
    this.open = new Set(); // ids of the cards shown below their row
    this.selected = new Set(); // ids of the cards whose row is ticked
  }

  /** Sort on a column, or turn the order around when it is already sorted on. */
  sort(props, column) {
    const order = props.page?.order === column.sort ? `${column.sort} desc` : column.sort;
    this.show(props, {order, offset: 0});
  }

  show(props, page) {
    this.selected = new Set();
    props.setPage(page);
    props.pageAction();
  }

  select(cards, ticked) {
    const selected = new Set(this.selected);
    cards.forEach(card => (ticked ? selected.add(card) : selected.delete(card)));
    this.selected = selected;
  }

  runBulk(props, method, rows) {
    this.selected = new Set();
    props.setBulkChoice({method, res_ids: rows.map(row => row.resId)});
    props.bulkAction();
  }

  toggle(card) {
    const open = new Set(this.open);
    if (!open.delete(card)) {
      open.add(card);
    }
    this.open = open;
  }

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    const cellClass = index => (props.columns[index].numeric ? 'odoo-table-number' : '');
    // Rows can be ticked only while some button could use them.
    const selectable = props.bulk.length > 0 && props.rows.some(row => row.buttons?.length);
    const width = props.columns.length + (selectable ? 1 : 0);
    const cards = props.rows.map(row => row.cardId);
    return html`
      ${props.notice ? html`<div class="odoo-table-notice" role="status">${props.notice}</div>` : nothing}
      <div class="odoo-table-scroll">
        <table>
          <thead>
            <tr>
              ${selectable
                ? html`<th class="odoo-table-check">
                    <input
                      type="checkbox"
                      aria-label=${props.texts.selectAll}
                      .checked=${cards.every(card => this.selected.has(card))}
                      @change=${event => this.select(cards, event.target.checked)}
                    />
                  </th>`
                : nothing}
              ${props.columns.map((column, index) => html`<th scope="col" class=${cellClass(index)}>${this.renderHeader(props, column)}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${props.rows.map(row => this.renderRow(props, row, width, cellClass, selectable))}
          </tbody>
        </table>
      </div>
      ${this.renderBar(props)}
    `;
  }

  renderHeader(props, column) {
    if (!column.sort || props.total < 2) {
      return column.label;
    }
    const order = props.page?.order;
    const arrow = order === column.sort ? ' ▲' : order === `${column.sort} desc` ? ' ▼' : '';
    return html`<button type="button" class="odoo-table-sort" @click=${() => this.sort(props, column)}>${column.label}${arrow}</button>`;
  }

  /** Below the table: the buttons for the ticked rows and the pager; empty when neither is needed. */
  renderBar(props) {
    const offset = props.page?.offset || 0;
    const chosen = props.rows.filter(row => this.selected.has(row.cardId));
    const buttons = props.bulk
      .map(button => ({...button, rows: chosen.filter(row => row.buttons?.includes(button.method))}))
      .filter(button => button.rows.length);
    const paged = offset > 0 || props.total > props.rows.length;
    if (!buttons.length && !paged) {
      return nothing;
    }
    const move = step => this.show(props, {order: props.page?.order || '', offset: Math.max(0, offset + step)});
    return html`<div class="odoo-table-bar">
      ${buttons.map(
        button => html`<button type="button" class="odoo-table-bulk" @click=${() => this.runBulk(props, button.method, button.rows)}>
          ${button.label} (${button.rows.length})
        </button>`,
      )}
      ${paged
        ? html`<span>${offset + 1}–${offset + props.rows.length} / ${props.total}</span>
            <button type="button" ?disabled=${!offset} @click=${() => move(-props.limit)}>‹ ${props.texts.previous}</button>
            <button type="button" ?disabled=${offset + props.rows.length >= props.total} @click=${() => move(props.limit)}>
              ${props.texts.next} ›
            </button>`
        : nothing}
    </div>`;
  }

  /** The first cell holds a real button so the row can be opened with the keyboard; its click bubbles to the row. */
  renderRow(props, row, width, cellClass, selectable) {
    const open = this.open.has(row.cardId);
    return html`
      <tr class="odoo-table-row" @click=${() => this.toggle(row.cardId)}>
        ${selectable
          ? html`<td class="odoo-table-check" @click=${event => event.stopPropagation()}>
              <input
                type="checkbox"
                aria-label=${props.texts.select}
                ?disabled=${!row.buttons?.length}
                .checked=${this.selected.has(row.cardId)}
                @change=${event => this.select([row.cardId], event.target.checked)}
              />
            </td>`
          : nothing}
        ${row.cells.map(
          (cell, index) => html`
            <td class=${cellClass(index)} title=${cell}>
              ${index
                ? cell
                : html`<button type="button" class="odoo-table-toggle" aria-expanded=${open ? 'true' : 'false'}>
                    ${open ? '▾' : '▸'} ${cell}
                  </button>`}
            </td>
          `,
        )}
      </tr>
      ${open ? html`<tr><td colspan=${width}><div class="odoo-table-card">${this.renderNode(row.card)}</div></td></tr>` : nothing}
    `;
  }
}

export const RecordTable = {
  name: 'RecordTable',
  schema: z
    .object({
      // 'sort' is the field to sort on, empty for a column that cannot be sorted.
      columns: z.array(z.object({label: z.string(), numeric: z.boolean(), sort: z.string()})).min(1),
      // 'card' is resolved to the component to draw; 'cardId' repeats its id as a plain key for the open rows.
      rows: z.array(
        z.object({
          card: ComponentIdSchema.describe('REF:#/$defs/ComponentId|The card shown when the row is opened.'),
          cardId: z.string(),
          resId: z.number(),
          cells: z.array(DynamicStringSchema),
          buttons: DynamicValueSchema, // methods of the buttons the record offers at the moment
        }),
      ),
      total: z.number(),
      limit: z.number(),
      page: DynamicValueSchema, // {order, offset}: written here, read by 'pageAction'
      pageAction: ActionSchema,
      bulk: z.array(z.object({method: z.string(), label: z.string()})),
      bulkChoice: DynamicValueSchema, // {method, res_ids}: written here, read by 'bulkAction'
      bulkAction: ActionSchema,
      notice: DynamicStringSchema, // outcome of the last bulk action
      texts: z.record(z.string()),
    })
    .strict(),
  tagName: RecordTableElement.tagName,
  element: RecordTableElement,
};
