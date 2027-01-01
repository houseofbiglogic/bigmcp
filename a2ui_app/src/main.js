/**
 * BigMCP A2UI app: draws the A2UI messages BigMCP's tools return and sends button clicks back as tool calls.
 *
 * The host (Claude) opens this page in a sandboxed iframe next to the result of an entry tool such as
 * odoo_show. The iframe cannot reach Odoo itself (no network, no storage): everything goes through
 * the host with tools/call, and all state lives in the A2UI data model.
 */
import {
  App,
  applyDocumentTheme,
  applyHostFonts,
  applyHostStyleVariables,
} from '@modelcontextprotocol/ext-apps/app-with-deps';
import {Context} from '@a2ui/lit/v0_9'; // also registers <a2ui-surface>
import {renderMarkdown} from '@a2ui/markdown-it';
import {ContextProvider} from '@lit/context';
import {MessageProcessor} from '@a2ui/web_core/v0_9';
import {odooCatalog} from './catalog.js';

// The entry tools this view belongs to; the view calls them again itself when the host withholds the view data.
const SHOW_TOOL = 'odoo_show';
const FORM_TOOL = 'create_with_form';
const SUMMARY_TOOL = 'odoo_summary';
// The tool the form's Save button calls.
const SUBMIT_TOOL = 'submit_form';
// Tools that look something up while the user fills in a form: they run next to anything else, without a "Working…".
const SEARCH_TOOL = 'search_choices';
const WIZARD_CHANGE_TOOL = 'wizard_change';
// Tools that work inside a card; their errors are shown there, as the status line may be scrolled out of sight.
const CARD_TOOLS = new Set([
  'save_record', 'odoo_action', 'run_wizard', WIZARD_CHANGE_TOOL, 'add_note', 'schedule_activity', 'complete_activity',
]);
// Tools that change something in Odoo; the assistant is told what the user did with them.
const CHANGING_TOOLS = new Set([
  SUBMIT_TOOL, 'save_record', 'odoo_action', 'odoo_bulk_action', 'run_wizard', 'add_note', 'schedule_activity', 'complete_activity',
]);
// Event of the Cancel and Back buttons inside a card: handled here, the server has nothing to undo.
const CANCEL_EDIT_EVENT = 'cancel_edit';
// Event of the card's "Open in Odoo" button: a link for the host to open, not a tool.
const OPEN_LINK_EVENT = 'open_link';
// Key of the tool result's _meta that carries the A2UI messages (A2UI_META_KEY in models/mcp_server.py).
const A2UI_META_KEY = 'bigmcp/a2ui';
// Marks the view's own tool calls so the server log can tell them from the assistant's (CALLER_META_KEY in
// controllers/mcp.py). Diagnostic only: the host may drop it, and the server bases no decision on it.
const CALLER_META = {'bigmcp/caller': 'view'};
// How many of the user's actions the assistant is reminded of.
const MAX_TOLD = 20;

const statusElement = document.getElementById('status');
const surfaceElement = document.getElementById('surface');

function setStatus(text, isError = false) {
  statusElement.textContent = text;
  statusElement.classList.toggle('error', isError);
}

/** Text blocks of a tool result; an error result carries the Odoo error message there. */
function resultText(result) {
  return (result.content || [])
    .filter(block => block.type === 'text')
    .map(block => block.text)
    .join('\n');
}

/** Error message of a tool result for the user: without the exception class, which is meant for the assistant. */
function errorText(result) {
  return resultText(result).replace(/^(User|Validation|Access)Error: /, '') || 'The action failed.';
}

/** Feed the A2UI messages of a tool result to the renderer; show errors in the status line. */
function render(result) {
  if (result.isError) {
    setStatus(errorText(result), true);
    return;
  }
  const messages = result._meta?.[A2UI_META_KEY];
  if (!messages) {
    console.error('[bigmcp] tool result without A2UI messages', Object.keys(result));
    setStatus('The tool result carries no view data.', true);
    return;
  }
  try {
    processor.processMessages(messages);
    setStatus('');
  } catch (error) {
    console.error('[bigmcp] invalid A2UI payload', error);
    setStatus(`Could not display the result: ${error.message}`, true);
  }
}

/** Id of the form a create_with_form result announces in its text; null for the result of odoo_show. */
function formIdOf(result) {
  try {
    return JSON.parse(resultText(result)).form_id || null;
  } catch {
    return null;
  }
}

/**
 * Result of the entry tool, pushed by the host. The server sends the view data in the result's _meta,
 * which hosts keep out of the model's context. Some hosts (Claude Desktop, MCPJam) do not forward it to
 * the view: the view then runs the tool again itself with the same arguments, as results of its own
 * calls arrive complete. A form keeps its id in that second call: the server then shows the saved record
 * instead of an empty form when the user comes back to a conversation whose form was already saved.
 */
async function onToolResult(result) {
  if (result.isError || result._meta?.[A2UI_META_KEY] || !entryArguments) {
    render(result);
    return;
  }
  const formId = formIdOf(result);
  const call = formId
    ? {name: FORM_TOOL, arguments: {...entryArguments, form_id: formId}}
    : {name: entryArguments.blocks ? SUMMARY_TOOL : SHOW_TOOL, arguments: entryArguments};
  try {
    render(await app.callServerTool({...call, _meta: CALLER_META}));
  } catch (error) {
    console.error('[bigmcp] could not fetch the view data', error);
    setStatus(error.message || String(error), true);
  }
}

/**
 * A2UI action -> MCP tool call. The server names the tool in the event and puts its arguments
 * in the event context, so a click on a button is forwarded as is. Clicks made while a call is running
 * are ignored: a double click on Save must not send the form twice.
 */
async function onAction(action) {
  if (action.name === OPEN_LINK_EVENT) {
    await openLink(action.context.url);
    return;
  }
  if (action.name === CANCEL_EDIT_EVENT) {
    lookUps.clear();
    closeEditForm(action.context.card);
    return;
  }
  if (action.name === SEARCH_TOOL || action.name === WIZARD_CHANGE_TOOL) {
    await lookUp(action);
    return;
  }
  if (working) {
    return;
  }
  working = true;
  lookUps.clear(); // a recalculated window arriving after this must not cover the outcome
  if (action.name === SUBMIT_TOOL) {
    // Below the form, next to the Save button: the top of a long form may be scrolled out of sight.
    surfaceElement.after(statusElement);
  }
  setStatus('Working…');
  try {
    const result = await app.callServerTool({name: action.name, arguments: action.context, _meta: CALLER_META});
    if (CARD_TOOLS.has(action.name) && result.isError) {
      setStatus('');
      showCardError(cardId(action.context), errorText(result));
      return;
    }
    render(result);
    if (CHANGING_TOOLS.has(action.name) && !result.isError) {
      await tellAssistant(resultText(result));
    }
  } catch (error) {
    setStatus(error.message || String(error), true);
  } finally {
    working = false;
  }
}

/**
 * Calls made while the user is typing: a search in a record box, or recalculating a window after a field changed.
 * Only the answer to the latest call counts, and none once a button was pressed. A recalculated window is also dropped
 * when the user typed on in the meantime: it would overwrite the text, and the next call carries everything anyway.
 */
async function lookUp(action) {
  const {name, context} = action;
  if (name === WIZARD_CHANGE_TOOL && working) {
    return;
  }
  const key = context.key ?? cardId(context);
  const call = Symbol(name);
  lookUps.set(key, call);
  const formPath = `/wizard/${key}/form`;
  const sent = JSON.stringify(context.form);
  try {
    const result = await app.callServerTool({name, arguments: context, _meta: CALLER_META});
    if (lookUps.get(key) !== call) {
      return;
    }
    if (name === WIZARD_CHANGE_TOOL && JSON.stringify(processor.model.getSurface('main').dataModel.get(formPath)) !== sent) {
      return;
    }
    if (result.isError && name === WIZARD_CHANGE_TOOL) {
      showCardError(key, errorText(result));
      return;
    }
    render(result);
  } catch (error) {
    setStatus(error.message || String(error), true);
  }
}

/** Id of a record's card, as the server builds it (_card_id in models/mcp_a2ui.py). */
function cardId({model, res_id: resId}) {
  return `${model.replaceAll('.', '-')}-${resId}`;
}

/** Show the card's own content again; its components are still there, only the card pointed to the form. */
function closeEditForm(card) {
  showCardError(card, '');
  processor.processMessages([{
    version: 'v0.9',
    updateComponents: {surfaceId: 'main', components: [{id: card, component: 'Card', child: `${card}_column`}]},
  }]);
}

/** Write an error inside the card; an empty text removes it. */
function showCardError(card, text) {
  processor.processMessages([{
    version: 'v0.9',
    updateDataModel: {surfaceId: 'main', path: `/errors/${card}`, value: text},
  }]);
}

/**
 * Open a page in the user's browser. The sandboxed iframe may not do this itself, so the host is asked; it can
 * refuse, or not support links at all, and the address is then shown for the user to copy.
 */
async function openLink(url) {
  let opened = false;
  try {
    opened = !(await app.openLink({url})).isError;
  } catch (error) {
    console.warn('[bigmcp] the host did not open the link', error);
  }
  setStatus(opened ? '' : url, !opened);
}

/**
 * Let the assistant know what the user did in the view; it reads this with the user's next message. Every update
 * replaces the previous one, so all of them are sent again each time.
 * Not every host supports it, and the record is saved either way, so a failure is only logged.
 */
async function tellAssistant(text) {
  told.push(text);
  try {
    await app.updateModelContext({content: [{type: 'text', text: told.slice(-MAX_TOLD).join('\n')}]});
  } catch (error) {
    console.warn('[bigmcp] the host did not take the model context update', error);
  }
}

/** Follow the host's theme, colours and fonts. */
function applyHostContext(context) {
  if (context?.theme) {
    applyDocumentTheme(context.theme);
  }
  if (context?.styles?.variables) {
    applyHostStyleVariables(context.styles.variables);
  }
  if (context?.styles?.css?.fonts) {
    applyHostFonts(context.styles.css.fonts);
  }
}

// Text components render Markdown through the renderer provided to everything below the surface container.
new ContextProvider(surfaceElement, {
  context: Context.markdown,
  initialValue: (value, options) => Promise.resolve(renderMarkdown(value, options)),
});

// Rendering problems the processor reports without throwing (bad binding, unknown action...) are logged.
const processor = new MessageProcessor([odooCatalog], onAction, {
  errorHandler: error => console.error('[bigmcp] A2UI error', error),
});
processor.onSurfaceCreated(surface => {
  const element = document.createElement('a2ui-surface');
  element.surface = surface;
  surfaceElement.replaceChildren(element);
});

// Arguments of the entry tool call, kept for calling it again (see onToolResult).
let entryArguments = null;
// Whether a button's tool call is running (see onAction).
let working = false;
// The latest lookup per record box or window (see lookUp).
const lookUps = new Map();
// What the assistant was told so far (see tellAssistant).
const told = [];

const app = new App({name: 'bigmcp-a2ui', version: '1.0.0'});
// Handlers are set before connecting so the first tool result cannot be missed.
app.ontoolinput = params => {
  entryArguments = params.arguments;
};
app.ontoolresult = onToolResult;
app.onhostcontextchanged = applyHostContext;
await app.connect();
applyHostContext(app.getHostContext());
