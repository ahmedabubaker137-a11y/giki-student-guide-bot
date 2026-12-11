const $ = (id) => document.getElementById(id);
const input = $('question');
const messages = $('messages');
const scope = $('scope');
const dialog = $('libraryDialog');
const search = $('sourceSearch');
let active = null;
let sources;
let libraryRequest;
let toastTimer;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function toast(text) {
  clearTimeout(toastTimer);
  $('toast').textContent = text;
  $('toast').classList.remove('hidden');
  toastTimer = setTimeout(() => $('toast').classList.add('hidden'), 4000);
}

function sourceLink(source, className, text) {
  let url;
  try { url = new URL(source.url); } catch { return element('span', className, text); }
  const official = url.hostname === 'giki.edu.pk' || url.hostname.endsWith('.giki.edu.pk');
  if (!official || url.protocol !== 'https:' || url.username || url.password) {
    return element('span', className, text);
  }
  const anchor = element('a', className, text);
  anchor.href = url.href;
  anchor.target = '_blank';
  anchor.rel = 'noopener noreferrer';
  return anchor;
}

function inline(target, text, references, allowBold = true) {
  const pattern = allowBold ? /(\*\*[^*]+\*\*|\[S\d+\])/g : /(\[S\d+\])/g;
  for (const part of text.split(pattern)) {
    const source = /^\[S\d+\]$/.test(part) && references.get(part.slice(1, -1));
    if (source) {
      const citation = sourceLink(source, 'cite', source.id);
      citation.setAttribute('aria-label', `${source.id}: ${source.title}`);
      target.append(citation);
    } else if (allowBold && part.startsWith('**') && part.endsWith('**')) {
      const strong = element('strong');
      inline(strong, part.slice(2, -2), references, false);
      target.append(strong);
    } else {
      target.append(part);
    }
  }
}

function renderMarkdown(target, text, references) {
  let paragraph = [];
  let list;
  function flush() {
    if (!paragraph.length) return;
    const node = element('p');
    inline(node, paragraph.join(' '), references);
    target.append(node);
    paragraph = [];
  }
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    const heading = line.match(/^#{1,6}\s+(.+)/);
    const item = line.match(/^([-*+]|\d+[.)])\s+(.+)/);
    if (item) {
      flush();
      const tag = /^\d/.test(item[1]) ? 'ol' : 'ul';
      if (list?.localName !== tag) {
        list = element(tag);
        if (tag === 'ol') list.start = parseInt(item[1], 10);
        target.append(list);
      }
      const li = element('li');
      inline(li, item[2], references);
      list.append(li);
      continue;
    }
    if (list && /^\s{2,}\S/.test(raw)) {
      inline(list.lastElementChild, ` ${line}`, references);
      continue;
    }
    list = undefined;
    if (!line || heading) flush();
    if (heading) {
      const title = element('h3');
      inline(title, heading[1], references);
      target.append(title);
    } else if (line) {
      paragraph.push(line);
    }
  }
  flush();
}

function button(text, action) {
  const node = element('button', 'message-action', text);
  node.type = 'button';
  node.addEventListener('click', action);
  return node;
}

function sourceMetadata(source) {
  const audience = { undergraduate: 'Undergraduate', graduate: 'Graduate', general: 'General' };
  return [source.edition || 'Edition not listed', audience[source.scope] || source.scope,
    source.page_count ? `${source.page_count} PDF ${source.page_count === 1 ? 'page' : 'pages'}` : null]
    .filter(Boolean).join(' · ');
}

function renderAnswer(container, data) {
  const text = element('div', 'answer-text');
  const refs = new Map(data.sources.map((source) => [source.id, source]));
  renderMarkdown(text, data.answer, refs);
  container.append(text);
  if (data.sources.length) {
    container.append(element('h3', 'source-heading', 'Sources'));
    const grid = element('div', 'source-grid');
    for (const source of data.sources) {
      const card = sourceLink(source, 'source-card');
      const title = element('span', 'source-title', source.title);
      title.append(element('small', '', [source.edition, source.page ? `Page ${source.page}` : ''].filter(Boolean).join(' · ') || 'Official GIKI source'));
      card.append(element('span', 'source-num', source.id), title);
      grid.append(card);
    }
    container.append(grid);
  }
  const actions = element('div', 'message-actions');
  actions.append(button('Copy answer', async () => {
    try {
      const citations = data.sources.map((source) => {
        const anchor = sourceLink(source);
        return anchor.href ? `[${source.id}] ${source.title}: ${anchor.href}` : '';
      }).filter(Boolean);
      const copy = citations.length ? `${data.answer}\n\nSources\n${citations.join('\n')}` : data.answer;
      await navigator.clipboard.writeText(copy);
      toast('Answer copied.');
    } catch {
      toast('Could not copy. You can select and copy the answer.');
    }
  }));
  container.append(actions);
}

function resizeInput() {
  input.style.height = '';
  if (input.value) input.style.height = `${Math.min(input.scrollHeight, 108)}px`;
}

function setBusy(busy) {
  $('sendButton').disabled = busy;
  $('sendLabel').textContent = busy ? 'Working…' : 'Send';
  $('cancelButton').classList.toggle('hidden', !busy);
}

function requestError(status) {
  if (status === 429) return 'The guide is busy. Try again in a moment.';
  if (status === 413 || status === 400) return 'Check the question and program level, then try again.';
  return 'The guide could not finish this answer. Try again.';
}

async function runAnswer(question, level, response) {
  if (active) return;
  const controller = new AbortController();
  active = controller;
  setBusy(true);
  const label = element('div', 'assistant-label');
  label.append(element('span', 'mini-logo', 'g·'), 'GIKI Guide');
  const loading = element('p', 'loading', 'Finding the relevant GIKI sources…');
  response.replaceChildren(label, loading);
  response.scrollIntoView({ block: 'start' });
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, scope: level }),
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(requestError(res.status));
    const data = await res.json();
    if (active !== controller || controller.signal.aborted) return;
    if (typeof data.answer !== 'string' || !Array.isArray(data.sources)) throw new Error(requestError());
    loading.remove();
    renderAnswer(response, data);
  } catch (error) {
    if (active !== controller) return;
    const stopped = controller.signal.aborted;
    loading.replaceWith(element('p', stopped ? 'model-note' : 'error-text',
      stopped ? 'Answer stopped.' : (error instanceof TypeError ? requestError() : error.message || requestError())));
    const actions = element('div', 'message-actions');
    actions.append(button('Retry', () => runAnswer(question, level, response)));
    response.append(actions);
  } finally {
    if (active === controller) {
      active = null;
      setBusy(false);
    }
  }
}

function send(question) {
  question = question.trim();
  if (!question || active) return;
  input.value = '';
  resizeInput();
  $('welcome').classList.add('hidden');
  messages.classList.remove('hidden');
  const response = element('article', 'message assistant');
  messages.append(element('div', 'message user', question), response);
  runAnswer(question, scope.value, response);
}

function newChat() {
  active?.abort();
  active = null;
  setBusy(false);
  messages.replaceChildren();
  messages.classList.add('hidden');
  $('welcome').classList.remove('hidden');
  input.value = '';
  resizeInput();
  $('main').scrollTop = 0;
  input.focus({ preventScroll: true });
}

function renderLibrary() {
  if (!sources) return;
  const terms = search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const matches = sources.filter((source) => {
    const value = `${source.title} ${sourceMetadata(source)}`.toLowerCase().replace(/[–—]/g, '-');
    return terms.every((word) => value.includes(word.replace(/[–—]/g, '-')));
  });
  $('libraryMeta').textContent = `${matches.length} of ${sources.length} sources`;
  const results = document.createDocumentFragment();
  for (const source of matches) {
    const item = sourceLink(source, 'library-item', source.title);
    item.append(element('small', '', sourceMetadata(source)));
    results.append(item);
  }
  if (!matches.length) results.append(element('p', 'library-empty', 'No matching sources. Try another search.'));
  $('libraryList').replaceChildren(results);
  $('libraryList').scrollTop = 0;
}

async function loadLibrary() {
  if (sources) return renderLibrary();
  if (libraryRequest) return;
  $('libraryMeta').textContent = 'Loading sources…';
  $('libraryList').replaceChildren();
  libraryRequest = fetch('/api/sources');
  try {
    const res = await libraryRequest;
    if (!res.ok) throw new Error();
    const rows = await res.json();
    if (!Array.isArray(rows)) throw new Error();
    sources = rows;
    renderLibrary();
  } catch {
    $('libraryMeta').textContent = 'Could not load sources.';
    $('libraryList').append(button('Retry', loadLibrary));
  } finally {
    libraryRequest = undefined;
  }
}

function openLibrary() {
  if (dialog.open) return;
  dialog.showModal();
  search.focus();
  loadLibrary();
}

$('chatForm').addEventListener('submit', (event) => {
  event.preventDefault();
  send(input.value);
});
input.addEventListener('keydown', (event) => {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  send(input.value);
});
input.addEventListener('input', resizeInput);
for (const prompt of document.querySelectorAll('[data-question]')) {
  prompt.addEventListener('click', () => send(prompt.dataset.question));
}
for (const id of ['newChat', 'mobileNewChat']) $(id).addEventListener('click', newChat);
for (const id of ['browseLibrary', 'mobileLibrary']) $(id).addEventListener('click', openLibrary);
$('cancelButton').addEventListener('click', () => active?.abort());
$('closeLibrary').addEventListener('click', () => dialog.close());
$('clearSourceSearch').addEventListener('click', () => {
  search.value = '';
  renderLibrary();
  search.focus();
});
search.addEventListener('input', renderLibrary);
document.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k' && !dialog.open) {
    event.preventDefault();
    newChat();
  }
});

fetch('/api/status').then(async (res) => {
  if (!res.ok) throw new Error();
  const status = await res.json();
  if (Number.isInteger(status.source_count)) $('sourceCount').textContent = status.source_count;
  if (Number.isInteger(status.pdf_count)) $('pdfCount').textContent = status.pdf_count;
}).catch(() => {});
