/**
 * A2UI ChoicePicker drawn for Odoo forms; it replaces the basic catalog's own element.
 *
 * The stock element lists every option as a radio button, so a field with many records fills the screen and a
 * choice can never be taken back. Here short single choices are a dropdown, long ones a scrolling list with a
 * search box, and both offer an empty choice. Searching ignores case and accents, including the Turkish i's.
 */
import {css, html, nothing} from 'lit';
import {A2uiChoicePicker} from '@a2ui/web_core/v0_9/basic_catalog';

function fold(text) {
  return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replaceAll('ı', 'i');
}

class OdooChoicePickerElement extends A2uiChoicePicker.element {
  static tagName = 'odoo-choicepicker';

  static styles = [
    A2uiChoicePicker.element.styles,
    css`
      .odoo-choice-list {
        display: flex;
        flex-direction: column;
        gap: 4px;
        max-height: 180px;
        overflow-y: auto;
      }
      .a2ui-option-label {
        font-weight: normal;
      }
      .odoo-choice-select {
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
    `,
  ];

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    const selected = Array.isArray(props.value) ? props.value : [];
    const multiple = props.variant === 'multipleSelection';
    const labelId = `${this.domId}-label`;
    return html`
      <label id=${labelId}>${props.label}</label>
      ${multiple || props.filterable
        ? this.renderList(props, selected, multiple, labelId)
        : this.renderDropdown(props, selected, labelId)}
    `;
  }

  renderDropdown(props, selected, labelId) {
    return html`
      <select
        class="odoo-choice-select"
        aria-labelledby=${labelId}
        @change=${event => props.setValue(event.target.value ? [event.target.value] : [])}
      >
        <option value="" ?selected=${!selected.length}></option>
        ${props.options.map(
          option => html`<option value=${option.value} ?selected=${selected.includes(option.value)}>${option.label}</option>`,
        )}
      </select>
    `;
  }

  renderList(props, selected, multiple, labelId) {
    const choose = value => {
      if (!multiple) {
        props.setValue(value ? [value] : []);
      } else if (selected.includes(value)) {
        props.setValue(selected.filter(item => item !== value));
      } else {
        props.setValue([...selected, value]);
      }
    };
    const searched = fold(this.filter);
    const options = props.options.filter(option => fold(option.label).includes(searched));
    if (!multiple) {
      options.unshift({value: '', label: '—'});
    }
    return html`
      ${props.filterable
        ? html`<input
            type="text"
            class="a2ui-filter-input"
            placeholder="🔍"
            aria-label="Search"
            .value=${this.filter}
            @input=${event => (this.filter = event.target.value)}
          />`
        : nothing}
      <div class="odoo-choice-list" role=${multiple ? 'group' : 'radiogroup'} aria-labelledby=${labelId}>
        ${options.map(
          option => html`
            <label class="a2ui-option-label">
              <input
                type=${multiple ? 'checkbox' : 'radio'}
                name=${labelId}
                class="a2ui-option-input"
                .checked=${option.value ? selected.includes(option.value) : !selected.length}
                @change=${() => choose(option.value)}
              />
              <span>${option.label}</span>
            </label>
          `,
        )}
      </div>
    `;
  }
}

export const OdooChoicePicker = {
  ...A2uiChoicePicker,
  tagName: OdooChoicePickerElement.tagName,
  element: OdooChoicePickerElement,
};
