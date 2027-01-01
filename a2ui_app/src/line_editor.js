/**
 * Editable lines of a record, such as the products of an order: change cells, add and remove lines.
 *
 * The rows live in the data model as [{id, section, locked, cells, labels}]; id 0 is a line added here. The server
 * compares them with the rows it sent and writes only the differences (models/mcp_line_form.py). A component of its
 * own, because A2UI repeats components over a list but cannot add to or remove from that list.
 */
import {A2uiLitElement} from '@a2ui/lit/v0_9';
import {ActionSchema, DynamicValueSchema} from '@a2ui/web_core/v0_9';
import {css, html, nothing} from 'lit';
import {z} from 'zod';
import {comboStyles} from './record_combo.js';

class LineEditorElement extends A2uiLitElement {
  static tagName = 'odoo-line-editor';

  static styles = [
    comboStyles,
    css`
      :host {
        display: block;
        width: 100%;
        min-width: 0;
        font-size: 13px;
      }
      .odoo-editor-label {
        margin-bottom: 4px;
        font-size: 14px;
        font-weight: 600;
      }
      .odoo-editor-line {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
        gap: 6px;
        align-items: end;
        padding: 8px 0;
        border-bottom: 1px solid var(--a2ui-color-border, #ccc);
      }
      .odoo-editor-cell {
        min-width: 0;
      }
      .odoo-editor-wide {
        grid-column: 1 / -1;
      }
      .odoo-editor-cell > span {
        display: block;
        font-size: 12px;
        opacity: 0.75;
      }
      .odoo-editor-input {
        box-sizing: border-box;
        width: 100%;
        padding: 8px;
        font: inherit;
        color: var(--a2ui-color-on-input, #333);
        background-color: var(--a2ui-color-input, #fff);
        border: var(--a2ui-border, 1px solid var(--a2ui-color-border, #ccc));
        border-radius: var(--a2ui-spacing-m, 4px);
      }
      .odoo-editor-input:disabled {
        opacity: 0.6;
      }
      .odoo-editor-number {
        text-align: right;
      }
      .odoo-editor-link {
        padding: 6px 0;
        font: inherit;
        color: var(--a2ui-color-primary, #17e);
        text-align: left;
        cursor: pointer;
        background: none;
        border: none;
      }
      .odoo-editor-hint {
        font-size: 12px;
        opacity: 0.75;
      }
    `,
  ];

  static properties = {searching: {state: true}};

  constructor() {
    super();
    this.searching = ''; // the cell whose search the shared 'choices' belong to
  }

  setCell(props, index, name, value, label) {
    props.setRows(
      props.rows.map((row, position) =>
        position === index
          ? {...row, cells: {...row.cells, [name]: value}, ...(label === undefined ? {} : {labels: {...row.labels, [name]: label}})}
          : row,
      ),
    );
  }

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    const rows = props.rows || [];
    return html`
      <div class="odoo-editor-label">${props.label}</div>
      ${rows.map((row, index) => this.renderRow(props, row, index))}
      ${props.canAdd
        ? html`<button type="button" class="odoo-editor-link" @click=${() => props.setRows([...rows, structuredClone(props.newRow)])}>
              + ${props.texts.add}
            </button>
            <div class="odoo-editor-hint">${props.texts.hint}</div>`
        : nothing}
    `;
  }

  renderRow(props, row, index) {
    const columns = row.section ? [{name: 'name', label: '', kind: 'text'}] : props.columns;
    return html`
      <div class="odoo-editor-line">
        ${columns.map(
          column => html`
            <label class=${['text', 'record'].includes(column.kind) ? 'odoo-editor-cell odoo-editor-wide' : 'odoo-editor-cell'}>
              <span>${column.label}</span>
              ${this.renderCell(props, row, index, column)}
            </label>
          `,
        )}
        ${props.canDelete || !row.id
          ? html`<button
              type="button"
              class="odoo-editor-link"
              @click=${() => props.setRows(props.rows.filter((_row, position) => position !== index))}
            >
              ✕ ${props.texts.remove}
            </button>`
          : nothing}
      </div>
    `;
  }

  renderCell(props, row, index, column) {
    const {name, kind} = column;
    const value = row.cells[name];
    const locked = row.locked.includes(name);
    const set = event => this.setCell(props, index, name, event.target.value);
    if (kind === 'record' && !locked) {
      const cell = `${index}.${name}`;
      return html`<odoo-record-combo
        .label=${column.label}
        .text=${row.labels[name] || ''}
        .options=${this.searching === cell ? props.choices || [] : []}
        .onSearch=${text => {
          this.searching = cell;
          props.setQuery({text, model: column.model, domain: column.domain});
          props.search();
        }}
        .onChoose=${option => this.setCell(props, index, name, option ? [option.value] : [], option?.label ?? '')}
      ></odoo-record-combo>`;
    }
    if (kind === 'record') {
      return html`<input type="text" class="odoo-editor-input" disabled .value=${row.labels[name] || ''} />`;
    }
    if (kind === 'check') {
      return html`<input
        type="checkbox"
        ?disabled=${locked}
        .checked=${Boolean(value)}
        @change=${event => this.setCell(props, index, name, event.target.checked)}
      />`;
    }
    if (kind === 'choice') {
      return html`<select
        class="odoo-editor-input"
        ?disabled=${locked}
        @change=${event => this.setCell(props, index, name, event.target.value ? [event.target.value] : [])}
      >
        <option value="" ?selected=${!value?.length}></option>
        ${column.options.map(
          option => html`<option value=${option.value} ?selected=${value?.includes(option.value)}>${option.label}</option>`,
        )}
      </select>`;
    }
    if (kind === 'text') {
      return html`<textarea class="odoo-editor-input" rows="2" ?disabled=${locked} .value=${value || ''} @input=${set}></textarea>`;
    }
    return html`<input
      type=${kind === 'date' ? 'date' : 'text'}
      inputmode=${kind === 'number' ? 'decimal' : nothing}
      class=${kind === 'number' ? 'odoo-editor-input odoo-editor-number' : 'odoo-editor-input'}
      ?disabled=${locked}
      .value=${value || ''}
      @input=${set}
    />`;
  }
}

export const LineEditor = {
  name: 'LineEditor',
  schema: z
    .object({
      label: z.string(),
      columns: z.array(z.record(z.any())), // {name, label, kind, options?, model?, domain?}
      rows: DynamicValueSchema,
      // The row a new line starts with. Not called 'template': the renderer takes that name for a list of children.
      newRow: z.record(z.any()),
      canAdd: z.boolean(),
      canDelete: z.boolean(),
      texts: z.record(z.string()),
      query: DynamicValueSchema, // {text, model, domain}: written here, read by the 'search' action
      choices: DynamicValueSchema,
      search: ActionSchema,
    })
    .strict(),
  tagName: LineEditorElement.tagName,
  element: LineEditorElement,
};
