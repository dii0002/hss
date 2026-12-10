export const S = { catalog: null, data: null, route: 'home', category: 0, search: '', booking: { ids: [], master: 0, date: '', slot: null, slots: [], loading: false }, workspaceDate: '', workspaceStatus: '', reload: null, render: null };
export const $ = (q, root = document) => root.querySelector(q);
export const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const money = n => { const [whole,decimal] = Number(n || 0).toFixed(2).split('.'); return whole.replace(/\B(?=(\d{3})+(?!\d))/g,'\u00a0')+(decimal==='00'?'':','+decimal)+' ₸'; };
export const time = d => String(d).slice(11, 16);
export const monthNames = ['қаңтар','ақпан','наурыз','сәуір','мамыр','маусым','шілде','тамыз','қыркүйек','қазан','қараша','желтоқсан'];
export const dateLabel = d => `${Number(String(d).slice(8,10))} ${monthNames[Number(String(d).slice(5,7))-1]} ${String(d).slice(0,4)}`;
export const today = () => (S.catalog?.serverTime || new Date().toISOString()).slice(0, 10);
export const user = id => S.data?.users.find(x => x.id === id);
export const service = id => (S.data?.services || S.catalog?.services || []).find(x => x.id === id);
export const manager = () => [1,2].includes(S.data?.me.roleId);
export const initials = name => String(name).split(' ').slice(0,2).map(n => n[0]).join('');
export const statuses = { Booked:'Жоспарланған',Waiting:'Кезекте',InProgress:'Қызмет көрсетілуде',Completed:'Төлем күтілуде',Paid:'Төленген',Closed:'Аяқталған',Cancelled:'Бас тартылған',NoShow:'Келмеді' };
export const badge = status => `<span class="badge ${esc(status)}">${esc(statuses[status] || status)}</span>`;
export const button = (label, action, id = '', cls = '') => `<button class="btn ${cls}" type="button" data-action="${action}" data-id="${esc(id)}">${label}</button>`;
export const field = (label, name, value = '', type = 'text', extra = '') => `<label class="field"><span>${label}</span><input type="${type}" name="${name}" value="${esc(value)}" ${extra}></label>`;
export const select = (label, name, rows, value = '') => `<label class="field"><span>${label}</span><select name="${name}" aria-label="${esc(label)}">${rows.map(([id,text])=>`<option value="${esc(id)}" ${String(value)===String(id)?'selected':''}>${esc(text)}</option>`).join('')}</select></label>`;
export const empty = (title, body, action = '') => `<div class="empty"><span class="empty-mark">✳</span><h3>${title}</h3><p>${body}</p>${action}</div>`;
export const icon = name => `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">${({user:'<circle cx="12" cy="8" r="4"/><path d="M4 22v-3a8 8 0 0 1 16 0v3"/>',calendar:'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 2v6m10-6v6M3 11h18"/>',close:'<path d="m6 6 12 12M6 18 18 6"/>',menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',check:'<path d="m5 12 4 4L19 6"/>',search:'<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',sun:'<circle cx="12" cy="12" r="4"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/>'})[name] || '<circle cx="12" cy="12" r="7"/>'}</svg>`;

export async function api(path, method = 'GET', body) {
  const controller = new AbortController(); const timer = setTimeout(()=>controller.abort(), 20000);
  try {
    const r = await fetch('/api'+path, { method, credentials: 'same-origin', signal: controller.signal, headers: {'Content-Type':'application/json','X-Salon-Request':'1'}, ...(body === undefined ? {} : {body:JSON.stringify(body)}) });
    const data = await r.json().catch(()=>({}));
    if (!r.ok) { const e = new Error(data.error || (r.status===401?'Аккаунтыңызға қайта кіріңіз.':'Әрекет орындалмады. Қайта көріңіз.')); e.status = r.status; throw e; }
    return data;
  } catch(e) { if(e.name==='AbortError') throw new Error('Сервер жауабын күту уақыты аяқталды. Қайта көріңіз.'); throw e; } finally { clearTimeout(timer); }
}
export function toast(message) { const el = document.createElement('div'); el.className='toast'; el.textContent=message; $('#toasts').append(el); setTimeout(()=>el.remove(),5000); }
export function modal(title, content, cls='') {
  const dialog=$('#modal'); dialog.innerHTML=`<div class="modal-top"><span class="eyebrow">SÄN / ATELIER</span><button class="icon-btn" aria-label="Жабу" data-action="close">${icon('close')}</button></div><h2 id="modal-title">${title}</h2>${content}`; dialog.className=cls;
  if(!dialog.open) dialog.showModal();
}
export function close() { $('#modal').close(); }
export function formError(form, message) { const target=$('.form-error',form); if(target) {target.textContent=message; target.hidden=false;target.scrollIntoView({block:'nearest'});} else toast(message); }
export const errorBox = '<p class="form-error" role="alert" hidden></p>';
export function navigate(route) { if(location.hash==='#'+route) S.render(); else location.hash=route; }
