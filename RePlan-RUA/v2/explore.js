const el=id=>document.getElementById(id);
const groups={'0':'中层抽屉','3':'上层放碗',wide:'54° 诊断'};
const state=r=>r.delta==='1'?'救回':r.delta==='-1'?'误伤':r.A==='1'?'均成功':'均失败';
function show(r){
 for(const b of el('picks').children)b.setAttribute('aria-pressed',String(b.value===r.seed));
 el('caption').textContent=groups[r.group]+'　/　Seed '+r.seed+'　·　'+state(r)+'　·　控制步变化 '+(Number(r.delta_steps)>0?'+':'')+r.delta_steps;
 for(const a of 'AB'){
  const t=a==='B'?'B　学习排序':r.group==='wide'?'A　前三排序':'A　V1';
  el('title'+a).textContent=t+'　·　'+(r[a]==='1'?'成功':'失败');
  el('img'+a).src=r[a+'image'];
  el('img'+a).hidden=!r[a+'image'];
  el('info'+a).textContent='候选 '+r[a+'order']+'\n第一目标 z '+(r[a+'_first_z']||'—')+' mm　·　'+r[a+'_step']+' 步 / '+r[a+'_turns']+' 轮\n最大开度（上、中、下）'+['top','middle','bottom'].map(k=>r[a+'_'+k]).join(' / ')+' mm\n受阻 '+r[a+'_blocked']+' 次　·　'+(r[a+'_repair_step']?'第 '+r[a+'_repair_step']+' 步绕行':'未绕行');
 }
}
function group(g){
 for(const b of el('tabs').children)b.setAttribute('aria-pressed',String(b.value===g));
 const arr=rows.filter(r=>r.group===g);
 el('picks').replaceChildren();
 for(const r of arr){
  const b=document.createElement('button'); b.value=r.seed;b.textContent=r.seed;
  b.className=({'救回':'rescue','误伤':'harm','均失败':'fail'})[state(r)]||'';
  const t=document.createElement('small');t.textContent=state(r);b.append(t);
  b.onclick=()=>show(r);el('picks').append(b);
 }
 show(arr.find(r=>r.delta!=='0')||arr[0]);
}
for(const [k,name] of Object.entries(groups)){
 const t=document.createElement('button'); t.value=k; t.textContent=name;
 t.onclick=()=>group(k);el('tabs').append(t);
}
group('0');
