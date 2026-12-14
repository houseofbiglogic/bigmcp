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
import {Context, basicCatalog} from '@a2ui/lit/v0_9'; // also registers <a2ui-surface>
import {renderMarkdown} from '@a2ui/markdown-it';
import {ContextProvider} from '@lit/context';
import {MessageProcessor} from '@a2ui/web_core/v0_9';

// The entry tool this view belongs to; the view calls it again itself when the host withholds the view data.
const ENTRY_TOOL = 'odoo_show';
// Key of the tool result's _meta that carries the A2UI messages (A2UI_META_KEY in models/mcp_server.py).
const A2UI_META_KEY = 'bigmcp/a2ui';
// Marks the view's own tool calls so the server log can tell them from the assistant's (CALLER_META_KEY in
// controllers/mcp.py). Diagnostic only: the host may drop it, and the server bases no decision on it.
const CALLER_META = {'bigmcp/caller': 'view'};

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

/** Feed the A2UI messages of a tool result to the renderer; show errors in the status line. */
function render(result) {
  if (result.isError) {
    setStatus(resultText(result) || 'The action failed.', true);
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

/**
 * Result of the entry tool, pushed by the host. The server sends the view data in the result's _meta,
 * which hosts keep out of the model's context. Some hosts (Claude Desktop, MCPJam) do not forward it to
 * the view: the view then runs the tool again itself with the same arguments, as results of its own
 * calls arrive complete.
 */
async function onToolResult(result) {
  if (result.isError || result._meta?.[A2UI_META_KEY] || !entryArguments) {
    render(result);
    return;
  }
  try {
    render(await app.callServerTool({name: ENTRY_TOOL, arguments: entryArguments, _meta: CALLER_META}));
  } catch (error) {
    console.error('[bigmcp] could not fetch the view data', error);
    setStatus(error.message || String(error), true);
  }
}

/**
 * A2UI action -> MCP tool call. The server names the tool in the event and puts its arguments
 * in the event context, so a click on a button is forwarded as is.
 */
async function onAction(action) {
  setStatus('Working…');
  try {
    render(await app.callServerTool({name: action.name, arguments: action.context, _meta: CALLER_META}));
  } catch (error) {
    setStatus(error.message || String(error), true);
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
const processor = new MessageProcessor([basicCatalog], onAction, {
  errorHandler: error => console.error('[bigmcp] A2UI error', error),
});
processor.onSurfaceCreated(surface => {
  const element = document.createElement('a2ui-surface');
  element.surface = surface;
  surfaceElement.replaceChildren(element);
});

// Arguments of the entry tool call, kept for calling it again (see onToolResult).
let entryArguments = null;

const app = new App({name: 'bigmcp-a2ui', version: '1.0.0'});
// Handlers are set before connecting so the first tool result cannot be missed.
app.ontoolinput = params => {
  entryArguments = params.arguments;
};
app.ontoolresult = onToolResult;
app.onhostcontextchanged = applyHostContext;
await app.connect();
applyHostContext(app.getHostContext());
