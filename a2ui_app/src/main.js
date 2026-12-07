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

const A2UI_MIME_TYPE = 'application/a2ui+json';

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

/** Feed the A2UI messages embedded in a tool result to the renderer; show errors in the status line. */
function render(result) {
  if (result.isError) {
    setStatus(resultText(result) || 'The action failed.', true);
    return;
  }
  const block = (result.content || []).find(
    item => item.type === 'resource' && item.resource?.mimeType === A2UI_MIME_TYPE,
  );
  if (!block) {
    return;
  }
  try {
    processor.processMessages(JSON.parse(block.resource.text));
    setStatus('');
  } catch (error) {
    console.error('[bigmcp] invalid A2UI payload', error);
    setStatus(`Could not display the result: ${error.message}`, true);
  }
}

/**
 * A2UI action -> MCP tool call. The server names the tool in the event and puts its arguments
 * in the event context, so a click on a button is forwarded as is.
 */
async function onAction(action) {
  setStatus('Working…');
  try {
    render(await app.callServerTool({name: action.name, arguments: action.context}));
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

const processor = new MessageProcessor([basicCatalog], onAction);
processor.onSurfaceCreated(surface => {
  const element = document.createElement('a2ui-surface');
  element.surface = surface;
  surfaceElement.replaceChildren(element);
});

const app = new App({name: 'bigmcp-a2ui', version: '1.0.0'});
// Handlers are set before connecting so the first tool result cannot be missed.
app.ontoolresult = render;
app.onhostcontextchanged = applyHostContext;
await app.connect();
applyHostContext(app.getHostContext());
