import {S,esc,field,errorBox,button,api,modal,close,toast} from './core.js';

export function forgot(){
 modal('Құпиясөзді ұмыттыңыз ба?',`<p class="muted auth-subtitle">Аккаунтыңыздың поштасын енгізіңіз. Жаңа құпиясөз қоюға арналған сілтеме жіберіледі.</p><form id="recovery-form" class="stack">${field('Электрондық пошта','email','','email','required maxlength="150" autocomplete="email"')}${errorBox}<button class="btn primary" type="submit">Сілтемені сұрату</button></form><div class="modal-switch">${button('Кіруге оралу','login')}</div>`);
}
export function recoveryPage(){
 const reset=S.route==='reset-password',params=new URLSearchParams(location.hash.split('?')[1]||'');
 const id=Number(params.get('user')),token=params.get('token')||'';
 if(!Number.isSafeInteger(id)||id<1||!/^[a-f0-9]{64}$/i.test(token))return `<section class="wrap section"><h2>Сілтеме жарамсыз.</h2><p class="muted">Поштаңыздағы сілтемені толық ашыңыз немесе жаңасын сұратыңыз.</p>${button('Кіру','login','','primary')}</section>`;
 return `<section class="wrap section"><div class="panel recovery-panel"><span class="eyebrow">SÄN / АККАУНТ</span><h2>${reset?'Жаңа құпиясөз.':'Поштаңызды растаңыз.'}</h2><p class="muted">${reset?'Қауіпсіз құпиясөз таңдаңыз. Кемінде 10 таңба қолданыңыз.':'Төмендегі батырма осы поштаға қолжетімділігіңіз бар екенін растайды.'}</p><form id="${reset?'reset-form':'verify-form'}" class="stack"><input type="hidden" name="userId" value="${id}"><input type="hidden" name="token" value="${esc(token)}">${reset?field('Жаңа құпиясөз','newPassword','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+field('Құпиясөзді қайталау','confirmPassword','','password','required minlength="10" maxlength="200" autocomplete="new-password"'):''}${errorBox}<button type="submit" class="btn primary">${reset?'Құпиясөзді сақтау':'Поштаны растау'}</button></form></div></section>`;
}
export async function recoverySubmit(form,v){
 if(form.id==='recovery-form'){
  const result=await api('/auth/recovery','POST',{email:v.email});
  modal('Поштаңызды тексеріңіз.',`<div class="stack"><p>${esc(result.message)}</p><p class="help">«Спам» бумасын да тексеріңіз. Қайта сұрату бір минуттан кейін қолжетімді.</p>${button('Түсінікті','close','','primary')}</div>`);return;
 }
 const reset=form.id==='reset-form';
 if(reset&&v.newPassword!==v.confirmPassword)throw new Error('Құпиясөздер сәйкес келмейді.');
 await api('/auth/'+(reset?'reset-password':'verify-email'),'POST',{userId:Number(v.userId),token:v.token,newPassword:v.newPassword});
 if(reset)S.data=null;else await S.reload();
 // Remove the one-time secret from the current browser history entry.
 history.replaceState(null,'',location.pathname+(S.data?'#profile':'#home'));S.render();
 toast(reset?'Құпиясөз өзгертілді. Жаңа құпиясөзбен кіріңіз.':'Электрондық пошта расталды.');
}
