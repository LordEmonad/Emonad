'use strict';
const one=q=>document.querySelector(q), all=q=>[...document.querySelectorAll(q)];
const menu=one('.hamb'),nav=one('#nav');
function toggleNav(open){menu.setAttribute('aria-expanded',String(open));nav.classList.toggle('open',open)}
menu.onclick=()=>toggleNav(menu.getAttribute('aria-expanded')!=='true');
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){toggleNav(false);menu.focus()}});
document.addEventListener('click',e=>{if(!e.target.closest('header'))toggleNav(false)});
let timer;
all('[data-copy]').forEach(btn=>btn.onclick=async()=>{
 const address=btn.dataset.copy;
 let ok=false;
 try{await navigator.clipboard.writeText(address);ok=true}catch{
  const tmp=document.createElement('textarea');tmp.value=address;tmp.style.position='fixed';tmp.style.opacity=0;document.body.appendChild(tmp);tmp.select();
  try{ok=document.execCommand('copy')}catch{}tmp.remove();btn.focus();
 }
 clearTimeout(timer);
 const toast=one('#toast');toast.textContent=ok?'$EMO contract copied':address;
 timer=setTimeout(()=>toast.textContent='',ok?2500:13000);
});
if(one('.controls')){
 const input=one('input[type=search]'),buttons=all('[data-filter]'),items=all('[data-kind]');
 one('.controls').hidden=false;
 function apply(){
  const kind=buttons.find(b=>b.getAttribute('aria-pressed')==='true').dataset.filter;
  const term=input.value.toLowerCase().trim();
  let count=0;
  for(const item of items){
   item.hidden=!(kind==='All'||item.dataset.kind===kind)||!item.textContent.toLowerCase().includes(term);
   if(!item.hidden)count++;
  }
  one('#count').textContent=count+(count===1?' entry':' entries');
  one('.empty').hidden=!!count;
 }
 input.oninput=apply;
 for(const btn of buttons)btn.onclick=()=>{buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));apply()};
 one('#clear').onclick=()=>{input.value='';buttons[0].click();input.focus()};
 apply()
}
if(one('.chart')){
 const modes=all('[data-mode]'),plots=all('[data-plot]');
 one('.series').hidden=false;
 modes.forEach((btn,i)=>btn.onclick=()=>{
  modes.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));plots.forEach((p,j)=>p.hidden=i!==j)
 });
 for(const plot of plots){
  const bars=[...plot.querySelectorAll('button')];
  bars.forEach((bar,i)=>{
   const point=()=>{bars.forEach(b=>b.classList.toggle('selected',b===bar));plot.querySelector('.chartread').textContent=bar.getAttribute('aria-label')};
   bar.onclick=bar.onfocus=bar.onmouseenter=point;
   bar.onkeydown=e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();bars[(i+(e.key==='ArrowLeft'?-1:1)+bars.length)%bars.length].focus()}}
  })
 }
 const refresh=one('#refresh'),msg=one('#latest');refresh.hidden=false;
 refresh.onclick=async()=>{
  refresh.disabled=true;msg.textContent='Reading the public pet index…';
  const ctl=new AbortController(),end=setTimeout(()=>ctl.abort(),11000);
  try{
   const response=await fetch('https://emogotchi.emonad.lol/api/stats',{credentials:'omit',signal:ctl.signal});
   if(!response.ok)throw Error();
   const a=await response.json(),counts=['cats','froks','sahurs','thiccums','r3tards','emonad'].map(k=>a[k]);
   const sum=k=>counts.reduce((t,c)=>t+c[k],0);
   const numbers=[sum('careTotal'),sum('mints'),a.all.active7d];
   if(!numbers.every(Number.isSafeInteger))throw Error();
   const [care,mints,active]=numbers.map(n=>n.toLocaleString('en-US'));
   msg.textContent='Index at '+new Date(a.generatedAt).toISOString().slice(0,16).replace('T',' ')+' UTC · '+care+' care actions · '+mints+' mints · '+active+' active wallets over 7 days.';
  }catch{msg.textContent='Latest totals are unavailable. The dated snapshot above is still available.'}
  finally{clearTimeout(end);refresh.disabled=false}
 }
 if(location.hostname==='emonad.lol'){
  refresh.click();
  setInterval(()=>{if(!document.hidden&&!refresh.disabled)refresh.click()},300000);
 }
}
