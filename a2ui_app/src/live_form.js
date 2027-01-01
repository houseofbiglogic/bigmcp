/**
 * Wraps the form of an Odoo window (wizard) and reports that a field was changed, so that the server can recalculate
 * the others: amounts, hidden fields, required fields. Text boxes report when they are left, choices at once.
 */
import {A2uiLitElement} from '@a2ui/lit/v0_9';
import {ActionSchema, ComponentIdSchema} from '@a2ui/web_core/v0_9';
import {html, nothing} from 'lit';
import {z} from 'zod';

class LiveFormElement extends A2uiLitElement {
  static tagName = 'odoo-live-form';

  render() {
    const props = this.controller?.props;
    if (!props) {
      return nothing;
    }
    return html`<div @change=${() => props.live && props.action()}>${this.renderNode(props.child)}</div>`;
  }
}

export const LiveForm = {
  name: 'LiveForm',
  schema: z
    .object({
      child: ComponentIdSchema,
      live: z.boolean(), // false when no field depends on another one
      action: ActionSchema,
    })
    .strict(),
  tagName: LiveFormElement.tagName,
  element: LiveFormElement,
};
