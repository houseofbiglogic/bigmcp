/**
 * Parts of a record card the A2UI basic catalog draws poorly or not at all:
 * - FieldList: the fields of the record, labels and values in two aligned columns;
 * - LineTable: the lines of the record, such as the products of an order;
 * - Link: a text link for the right end of the card's title line;
 * - ErrorText: why an edited card could not be saved.
 */
import {A2uiLitElement} from '@a2ui/lit/v0_9';
import {ActionSchema, DynamicStringSchema, DynamicValueSchema} from '@a2ui/web_core/v0_9';
import {css, html, nothing} from 'lit';
import {z} from 'zod';

class FieldListElement extends A2uiLitElement {
  static tagName = 'odoo-field-list';

  static styles = css`
    :host {
      display: block;
      width: 100%;
    }
    .odoo-fields {
      display: grid;
      grid-template-columns: fit-content(40%) 1fr;
      gap: 6px 16px;
      align-items: baseline;
      margin: 0;
      font-size: 14px;
      line-height: 1.4;
    }
    .odoo-field-label {
      opacity: 0.7;
    }
    .odoo-field-value {
      margin: 0;
      white-space: pre-line;
      overflow-wrap: anywhere;
    }
    .odoo-field-empty {
      opacity: 0.4;
    }
  `;

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    return html`
      <dl class="odoo-fields">
        ${props.items.map(
          ({label, value}) => html`
            <dt class="odoo-field-label">${label}</dt>
            <dd class=${value ? 'odoo-field-value' : 'odoo-field-value odoo-field-empty'}>${value || '—'}</dd>
          `,
        )}
      </dl>
    `;
  }
}

export const FieldList = {
  name: 'FieldList',
  schema: z.object({items: z.array(z.object({label: z.string(), value: DynamicStringSchema}))}).strict(),
  tagName: FieldListElement.tagName,
  element: FieldListElement,
};

class LineTableElement extends A2uiLitElement {
  static tagName = 'odoo-line-table';

  static styles = css`
    :host {
      display: block;
      width: 100%;
      min-width: 0;
    }
    .odoo-lines-label {
      margin-bottom: 4px;
      font-size: 14px;
      font-weight: 600;
    }
    .odoo-lines-scroll {
      overflow-x: auto;
    }
    .odoo-lines {
      width: 100%;
      font-size: 13px;
      border-collapse: collapse;
    }
    .odoo-lines th,
    .odoo-lines td {
      padding: 6px 8px;
      text-align: left;
      vertical-align: top;
      white-space: pre-line;
      border-bottom: 1px solid var(--a2ui-color-border, #ccc);
    }
    .odoo-lines th {
      font-size: 12px;
      white-space: nowrap;
      opacity: 0.75;
    }
    .odoo-lines .odoo-line-number {
      text-align: right;
      white-space: nowrap;
    }
    .odoo-lines .odoo-line-text {
      font-style: italic;
    }
    .odoo-lines .odoo-line-section {
      font-weight: 600;
    }
  `;

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    const cellClass = index => (props.columns[index].numeric ? 'odoo-line-number' : '');
    return html`
      <div class="odoo-lines-label">${props.label}</div>
      <div class="odoo-lines-scroll">
        <table class="odoo-lines">
          <thead>
            <tr>
              ${props.columns.map((column, index) => html`<th scope="col" class=${cellClass(index)}>${column.label}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${(props.rows || []).map(row =>
              row.cells
                ? html`<tr>${row.cells.map((cell, index) => html`<td class=${cellClass(index)}>${cell}</td>`)}</tr>`
                : html`<tr>
                    <td colspan=${props.columns.length} class=${row.bold ? 'odoo-line-section' : 'odoo-line-text'}>${row.text}</td>
                  </tr>`,
            )}
          </tbody>
        </table>
      </div>
    `;
  }
}

export const LineTable = {
  name: 'LineTable',
  schema: z
    .object({
      label: z.string(),
      columns: z.array(z.object({label: z.string(), numeric: z.boolean()})),
      // [{cells: [text]}] for a line, [{text, bold}] for a section, a note or the "more lines" remark.
      rows: DynamicValueSchema,
    })
    .strict(),
  tagName: LineTableElement.tagName,
  element: LineTableElement,
};

class LinkElement extends A2uiLitElement {
  static tagName = 'odoo-link';

  static styles = css`
    :host {
      flex: none;
    }
    .odoo-link {
      padding: 0;
      font: inherit;
      font-size: 13px;
      color: var(--a2ui-color-primary, #17e);
      white-space: nowrap;
      cursor: pointer;
      background: none;
      border: none;
    }
    .odoo-link:hover {
      text-decoration: underline;
    }
  `;

  /** A button, not an anchor: the sandboxed iframe cannot follow links, onAction in main.js decides what happens. */
  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    return html`<button type="button" role="link" class="odoo-link" @click=${() => props.action()}>${props.label}</button>`;
  }
}

export const Link = {
  name: 'Link',
  schema: z.object({label: z.string(), action: ActionSchema}).strict(),
  tagName: LinkElement.tagName,
  element: LinkElement,
};

class ErrorTextElement extends A2uiLitElement {
  static tagName = 'odoo-error-text';

  static styles = css`
    .odoo-error-text {
      font-size: 13px;
      color: #c0392b;
    }
  `;

  render() {
    const text = this.controller?.props?.text;
    return text ? html`<div class="odoo-error-text" role="alert">${text}</div>` : nothing;
  }
}

export const ErrorText = {
  name: 'ErrorText',
  schema: z.object({text: DynamicStringSchema}).strict(),
  tagName: ErrorTextElement.tagName,
  element: ErrorTextElement,
};
