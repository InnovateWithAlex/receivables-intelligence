"use strict";
const $ = (id) => document.getElementById(id);
const input = (id) => $(id);
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const euro = (v) => new Intl.NumberFormat('en-IE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 2, minimumFractionDigits: 0 }).format(Number(v));
const days = (v) => v === null ? 'N/A' : Number(v).toFixed(2) + ' days';
let state, result, selected = '', busy = false, source = 'SYNTHETIC DATA';
const setError = (message) => { $('error').textContent = message; $('error').hidden = !message; };
async function request(path, body, raw = false) { const r = await fetch(path, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': raw ? 'text/csv' : 'application/json' }, body: raw ? body : JSON.stringify(body) }); if (!r.ok) {
    let detail;
    try {
        detail = (await r.json()).detail;
    }
    catch {
        detail = r.statusText;
    }
    throw Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
} return r.json(); }
async function apply(next, nextSource = source) { if (busy)
    return; busy = true; setError(''); $('status').textContent = 'Calculating…'; try {
    const value = await request('/api/scenario', next);
    state = next;
    result = value;
    source = nextSource;
    if (!result.customers.some(c => c.customer === selected))
        selected = result.customers[0]?.customer ?? '';
    render();
    $('status').textContent = 'Scenario reconciled. Actions do not post actual cash.';
}
catch (e) {
    setError(String(e));
    $('status').textContent = 'Previous valid scenario retained.';
}
finally {
    busy = false;
} }
function render() {
    const r = result;
    $('source').textContent = source;
    const pct = Number(r.opening) ? (100 * Number(r.overdue) / Number(r.opening)).toFixed(1) + '% overdue' : 'N/A';
    $('kpis').innerHTML = [['OPENING RECEIVABLES', euro(r.opening), 'As at reporting date', ''], ['OVERDUE EXPOSURE', euro(r.overdue), pct + ' · ' + euro(r.disputed_overdue) + ' disputed', 'var(--amber)'], ['SCENARIO CASH RECOVERY', euro(r.recovery), euro(r.eligible) + ' eligible', 'var(--jade)'], ['REMAINING OPENING AR', euro(r.remaining), 'DSO equivalent: ' + days(r.dso_reduction), 'var(--jade)']].map(([a, b, c, col]) => `<div class="kpi"><span>${a}</span><strong style="color:${col || 'var(--text)'}">${b}</strong><small>${c}</small></div>`).join('');
    const max = Math.max(1, ...r.cohorts.map(c => Number(c.opening)));
    const colors = ['#7b9da8', '#73c4ac', '#d4ba69', '#e8a063', '#da7779'];
    $('chart').innerHTML = '<div class="legend"><span><b style="background:#82979e"></b>Opening</span><span><b style="background:var(--jade)"></b>Uncollected opening</span></div>' + r.cohorts.map((c, i) => `<div class="chartrow"><b>${esc(c.label)}</b><div class="barbox"><div class="bar"><svg width="100%" height="13" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect width="${Number(c.opening) / max * 100}" height="10" fill="#82979e"/></svg></div><div class="bar"><svg width="100%" height="13" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect width="${Number(c.remaining) / max * 100}" height="10" fill="${colors[i]}"/></svg></div></div><div class="barlabels">${euro(c.opening)}<br><span class="muted">${euro(c.remaining)}</span></div></div>`).join('');
    $('rates').innerHTML = state.rates.map((v, i) => `<label class="rate"><span>${esc(r.cohorts[i + 1].label)} days</span><input aria-label="Recovery rate ${i + 1}" type="range" min="0" max="100" step="1" value="${Number(v)}" id="rate${i}"><output id="out${i}">${Number(v)}%</output></label>`).join('');
    state.rates.forEach((_, i) => input('rate' + i).oninput = () => { $('out' + i).textContent = input('rate' + i).value + '%'; });
    input('sales').value = state.annual_sales;
    $('impact').innerHTML = `<div><span class="muted small">Snapshot DSO</span><br><b>${days(r.dso)} → ${days(r.dso_after)}</b></div><div><span class="muted small">Equivalent reduction</span><br><b>${days(r.dso_reduction)}</b></div>`;
    $('worklist').innerHTML = r.customers.map((c, i) => `<tr class="${c.customer === selected ? 'selected' : ''}"><td><button data-index="${i}">${i + 1} · ${esc(c.customer)}</button>${c.action.priority !== null ? ' <span class="pill">Manual</span>' : ''}</td><td>${euro(c.overdue)}</td><td>${euro(c.eligible)}</td><td class="bad">${euro(c.disputed)}</td><td><span class="score"><i><b style="width:${Number(c.score)}%"></b></i>${Number(c.score).toFixed(1)}</span></td><td class="jade">${euro(c.recovery)}</td><td>${esc(c.action.status)}</td></tr>`).join('') || '<tr><td colspan="7">No outstanding balances.</td></tr>';
    $('worklist').querySelectorAll('button').forEach(b => b.onclick = () => { selected = r.customers[Number(b.dataset.index)].customer; renderDetails(); $('worklist').querySelectorAll('tr').forEach(t => t.classList.toggle('selected', t.contains(b))); });
    renderDetails();
}
function renderDetails() {
    const c = result.customers.find(c => c.customer === selected);
    if (!c) {
        $('details').innerHTML = '';
        return;
    }
    const a = c.action;
    $('details').innerHTML = `<div class="details"><h2>${esc(c.customer)}</h2><div class="detailgrid"><div class="reason"><span class="eyebrow">WHY THIS PRIORITY?</span><p>Materiality ${Number(c.materiality).toFixed(1)} / 100 · Age urgency ${Number(c.urgency).toFixed(1)} / 100 · Behaviour ${Number(c.behaviour).toFixed(1)} / 100.</p><p>${c.median_late === null ? 'Insufficient history (' + c.history_count + ' observations); neutral factor.' : 'Median final settlement lateness: ' + esc(c.median_late) + ' days (' + c.history_count + ' observations).'} </p><p>Eligible ${euro(c.eligible)} · Disputed overdue ${euro(c.disputed)} · Assumed cash ${euro(c.recovery)}.</p><p class="small muted">Overrides affect the worklist and scenario only. Status is not a cash posting. Disputes remain excluded.</p></div><form id="actionform" class="detailform"><label>Suggested action<input id="act" maxlength="100" required value="${esc(a.action)}"></label><label>Responsible owner<input id="owner" maxlength="100" required value="${esc(a.owner)}"></label><label>Target date<input id="target" type="date" min="2026-11-30" max="2026-12-30" required value="${esc(a.target)}"></label><label>Status<select id="astatus">${['Planned', 'In progress', 'Committed', 'Blocked', 'Complete'].map(s => `<option ${s === a.status ? 'selected' : ''}>${s}</option>`).join('')}</select></label><label>Manual priority (optional)<input id="priority" type="number" min="1" max="500" step="1" value="${esc(a.priority)}" placeholder="Auto"></label><label>Recovery override (€)<input id="override" type="number" min="0" max="${Number(c.eligible)}" step="0.01" value="${esc(a.recovery)}" placeholder="Cohort assumption"></label><button class="primary" type="submit">Apply action</button><button id="clear" type="button">Restore suggested action</button></form></div><h3>Open invoice detail</h3><div class="scroll"><table><thead><tr>${['Invoice', 'Due date', 'Days overdue', 'Gross', 'Cash paid', 'Credit applied', 'Open', 'Disputed', 'Eligible', 'Recovery'].map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>${c.invoices.map(i => `<tr><td>${esc(i.invoice_id)}</td><td>${esc(i.due_date)}</td><td>${i.days}</td>${[i.gross, i.cash_paid, i.credit, i.opening, i.disputed, i.eligible, i.recovery].map(v => `<td>${euro(v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`;
    $('actionform').onsubmit = e => { e.preventDefault(); const next = structuredClone(state); const a = { owner: input('owner').value, action: input('act').value, target: input('target').value, status: input('astatus').value, priority: input('priority').value ? Number(input('priority').value) : null, recovery: input('override').value || null }; Object.defineProperty(next.actions, c.customer, { value: a, enumerable: true, writable: true, configurable: true }); void apply(next); };
    $('clear').onclick = () => { const n = structuredClone(state); delete n.actions[c.customer]; void apply(n); };
}
$('scenario').onsubmit = e => { e.preventDefault(); const n = structuredClone(state); n.rates = [0, 1, 2, 3].map(i => input('rate' + i).value); n.annual_sales = input('sales').value; void apply(n); };
$('theme').onclick = () => { document.body.classList.toggle('light'); $('theme').textContent = document.body.classList.contains('light') ? 'Dark mode' : 'Light mode'; };
$('studio').onclick = () => { document.body.classList.toggle('studio'); $('studio').textContent = document.body.classList.contains('studio') ? 'Exit Studio' : 'Studio'; };
$('full').onclick = async () => { try {
    if (document.fullscreenElement)
        await document.exitFullscreen();
    else
        await document.documentElement.requestFullscreen();
}
catch (e) {
    setError(String(e));
} };
$('reset').onclick = async () => { if (busy)
    return; try {
    await apply(await request('/api/baseline'), 'SYNTHETIC DATA');
}
catch (e) {
    setError(String(e));
} };
input('import').onchange = async () => { const f = input('import').files?.[0]; if (!f || busy)
    return; try {
    if (f.size > 2000000)
        throw Error('CSV exceeds 2 MB');
    const next = await request('/api/import', f, true);
    await apply(next, 'IMPORTED DATA · LOCAL ONLY');
}
catch (e) {
    setError(String(e));
}
finally {
    input('import').value = '';
} };
$('export').onclick = async () => { if (!state || busy)
    return; try {
    const r = await fetch('/api/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(state) });
    if (!r.ok)
        throw Error('Export failed');
    const u = URL.createObjectURL(await r.blob());
    const a = document.createElement('a');
    a.href = u;
    a.download = 'collection_worklist.csv';
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 1000);
}
catch (e) {
    setError(String(e));
} };
void (async () => { try {
    await apply(await request('/api/baseline'));
}
catch (e) {
    setError(String(e));
} })();
