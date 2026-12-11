const $ = id => document.getElementById(id);
const form = $('chatForm'), input = $('question'), messages = $('messages');
let busy = false, generation = 0;
function toast(text) { $('toast').textContent = text; $('toast').classList.remove('hidden'); setTimeout(() => $('toast').classList.add('hidden'), 5000); }
function safeUrl(url) { try { const u = new URL(url); return u.protocol === 'https:' && (u.hostname === 'giki.edu.pk' || u.hostname === 'beta.giki.edu.pk') ? u.href : null; } catch { return null; } }
function element(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
function link(url, text, cls) { const a = element('a', cls, text); const safe = safeUrl(url); if (safe) a.href = safe; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; }
function renderAnswer(container, data) {
  const text = element('div', 'answer-text');
  const refs = new Map(data.sources.map(s => [s.id, s]));
  for (const part of data.answer.replace(/^#{1,4}\s*/gm, '').split(/(\[S\d+\]|\*\*[^*]+\*\*)/g)) {
    if (/^\[S\d+\]$/.test(part) && refs.has(part.slice(1,-1))) text.append(link(refs.get(part.slice(1,-1)).url, part.slice(1,-1), 'cite'));
    else if (part.startsWith('**') && part.endsWith('**')) text.append(element('strong', '', part.slice(2,-2)));
    else text.append(document.createTextNode(part));
  }
  container.append(text);
  if (data.sources.length) {
    container.append(element('div', 'source-heading', 'CHECK THE SOURCES'));
    const grid = element('div', 'source-grid');
    for (const source of data.sources) { const a = link(source.url, '', 'source-card'); a.append(element('span','source-num', source.id)); const desc = element('span','',source.title); desc.append(element('small','',source.edition || 'Official GIKI source')); a.append(desc); grid.append(a); }
    container.append(grid);
  }
  container.append(element('div', 'model-note', `${data.model || 'GIKI Guide'} · ${data.sources.length ? 'Based on collected official sources' : 'Ready to help'}`));
}
async function send(question) {
  question = question.trim(); if (!question || busy) return;
  busy = true; const run = generation; $('sendButton').disabled = true; input.value = ''; input.style.height = 'auto';
  $('welcome').classList.add('hidden'); messages.classList.remove('hidden');
  messages.append(element('div', 'message user', question));
  const response = element('article','message assistant');
  const label = element('div','assistant-label'); label.append(element('span','mini-logo','g·'), document.createTextNode('GIKI Guide')); response.append(label);
  const loading = element('div','loading','Finding the relevant policy and checking sources…'); response.append(loading); messages.append(response); response.scrollIntoView({block:'start',behavior:'smooth'});
  try {
    const res = await fetch('/api/chat', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question,scope:$('scope').value})});
    const data = await res.json(); if (run !== generation) return;
    loading.remove(); if (!res.ok) throw new Error(data.error || 'Your question could not be completed.');
    renderAnswer(response,data);
  } catch (error) { if (run === generation) { loading.remove(); response.append(element('div','error-text',error.message || 'Could not reach the local server. Please try again.')); } }
  finally { if (run === generation) { busy=false; $('sendButton').disabled=false; input.focus(); } }
}
form.addEventListener('submit', e => {e.preventDefault(); send(input.value);});
input.addEventListener('keydown', e => {if(e.key === 'Enter' && !e.shiftKey && !e.isComposing) {e.preventDefault(); send(input.value);}});
input.addEventListener('input', () => {input.style.height='auto'; input.style.height=Math.min(input.scrollHeight,140)+'px';});
document.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click',() => send(button.dataset.question)));
$('newChat').addEventListener('click', () => {if(busy) return toast('Let this answer finish, then start a new conversation.'); generation++; messages.replaceChildren(); messages.classList.add('hidden'); $('welcome').classList.remove('hidden'); input.value=''; input.focus();});
$('browseLibrary').addEventListener('click', async () => {const dialog=$('libraryDialog'); dialog.showModal(); if($('libraryList').children.length) return; $('libraryList').textContent='Loading source library…'; try {const res=await fetch('/api/sources'); if(!res.ok) throw new Error(); const rows=await res.json(); $('libraryList').replaceChildren(); for(const row of rows) {const a=link(row.url,row.title,''); a.append(element('small','',`${row.edition || 'Edition not verified'} · ${row.scope || 'General'}`)); $('libraryList').append(a);}} catch {$('libraryList').textContent='Could not load the source library. Please try again.';}});
$('closeLibrary').addEventListener('click',() => $('libraryDialog').close());
$('mobileNewChat').addEventListener('click', () => $('newChat').click());
$('mobileLibrary').addEventListener('click', () => $('browseLibrary').click());
fetch('/api/status').then(r=>r.json()).then(data=>{$('sourceCount').textContent=data.source_count; $('pdfCount').textContent=data.pdf_count; if(!data.ready) toast('Set GEMINI_API_KEY on the local server to enable answers.');}).catch(()=>toast('The local server is unavailable.'));
