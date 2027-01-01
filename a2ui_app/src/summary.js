/**
 * Boxes of the summary view (odoo_summary):
 * - Stats: a few large figures; clicking them opens the records behind them;
 * - GroupTable: one row per group, a bar showing its share of the largest one; clicking a row opens its records.
 */
import {A2uiLitElement} from '@a2ui/lit/v0_9';
import {ActionSchema} from '@a2ui/web_core/v0_9';
import {css, html, nothing} from 'lit';
import {z} from 'zod';

class StatsElement extends A2uiLitElement {
  static tagName = 'odoo-stats';

  static styles = css`
    :host {
      display: block;
      width: 100%;
    }
    .odoo-stats {
      display: flex;
      flex-wrap: wrap;
      gap: 12px 32px;
      width: 100%;
      padding: 0;
      font: inherit;
      color: inherit;
      text-align: left;
      cursor: pointer;
      background: none;
      border: none;
    }
    .odoo-stat-value {
      display: block;
      font-size: 24px;
      font-weight: 600;
    }
    .odoo-stat-label {
      font-size: 13px;
      opacity: 0.7;
    }
  `;

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    return html`
      <button type="button" class="odoo-stats" @click=${() => props.action()}>
        ${props.items.map(
          ({label, value}) => html`<span><span class="odoo-stat-value">${value || '—'}</span><span class="odoo-stat-label">${label}</span></span>`,
        )}
      </button>
    `;
  }
}

export const Stats = {
  name: 'Stats',
  schema: z.object({items: z.array(z.object({label: z.string(), value: z.string()})), action: ActionSchema}).strict(),
  tagName: StatsElement.tagName,
  element: StatsElement,
};

class GroupTableElement extends A2uiLitElement {
  static tagName = 'odoo-group-table';

  static styles = css`
    :host {
      display: block;
      width: 100%;
      min-width: 0;
      overflow-x: auto;
    }
    .odoo-groups {
      width: 100%;
      font-size: 14px;
      border-collapse: collapse;
    }
    .odoo-groups th,
    .odoo-groups td {
      padding: 6px 8px;
      text-align: left;
      border-bottom: 1px solid var(--a2ui-color-border, #ccc);
    }
    .odoo-groups th {
      font-size: 12px;
      white-space: nowrap;
      opacity: 0.75;
    }
    .odoo-groups .odoo-group-number {
      text-align: right;
      white-space: nowrap;
    }
    .odoo-group-row {
      cursor: pointer;
    }
    .odoo-group-row:hover {
      background: rgba(127, 127, 127, 0.12);
    }
    .odoo-group-name {
      padding: 0;
      font: inherit;
      color: inherit;
      text-align: left;
      cursor: pointer;
      background: none;
      border: none;
    }
    .odoo-group-bar {
      height: 4px;
      margin-top: 3px;
      background: var(--a2ui-color-primary, #17e);
      border-radius: 2px;
      opacity: 0.6;
    }
    .odoo-group-total td {
      font-weight: 600;
      border-bottom: none;
    }
  `;

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    const cellClass = index => (props.columns[index].numeric ? 'odoo-group-number' : '');
    return html`
      <table class="odoo-groups">
        <thead>
          <tr>
            ${props.columns.map((column, index) => html`<th scope="col" class=${cellClass(index)}>${column.label}</th>`)}
          </tr>
        </thead>
        <tbody>
          ${props.rows.map(
            row => html`
              <tr class="odoo-group-row" @click=${() => row.action()}>
                ${row.cells.map(
                  (cell, index) => html`<td class=${cellClass(index)}>
                    ${index
                      ? cell
                      : html`<button type="button" class="odoo-group-name">${cell}</button>
                          <div class="odoo-group-bar" style=${`width: ${Math.round(row.share * 100)}%`}></div>`}
                  </td>`,
                )}
              </tr>
            `,
          )}
          <tr class="odoo-group-total">${props.total.map((cell, index) => html`<td class=${cellClass(index)}>${cell}</td>`)}</tr>
        </tbody>
      </table>
    `;
  }
}

export const GroupTable = {
  name: 'GroupTable',
  schema: z
    .object({
      columns: z.array(z.object({label: z.string(), numeric: z.boolean()})).min(1),
      rows: z.array(z.object({cells: z.array(z.string()), share: z.number(), action: ActionSchema})),
      total: z.array(z.string()),
    })
    .strict(),
  tagName: GroupTableElement.tagName,
  element: GroupTableElement,
};
