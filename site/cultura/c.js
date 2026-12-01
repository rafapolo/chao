(()=>{const nf=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:1}),NS='http://www.w3.org/2000/svg';
const g=v=>v>=1e9?nf.format(v/1e9)+' bi':v>=1e6?nf.format(v/1e6)+' mi':v>=1e4?nf.format(Math.round(v/1e3))+' mil':nf.format(v);
document.querySelectorAll('svg.serie').forEach(s=>{const d=JSON.parse(s.dataset.s),[L,R,T,B,mx]=s.dataset.g.split(',').map(Number),W=640,H=250,a0=d[0][0],a1=d[d.length-1][0];
const c=document.createElementNS(NS,'g');c.setAttribute('class','cur');c.innerHTML='<line y1="'+T+'" y2="'+(H-B)+'"/><text y="20"/>';c.style.display='none';s.append(c);
const pico=s.querySelector('.pico');
const mostra=e=>{const r=s.getBoundingClientRect(),a=a0+((e.clientX-r.left)/r.width*W-L)/(W-L-R)*(a1-a0);
const p=d.reduce((m,q)=>Math.abs(q[0]-a)<Math.abs(m[0]-a)?q:m),x=L+(p[0]-a0)/(a1-a0)*(W-L-R),t=c.lastChild;
c.firstChild.setAttribute('x1',x);c.firstChild.setAttribute('x2',x);t.setAttribute('x',x);t.setAttribute('text-anchor',x<190?'start':x>W-190?'end':'middle');
const un=s.dataset.un;t.textContent=p[0]+': '+(un.startsWith('R$')?'R$ '+g(p[1])+un.slice(2):g(p[1])+' '+un);c.style.display='';pico.style.display='none'};
const some=()=>{c.style.display='none';pico.style.display=''};
s.addEventListener('pointermove',mostra);s.addEventListener('pointerdown',mostra);s.addEventListener('pointerleave',some)});
const b=document.getElementById('busca'),o=document.getElementById('achou');if(b){let linhas;const sa=s=>s.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const le=()=>linhas||(linhas=fetch(b.dataset.csv).then(r=>{if(!r.ok)throw 0;return r.text()}).then(t=>t.trim().split('\n').slice(1).map((l,i)=>[i+1,...l.split(';')])));
b.addEventListener('focus',()=>{le().catch(()=>{linhas=0})},{once:true});
b.addEventListener('input',async()=>{const q=sa(b.value.trim());if(q.length<2){o.textContent='';return}
let ls;try{ls=await le()}catch{linhas=0;o.textContent='Não deu para buscar a lista agora. Tente de novo.';return}
if(sa(b.value.trim())!==q)return;const r=ls.filter(l=>sa(l[2]).includes(q)).slice(0,8);o.textContent='';
if(!r.length){o.textContent='Nenhum município com esse nome colheu em '+b.dataset.ano+'.';return}
const u=document.createElement('ul');r.forEach(l=>{const li=document.createElement('li');li.textContent=l[2]+' ('+l[3]+'): '+nf.format(+l[4])+' ha'+(l[5]?', '+nf.format(+l[5])+' '+b.dataset.un:'')+'. '+l[0]+'º em área no Brasil.';u.append(li)});o.append(u)})}
const f=document.getElementById('filtro');if(f){const sa=s=>s.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();f.addEventListener('input',()=>{const q=sa(f.value.trim());document.querySelectorAll('[data-nome]').forEach(li=>{li.hidden=!sa(li.dataset.nome).includes(q)});document.querySelectorAll('section[data-fam]').forEach(s=>{s.hidden=!s.querySelector('[data-nome]:not([hidden])')})})}
})();
