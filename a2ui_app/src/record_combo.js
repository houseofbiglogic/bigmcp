/**
 * A search box over the records of a large Odoo model; the choices are looked up in Odoo while the user types.
 *
 * <odoo-record-combo> is the bare box, used by the RecordPicker component and in the cells of LineEditor. The iframe
 * cannot reach Odoo itself: the box only asks for a search ('onSearch') and shows the options it is then given.
 */
import {A2uiLitElement} from '@a2ui/lit/v0_9';
import {ActionSchema, DynamicValueSchema} from '@a2ui/web_core/v0_9';
import {css, html, LitElement, nothing} from 'lit';
import {z} from 'zod';

// Time without typing before Odoo is searched.
const SEARCH_DELAY = 250;

class RecordComboElement extends LitElement {
  static properties = {
    label: {}, // accessible name of the box
    text: {}, // name of the chosen record, shown while the box is not being typed in
    options: {attribute: false}, // [{label, value}] found for the last search
    onSearch: {attribute: false}, // (text) => ask for options
    onChoose: {attribute: false}, // (option or null) => the user chose a record or emptied the box
    typed: {state: true},
  };

  constructor() {
    super();
    this.typed = null; // text being typed; null while the list is closed
  }

  /** Light DOM, like the A2UI elements: the styles of the surrounding component apply. */
  createRenderRoot() {
    return this;
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    clearTimeout(this.timer);
  }

  search(text, delay) {
    this.typed = text;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.onSearch(text.trim()), delay);
  }

  close() {
    clearTimeout(this.timer);
    this.typed = null;
  }

  choose(option) {
    this.close();
    this.onChoose(option);
  }

  /** Leaving the box without choosing keeps the record, unless the text was deleted. */
  onBlur() {
    if (this.typed === '' && this.text) {
      this.choose(null);
    } else {
      this.close();
    }
  }

  render() {
    const open = this.typed !== null;
    return html`
      <input
        type="text"
        class="odoo-combo-input"
        role="combobox"
        aria-expanded=${open ? 'true' : 'false'}
        aria-label=${this.label}
        placeholder="🔍"
        autocomplete="off"
        .value=${open ? this.typed : this.text || ''}
        @focus=${event => {
          this.search(this.text || '', 0);
          event.target.select();
        }}
        @input=${event => this.search(event.target.value, SEARCH_DELAY)}
        @change=${event => event.stopPropagation()}
        @blur=${() => this.onBlur()}
        @keydown=${event => event.key === 'Escape' && this.close()}
      />
      ${open && this.options?.length
        ? html`<div class="odoo-combo-options" role="listbox">
            ${this.options.map(
              // mousedown, not click: it comes before the input loses focus, and preventing it keeps the focus.
              option => html`<div
                class="odoo-combo-option"
                role="option"
                @mousedown=${event => {
                  event.preventDefault();
                  this.choose(option);
                }}
              >
                ${option.label}
              </div>`,
            )}
          </div>`
        : nothing}
    `;
  }
}
customElements.define('odoo-record-combo', RecordComboElement);

export const comboStyles = css`
  odoo-record-combo {
    display: block;
    width: 100%;
  }
  .odoo-combo-input {
    box-sizing: border-box;
    width: 100%;
    padding: 8px;
    font: inherit;
    font-weight: normal;
    color: var(--a2ui-color-on-input, #333);
    background-color: var(--a2ui-color-input, #fff);
    border: var(--a2ui-border, 1px solid var(--a2ui-color-border, #ccc));
    border-radius: var(--a2ui-spacing-m, 4px);
  }
  /* In the flow, not floating: the iframe is only as high as its content and would cut a floating list off. */
  .odoo-combo-options {
    max-height: 180px;
    overflow-y: auto;
    border: 1px solid var(--a2ui-color-border, #ccc);
    border-radius: 4px;
  }
  .odoo-combo-option {
    padding: 6px 8px;
    cursor: pointer;
  }
  .odoo-combo-option:hover {
    background: rgba(127, 127, 127, 0.18);
  }
`;

class RecordPickerElement extends A2uiLitElement {
  static tagName = 'odoo-record-picker';

  static styles = [
    comboStyles,
    css`
      :host {
        display: flex;
        flex-direction: column;
        gap: 4px;
        width: 100%;
      }
      .odoo-picker-label {
        font-size: var(--a2ui-label-font-size, var(--a2ui-font-size-s));
        font-weight: bold;
      }
      .odoo-picker-tag {
        display: inline-block;
        margin: 0 4px 4px 0;
        padding: 2px 8px;
        font: inherit;
        font-size: 13px;
        color: inherit;
        cursor: pointer;
        background: rgba(127, 127, 127, 0.18);
        border: none;
        border-radius: 10px;
      }
    `,
  ];

  constructor() {
    super();
    this.names = new Map(); // names of the records chosen here; the server only names those chosen before
  }

  /** The combo's own 'change' is stopped, as it only means typing; LiveForm must hear of a choice, though. */
  choose(props, value, option) {
    if (option) {
      this.names.set(option.value, option.label);
    }
    props.setValue(value);
    this.dispatchEvent(new Event('change', {bubbles: true}));
  }

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    const value = Array.isArray(props.value) ? props.value : [];
    const nameOf = id => this.names.get(id) ?? props.selected.find(option => option.value === id)?.label ?? id;
    const search = text => {
      props.setQuery({text});
      props.search();
    };
    return html`
      <span class="odoo-picker-label">${props.label}</span>
      ${props.multiple && value.length
        ? html`<div>
            ${value.map(
              id => html`<button type="button" class="odoo-picker-tag" @click=${() => this.choose(props, value.filter(item => item !== id))}>
                ${nameOf(id)} ✕
              </button>`,
            )}
          </div>`
        : nothing}
      <odoo-record-combo
        .label=${props.label}
        .text=${props.multiple || !value.length ? '' : nameOf(value[0])}
        .options=${(props.choices || []).filter(option => !props.multiple || !value.includes(option.value))}
        .onSearch=${search}
        .onChoose=${option => {
          if (props.multiple) {
            if (option) {
              this.choose(props, [...value, option.value], option);
            }
          } else {
            this.choose(props, option ? [option.value] : [], option);
          }
        }}
      ></odoo-record-combo>
    `;
  }
}

export const RecordPicker = {
  name: 'RecordPicker',
  schema: z
    .object({
      label: z.string(),
      value: DynamicValueSchema, // ids as text, like the value of a ChoicePicker
      multiple: z.boolean(),
      selected: z.array(z.object({label: z.string(), value: z.string()})), // names of the records chosen so far
      query: DynamicValueSchema, // {text}: written here, read by the 'search' action
      choices: DynamicValueSchema, // [{label, value}] found by the last search
      search: ActionSchema,
    })
    .strict(),
  tagName: RecordPickerElement.tagName,
  element: RecordPickerElement,
};
