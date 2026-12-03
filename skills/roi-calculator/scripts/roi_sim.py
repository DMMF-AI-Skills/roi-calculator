#!/usr/bin/env python3
"""Interactive simulator page / Page de simulation interactive.

    python roi.py project.json --html-interactive simulateur.html --lang fr

Writes one self-contained HTML page (no external asset) where the visitor
fills a catalog of products or services with fields and sliders; results
are recomputed in the browser. Add --html-fragment for an embeddable block.

The page carries its own small JavaScript calculation (ENGINE_JS), limited to
the core indicators and checked against roi.py by the test suite. It does not
replace the official engine: its "Export" button produces the JSON input to
run through roi.py for the full, reproducible report.
"""
import json

from roi_html import CSS as BASE_CSS, BLUE, ORANGE, ICONS, signature_html

# Pure function, no DOM access: also executed by the tests under Node.
ENGINE_JS = r"""
function roiCompute(p){
  var i,t,inv=0,rev=0,vc=0;
  for(i=0;i<p.investment.length;i++)inv+=p.investment[i].unit_price*p.investment[i].quantity;
  for(i=0;i<p.sales.length;i++){rev+=p.sales[i].unit_price*p.sales[i].quantity;
    vc+=p.sales[i].unit_cost*p.sales[i].quantity;}
  var cost=p.annual_costs+vc,n=p.horizon_years,r=p.discount_rate;
  var out={initial_investment:inv,annual_revenue:rev,annual_costs:cost,variable_costs:vc,valid:inv>0};
  if(!out.valid)return out;
  var flows=[-inv+p.subsidy];
  for(t=1;t<=n;t++)flows.push(rev*Math.pow(1+p.revenue_growth,t-1)-cost*Math.pow(1+p.cost_growth,t-1));
  flows[n]+=p.residual_value;
  function npv(rate){var s=0;for(var k=0;k<flows.length;k++)s+=flows[k]/Math.pow(1+rate,k);return s;}
  var cums=[],c=0,low=0;
  for(t=0;t<flows.length;t++){c+=flows[t];cums.push(c);if(c<cums[low])low=t;}
  var outlay=-flows[0],total=c,value=npv(r);
  // IRR: only for conventional flows (one sign change), same bisection as roi.py
  var signs=[],changes=0;
  for(t=0;t<flows.length;t++)if(flows[t]!==0)signs.push(flows[t]>0?1:-1);
  for(t=1;t<signs.length;t++)if(signs[t]!==signs[t-1])changes++;
  var irr=null,status='ok',LO=-0.99,HI=10;
  if(signs.length===0)status='indeterminate';
  else if(changes===0)status='none';
  else if(changes>1)status='irregular';
  else if(npv(LO)*npv(HI)>0)status='outside_range';
  else{var lo=LO,hi=HI,flo=npv(lo),mid,fm;
    for(i=0;i<200;i++){mid=(lo+hi)/2;fm=npv(mid);if(fm===0||hi-lo<1e-13)break;
      if(flo*fm<0)hi=mid;else{lo=mid;flo=fm;}}
    irr=(i<200)?mid:(lo+hi)/2;}
  // payback: first crossing, and the one that lasts until the end
  var first=null;
  if(cums[0]>=0)first=0;else for(t=1;t<cums.length;t++)if(cums[t]>=0){first=(t-1)+(-cums[t-1]/flows[t]);break;}
  var kept=null;
  if(cums[cums.length-1]>=0){var ln=-1;for(t=0;t<cums.length;t++)if(cums[t]<0)ln=t;
    kept=ln<0?0:ln+(-cums[ln]/flows[ln+1]);}
  var kfac=0;for(t=1;t<=n;t++)kfac+=Math.pow(1+p.revenue_growth,t-1)/Math.pow(1+r,t);
  var minRev=rev-value/kfac,peak=Math.max(0,-cums[low]);
  out.flows=flows;out.cums=cums;out.npv=value;out.total=total;
  out.roi_pct=outlay>0?100*total/outlay:null;
  out.irr_pct=irr===null?null:100*irr;out.irr_status=status;
  out.payback=first;out.sustained=kept;
  out.reversed=first!==null&&(kept===null||kept>first+1e-9);
  out.peak=peak;out.low_year=low;
  out.max_investment=inv+value>0?inv+value:null;
  out.min_revenue=minRev;out.margin_pct=rev>0?100*(rev-minRev)/rev:null;
  return out;
}
"""

T = {
    "fr": {
        "lang": "fr", "intro": "Renseignez vos produits et services : les résultats se recalculent à chaque modification.",
        "params": "Paramètres", "horizon": "Durée étudiée", "years": "ans", "rate": "Rendement exigé (taux d'actualisation)",
        "subsidy": "Subvention reçue au départ", "fixed": "Charges fixes par an",
        "rev_g": "Évolution annuelle des recettes", "cost_g": "Évolution annuelle des charges",
        "residual": "Valeur de revente à la fin",
        "inv": "Investissement de départ", "inv_h": "ce que vous achetez pour démarrer",
        "sales": "Ventes annuelles", "sales_h": "ce que vous vendez chaque année",
        "name": "Produit ou service", "price": "Prix unitaire", "cost": "Coût unitaire", "qty": "Quantité",
        "qty_y": "Quantité par an", "total": "Total", "revenue": "Chiffre d'affaires", "margin": "Marge",
        "add": "Ajouter une ligne", "remove": "Supprimer la ligne", "new": "Nouvelle ligne",
        "results": "Résultats", "npv": "VAN", "npv_h": "gain en valeur d'aujourd'hui", "irr": "TRI",
        "irr_h": "rendement annuel équivalent", "pb": "Délai de retour", "pb_h": "mise de départ récupérée",
        "spb_h": "récupération définitive", "roi": "ROI", "roi_h": "gain net / mise de départ",
        "peak": "Besoin maximal de trésorerie", "peak_h": "point bas en année ",
        "yes": "Rentable", "no": "Non rentable", "na": "non atteint",
        "irr_txt": {"none": "inexistant", "indeterminate": "indéterminé", "outside_range": "hors plage",
                    "irregular": "voir rapport complet"},
        "sum_inv": "Investissement", "sum_rev": "Recettes par an", "sum_cost": "Charges par an",
        "chart": "Trésorerie cumulée", "chart_sub": "fin de chaque année", "pos": "Cumul positif",
        "neg": "Cumul négatif", "year": "Année", "cum": "Cumul", "flow": "Flux de l'année",
        "thresholds": "Seuils", "maxinv": "Investissement maximal (VAN nulle)",
        "minrev": "Recette annuelle minimale (VAN nulle)", "safety": "Marge de sécurité sur les recettes",
        "invalid": "Ajoutez au moins une ligne d'investissement avec un prix et une quantité.",
        "export": "Exporter les données (JSON)", "export_h": "Fichier d'entrée du moteur roi.py, pour le rapport complet et reproductible.",
        "copy": "Copier", "copied": "Copié", "download": "Télécharger",
        "ignored": "Non repris dans ce simulateur : ",
        "ign": {"financing": "emprunt", "one_off": "éléments exceptionnels", "scenarios": "scénarios",
                "sensitivity": "sensibilité"},
        "note": "Simulation indicative calculée dans votre navigateur, avant impôt sauf mention contraire. "
                "Ne constitue pas un conseil financier, fiscal ou juridique. Pour un résultat reproductible, "
                "exportez les données et utilisez le moteur roi.py.",
    },
    "en": {
        "lang": "en", "intro": "Enter your products and services: results are recalculated on every change.",
        "params": "Settings", "horizon": "Period studied", "years": "years", "rate": "Required return (discount rate)",
        "subsidy": "Subsidy received at the start", "fixed": "Fixed costs per year",
        "rev_g": "Yearly revenue change", "cost_g": "Yearly cost change",
        "residual": "Resale value at the end",
        "inv": "Initial investment", "inv_h": "what you buy to get started",
        "sales": "Yearly sales", "sales_h": "what you sell each year",
        "name": "Product or service", "price": "Unit price", "cost": "Unit cost", "qty": "Quantity",
        "qty_y": "Quantity per year", "total": "Total", "revenue": "Revenue", "margin": "Margin",
        "add": "Add a line", "remove": "Remove line", "new": "New line",
        "results": "Results", "npv": "NPV", "npv_h": "gain in today's money", "irr": "IRR",
        "irr_h": "equivalent yearly return", "pb": "Payback", "pb_h": "initial outlay recovered",
        "spb_h": "lasting recovery", "roi": "ROI", "roi_h": "net gain / initial outlay",
        "peak": "Peak funding need", "peak_h": "low point in year ",
        "yes": "Profitable", "no": "Not profitable", "na": "not reached",
        "irr_txt": {"none": "does not exist", "indeterminate": "indeterminate", "outside_range": "out of range",
                    "irregular": "see full report"},
        "sum_inv": "Investment", "sum_rev": "Revenue per year", "sum_cost": "Costs per year",
        "chart": "Cumulative cash flow", "chart_sub": "end of each year", "pos": "Positive cumulative",
        "neg": "Negative cumulative", "year": "Year", "cum": "Cumulative", "flow": "Flow of the year",
        "thresholds": "Thresholds", "maxinv": "Maximum investment (zero NPV)",
        "minrev": "Minimum annual revenue (zero NPV)", "safety": "Revenue safety margin",
        "invalid": "Add at least one investment line with a price and a quantity.",
        "export": "Export the data (JSON)", "export_h": "Input file for the roi.py engine, for the full reproducible report.",
        "copy": "Copy", "copied": "Copied", "download": "Download",
        "ignored": "Not carried into this simulator: ",
        "ign": {"financing": "loan", "one_off": "one-off items", "scenarios": "scenarios",
                "sensitivity": "sensitivity"},
        "note": "Indicative simulation computed in your browser, pre-tax unless stated otherwise. Not financial, "
                "tax or legal advice. For a reproducible result, export the data and use the roi.py engine.",
    },
}

CSS = BASE_CSS + """
.roi-report .grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px 22px}
.roi-report label.f{display:block;font-size:12px;font-weight:600;color:var(--muted)}
.roi-report .row{display:flex;align-items:center;gap:10px;margin-top:4px}
.roi-report input[type=number],.roi-report input[type=text]{font:inherit;color:var(--ink);background:#fff;
border:1px solid #cbd5e1;border-radius:8px;padding:7px 9px;width:100%;min-width:0;font-variant-numeric:tabular-nums}
.roi-report input[type=number]{text-align:right}
.roi-report input:focus-visible,.roi-report button:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
.roi-report input[type=range]{width:100%;accent-color:var(--blue);margin:6px 0 0;height:18px}
.roi-report .alt input[type=range]{accent-color:var(--orange)}
.roi-report .row input[type=number]{width:104px;flex:none}
.roi-report .row input[type=range]{margin:0}
.roi-report .unit{font-size:12px;color:var(--muted);flex:none;min-width:22px}
.roi-report .cat td{vertical-align:top;border-bottom:1px solid var(--line);padding:10px 6px}
.roi-report .cat th{padding:6px}
.roi-report .cat td.num{min-width:118px}
.roi-report .cat td.name{min-width:170px}
.roi-report .cat td.out{font-weight:600;white-space:nowrap;padding-top:17px}
.roi-report .cat tfoot td{font-weight:700;border-bottom:0;white-space:nowrap}
.roi-report button{font:inherit;font-weight:600;font-size:13px;border-radius:8px;border:1px solid #cbd5e1;
background:#fff;color:var(--ink);padding:7px 12px;cursor:pointer}
.roi-report button:hover{background:var(--bg)}
.roi-report button.primary{background:var(--blue);border-color:var(--blue);color:#fff}
.roi-report button.primary:hover{background:#1d4ed8}
.roi-report button.x{padding:4px 9px;color:var(--muted);margin-top:4px}
.roi-report .bar-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.roi-report .sums{display:flex;flex-wrap:wrap;gap:8px 26px;font-size:13px;color:var(--muted);margin:12px 0 0}
.roi-report .sums b{color:var(--ink);font-variant-numeric:tabular-nums}
.roi-report textarea{width:100%;height:170px;font:12px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
border:1px solid #cbd5e1;border-radius:8px;padding:10px;margin-top:10px;color:var(--ink);background:var(--bg)}
.roi-report .sticky{position:sticky;top:0;z-index:3;background:var(--bg);padding:10px 0 2px}
.roi-report .card{animation:none}
.roi-report.sim .cards{grid-template-columns:repeat(auto-fit,minmax(140px,1fr))}
.roi-report .chart .bar{animation:none;transition:none}
.roi-report .hidden{display:none}
@media (max-width:640px){.roi-report .sticky{position:static}}
@media print{.roi-report input[type=range],.roi-report button{display:none}}
"""

UI_JS = r"""
(function(){
var root=document.currentScript&&document.currentScript.closest?document.currentScript.closest('.roi-report'):null;
root=root||document.querySelector('.roi-report.sim');
var S=JSON.parse(root.querySelector('script[type="application/json"]').textContent),L=S.labels,P=S.project;
var nf0=new Intl.NumberFormat(L.lang,{maximumFractionDigits:0}),nf1=new Intl.NumberFormat(L.lang,{minimumFractionDigits:1,maximumFractionDigits:1}),
    nf2=new Intl.NumberFormat(L.lang,{maximumFractionDigits:2});
function money(v){return nf0.format(Math.round(v))+' '+P.currency}
function $(s){return root.querySelector(s)}
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
function num(v){v=parseFloat(v);return isFinite(v)?v:0}
function niceMax(v,floor){v=Math.max(v*2,floor);var m=Math.pow(10,Math.floor(Math.log(v)/Math.LN10));
  var s=[1,2,5,10];for(var i=0;i<s.length;i++)if(s[i]*m>=v)return s[i]*m;return 10*m}

// one numeric field = a number box and a slider kept in sync
function field(value,opts,onChange){
  var wrap=el('div'),n=el('input'),r=el('input');
  n.type='number';n.min=opts.min;n.step=opts.step;n.value=value;n.setAttribute('aria-label',opts.label);
  r.type='range';r.min=opts.min;r.max=opts.max;r.step=opts.step;r.value=value;r.setAttribute('aria-label',opts.label);
  n.addEventListener('input',function(){var v=num(n.value);if(v<opts.min)v=opts.min;
    if(v>+r.max)r.max=niceMax(v,1);r.value=v;onChange(v)});
  r.addEventListener('input',function(){n.value=r.value;onChange(num(r.value))});
  wrap.appendChild(n);wrap.appendChild(r);return wrap}

function param(key,label,opts){
  var box=el('div'),lab=el('label','f',label),row=el('div','row');
  var scale=opts.pct?100:1,v=Math.round(P[key]*scale*1000)/1000;
  var n=el('input'),r=el('input'),u=el('span','unit',opts.unit||'');
  n.type='number';r.type='range';
  [n,r].forEach(function(i){i.min=opts.min;i.step=opts.step;i.value=v;i.setAttribute('aria-label',label)});
  r.max=opts.max!=null?opts.max:niceMax(v,opts.floor||10);if(opts.maxHard!=null)n.max=opts.maxHard;
  function set(x){if(opts.int)x=Math.round(x);if(x<opts.min)x=opts.min;if(opts.maxHard!=null&&x>opts.maxHard)x=opts.maxHard;
    P[key]=x/scale;update()}
  n.addEventListener('input',function(){var x=num(n.value);if(x>+r.max&&opts.maxHard==null)r.max=niceMax(x,1);r.value=x;set(x)});
  r.addEventListener('input',function(){n.value=r.value;set(num(r.value))});
  row.appendChild(r);row.appendChild(n);row.appendChild(u);box.appendChild(lab);box.appendChild(row);return box}

function buildParams(){
  var g=$('.params');
  g.appendChild(param('horizon_years',L.horizon,{min:1,max:40,maxHard:100,step:1,int:true,unit:L.years}));
  g.appendChild(param('discount_rate',L.rate,{min:0,max:20,step:0.1,pct:true,unit:'%'}));
  g.appendChild(param('annual_costs',L.fixed,{min:0,step:100,floor:10000,unit:P.currency}));
  g.appendChild(param('subsidy',L.subsidy,{min:0,step:100,floor:10000,unit:P.currency}));
  g.appendChild(param('revenue_growth',L.rev_g,{min:-10,max:10,step:0.1,pct:true,unit:'%'}));
  g.appendChild(param('cost_growth',L.cost_g,{min:-10,max:10,step:0.1,pct:true,unit:'%'}));
  g.appendChild(param('residual_value',L.residual,{min:0,step:100,floor:10000,unit:P.currency}));
}

function buildRow(kind,line){
  var tr=el('tr'),td,name=el('input');
  name.type='text';name.value=line.name;name.setAttribute('aria-label',L.name);
  name.addEventListener('input',function(){line.name=name.value;exportJson()});
  td=el('td','name');td.appendChild(name);
  var rm=el('button','x','×');rm.type='button';rm.title=L.remove;rm.setAttribute('aria-label',L.remove);
  rm.addEventListener('click',function(){var a=P[kind];a.splice(a.indexOf(line),1);tr.parentNode.removeChild(tr);update()});
  td.appendChild(rm);tr.appendChild(td);
  var cols=kind==='sales'?['unit_price','unit_cost','quantity']:['unit_price','quantity'];
  var labs={unit_price:L.price,unit_cost:L.cost,quantity:kind==='sales'?L.qty_y:L.qty};
  cols.forEach(function(k){td=el('td','num');
    td.appendChild(field(line[k],{min:0,step:k==='quantity'?1:0.01,max:niceMax(line[k],k==='quantity'?10:100),label:labs[k]},
      function(v){line[k]=v;update()}));tr.appendChild(td)});
  line._out=[];var n=kind==='sales'?2:1;
  for(var i=0;i<n;i++){td=el('td','out');line._out.push(td);tr.appendChild(td)}
  return tr}

function buildTable(kind){
  var body=$('.cat.'+kind+' tbody');P[kind].forEach(function(l){body.appendChild(buildRow(kind,l))});
  $('.add-'+kind).addEventListener('click',function(){
    var l={name:L['new'],unit_price:0,quantity:1};if(kind==='sales')l.unit_cost=0;
    P[kind].push(l);var tr=buildRow(kind,l);body.appendChild(tr);tr.querySelector('input').select();update()})}

function clean(){
  function lines(a,sales){return a.map(function(l){var o={name:(l.name||'').trim()||L['new'],unit_price:l.unit_price,quantity:l.quantity};
    if(sales)o.unit_cost=l.unit_cost;return o})}
  var o={name:P.name,currency:P.currency,horizon_years:P.horizon_years,discount_rate:P.discount_rate,subsidy:P.subsidy,
    annual_costs:P.annual_costs,revenue_growth:P.revenue_growth,cost_growth:P.cost_growth,residual_value:P.residual_value,catalog:{}};
  if(P.investment.length)o.catalog.investment=lines(P.investment,false);
  if(P.sales.length)o.catalog.sales=lines(P.sales,true);
  return o}
function exportJson(){$('.json').value=JSON.stringify(clean(),null,2)}

var SVG='http://www.w3.org/2000/svg';
function sv(tag,attrs,text){var e=document.createElementNS(SVG,tag);for(var k in attrs)e.setAttribute(k,attrs[k]);
  if(text!=null)e.textContent=text;return e}
function short(v){var a=Math.abs(v),d=[[1e9,L.lang==='fr'?'Md':'B'],[1e6,'M'],[1e3,'k']];
  for(var i=0;i<d.length;i++)if(a>=d[i][0])return nf1.format(v/d[i][0]).replace(/[,.]0$/,'')+' '+d[i][1];return nf0.format(v)}
function ticks(lo,hi){var raw=(hi-lo||1)/4,m=Math.pow(10,Math.floor(Math.log(raw)/Math.LN10)),st=[1,2,2.5,5,10],step=10*m;
  for(var i=0;i<st.length;i++)if(st[i]*m>=raw){step=st[i]*m;break}
  var out=[],v=Math.floor(lo/step)*step;for(;v<=hi+step*0.5;v+=step)if(v>=lo-step*0.001)out.push(v);return out}
function chart(R){
  var svg=$('.chart svg');while(svg.firstChild)svg.removeChild(svg.firstChild);
  var c=R.cums,n=c.length,W=760,H=310,ml=58,mr=14,mt=40,mb=42,lo=Math.min(0,Math.min.apply(null,c)),hi=Math.max(0,Math.max.apply(null,c));
  if(lo===hi)hi=1;var tk=ticks(lo,hi);lo=Math.min(lo,tk[0]);hi=Math.max(hi,tk[tk.length-1]);
  var pw=W-ml-mr,ph=H-mt-mb,slot=pw/n,bw=Math.max(2,Math.min(24,slot-2));
  function y(v){return mt+ph*(hi-v)/(hi-lo)}var y0=y(0),i;
  tk.forEach(function(t){if(t!==0)svg.appendChild(sv('line',{'class':'grid',x1:ml,x2:W-mr,y1:y(t),y2:y(t)}));
    svg.appendChild(sv('text',{x:ml-8,y:y(t)+4,'text-anchor':'end'},short(t)))});
  var ev=[1,2,5,10,20,25,50],every=50;for(i=0;i<ev.length;i++)if(n/ev[i]<=16){every=ev[i];break}
  for(i=0;i<n;i++){var cx=ml+slot*i+slot/2,x=cx-bw/2,top=y(c[i]),h=Math.abs(top-y0),r=Math.min(4,h,bw/2),s=c[i]>=0?1:-1;
    if(h>=0.5)svg.appendChild(sv('path',{'class':'bar '+(s>0?'p':'n'),d:'M'+x+' '+y0+'V'+(top+s*r)+'Q'+x+' '+top+' '+(x+r)+' '+top+
      'H'+(x+bw-r)+'Q'+(x+bw)+' '+top+' '+(x+bw)+' '+(top+s*r)+'V'+y0+'Z'}));
    if(i%every===0||i===n-1)svg.appendChild(sv('text',{x:cx,y:H-8,'text-anchor':'middle'},String(i)));
    if(i===R.low_year||i===n-1){var an=cx>W-70?'end':(cx<ml+40?'start':'middle');
      svg.appendChild(sv('text',{'class':'lab',x:an==='end'?cx+bw/2:(an==='start'?cx-bw/2:cx),y:s>0?top-6:top+14,'text-anchor':an},short(c[i])))}}
  svg.appendChild(sv('line',{'class':'zero',x1:ml,x2:W-mr,y1:y0,y2:y0}));
  for(i=0;i<n;i++){var hit=sv('rect',{'class':'hit',tabindex:0,x:ml+slot*i,y:mt,width:slot,height:ph,'data-i':i});
    hit.appendChild(sv('title',{},L.year+' '+i+' — '+L.cum+' '+money(c[i])));svg.appendChild(hit)}
  svg._R=R}
function tipOn(e){var t=e.target,i=t.getAttribute&&t.getAttribute('data-i');if(i==null)return;
  var R=$('.chart svg')._R,tip=$('.tip');tip.textContent='';
  tip.appendChild(el('b',null,L.year+' '+i));tip.appendChild(el('br'));
  tip.appendChild(document.createTextNode(L.flow+' : '+money(R.flows[i])));tip.appendChild(el('br'));
  tip.appendChild(document.createTextNode(L.cum+' : '+money(R.cums[i])));
  var b=$('.chart').getBoundingClientRect(),g=t.getBoundingClientRect(),x=g.left-b.left+g.width/2-tip.offsetWidth/2;
  tip.style.left=Math.max(0,Math.min(x,b.width-tip.offsetWidth))+'px';tip.style.top='4px';tip.style.opacity=1}
function tipOff(){$('.tip').style.opacity=0}

function set(sel,text){$(sel).textContent=text}
function yrs(v){return v===null?L.na:nf1.format(v)+' '+L.years}
function update(){
  var R=roiCompute(P),t=0;
  P.investment.forEach(function(l){l._out[0].textContent=money(l.unit_price*l.quantity)});
  P.sales.forEach(function(l){l._out[0].textContent=money(l.unit_price*l.quantity);
    l._out[1].textContent=money((l.unit_price-l.unit_cost)*l.quantity)});
  set('.t-inv',money(R.initial_investment));set('.t-rev',money(R.annual_revenue));
  set('.t-mar',money(R.annual_revenue-R.variable_costs));
  set('.s-inv',money(R.initial_investment));set('.s-rev',money(R.annual_revenue));set('.s-cost',money(R.annual_costs));
  $('.invalid').classList.toggle('hidden',R.valid);$('.res').classList.toggle('hidden',!R.valid);
  exportJson();if(!R.valid)return;
  var ok=R.npv>0,b=$('.badge');b.classList.toggle('no',!ok);set('.badge span',ok?L.yes:L.no);
  set('.v-npv',money(R.npv));
  set('.v-irr',R.irr_pct===null?L.irr_txt[R.irr_status]:nf2.format(R.irr_pct)+' %');
  set('.v-pb',yrs(R.reversed?R.sustained:R.payback));set('.h-pb',R.reversed?L.spb_h:L.pb_h);
  set('.v-roi',R.roi_pct===null?L.na:nf0.format(R.roi_pct)+' %');
  set('.v-peak',money(R.peak));set('.h-peak',L.peak_h+R.low_year);
  set('.v-maxinv',R.max_investment===null?'—':money(R.max_investment));
  set('.v-minrev',money(R.min_revenue));
  set('.v-safety',R.margin_pct===null?'—':nf1.format(R.margin_pct)+' %');
  chart(R)}

buildParams();buildTable('investment');buildTable('sales');
var ch=$('.chart');ch.addEventListener('mouseover',tipOn);ch.addEventListener('focusin',tipOn);
ch.addEventListener('mouseout',tipOff);ch.addEventListener('focusout',tipOff);
$('.copy').addEventListener('click',function(){var a=$('.json');a.select();
  var done=function(){set('.copy',L.copied);setTimeout(function(){set('.copy',L.copy)},1500)};
  if(navigator.clipboard)navigator.clipboard.writeText(a.value).then(done,function(){document.execCommand('copy');done()});
  else{document.execCommand('copy');done()}});
$('.dl').addEventListener('click',function(){var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([$('.json').value],{type:'application/json'}));a.download='projet.json';
  document.body.appendChild(a);a.click();document.body.removeChild(a)});
update();
})();
"""


def _esc(s):
    from html import escape
    return escape(str(s))


def prepare(raw):
    """Project -> the reduced model edited on the page, plus what is left out."""
    import roi
    flat, catalog = roi.expand_catalog(raw)
    if "cash_flows" in flat:
        raise roi.InputError("the interactive page needs revenue and costs, not explicit cash_flows")
    base = {k: v for k, v in flat.items() if k not in ("scenarios", "sensitivity")}
    p = roi._normalise(base)
    cat = raw.get("catalog") or {}
    investment = [{"name": l["name"], "unit_price": l["unit_price"], "quantity": l["quantity"]}
                  for l in cat.get("investment", [])] or \
                 [{"name": p["name"], "unit_price": p["initial_investment"], "quantity": 1}]
    if "sales" in cat:
        sales = [{"name": l["name"], "unit_price": l["unit_price"], "unit_cost": l.get("unit_cost", 0),
                  "quantity": l["quantity"]} for l in cat["sales"]]
        fixed = catalog["sales"]["fixed_costs"]
    else:
        sales = [{"name": "—", "unit_price": p["annual_revenue"], "unit_cost": 0, "quantity": 1}]
        fixed = p["annual_costs"]
    ignored = [k for k in ("financing", "one_off", "scenarios", "sensitivity") if raw.get(k)]
    return {"name": p["name"], "currency": p["currency"], "horizon_years": p["horizon_years"],
            "discount_rate": p["discount_rate"], "subsidy": p["subsidy"], "annual_costs": fixed,
            "revenue_growth": p["revenue_growth"], "cost_growth": p["cost_growth"],
            "residual_value": p["residual_value"], "investment": investment, "sales": sales}, ignored


def render(raw, lang="fr", fragment=False, signature=True):
    """Interactive page for a project (with or without a catalog)."""
    L = T[lang]
    project, ignored = prepare(raw)
    data = json.dumps({"labels": L, "project": project}, ensure_ascii=False)
    data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

    def card(key, cls, label, hint_cls, hint):
        return ('<div class="card"><div class="ic"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></div>'
                '<div class="k">%s</div><div class="v %s"></div><div class="h %s">%s</div></div>'
                % (ICONS[key], label, cls, hint_cls, hint))

    def table(kind):
        if kind == "sales":
            head = [L["name"], L["price"], L["cost"], L["qty_y"], L["revenue"], L["margin"]]
            foot = '<td colspan="4">%s</td><td class="t-rev"></td><td class="t-mar"></td>' % L["total"]
        else:
            head = [L["name"], L["price"], L["qty"], L["total"]]
            foot = '<td colspan="3">%s</td><td class="t-inv"></td>' % L["total"]
        return ('<div class="scroll"><table class="cat %s"><thead><tr>%s</tr></thead><tbody></tbody>'
                '<tfoot><tr>%s</tr></tfoot></table></div>'
                '<div class="bar-actions"><button type="button" class="add-%s">+ %s</button></div>'
                % (kind, "".join("<th>%s</th>" % h for h in head), foot, kind, L["add"]))

    body = [
        '<div class="wrap">',
        '<div class="head"><div><h1>%s</h1><p class="sub">%s</p></div>'
        '<div class="badge"><i></i><span></span></div></div>' % (_esc(project["name"]), L["intro"]),
        '<div class="sticky"><div class="res"><div class="cards">%s</div></div>'
        '<p class="verdict no invalid hidden">%s</p></div>' % (
            card("npv", "v-npv", L["npv"], "", L["npv_h"]) + card("irr", "v-irr", L["irr"], "", L["irr_h"])
            + card("pb", "v-pb", L["pb"], "h-pb", L["pb_h"]) + card("roi", "v-roi", L["roi"], "", L["roi_h"])
            + card("peak", "v-peak", L["peak"], "h-peak", ""), L["invalid"]),
        '<div class="panel"><h2>%s</h2><p class="sub">%s</p>%s</div>' % (L["inv"], L["inv_h"], table("investment")),
        '<div class="panel alt"><h2>%s</h2><p class="sub">%s</p>%s</div>' % (L["sales"], L["sales_h"], table("sales")),
        '<div class="panel"><h2>%s</h2><p class="sub">&nbsp;</p><div class="grid2 params"></div>'
        '<p class="sums">%s <b class="s-inv"></b> · %s <b class="s-rev"></b> · %s <b class="s-cost"></b></p></div>'
        % (L["params"], L["sum_inv"], L["sum_rev"], L["sum_cost"]),
        '<div class="panel"><h2>%s</h2><p class="sub">%s, %s</p>'
        '<div class="legend"><span><i style="background:%s"></i>%s</span><span><i style="background:%s"></i>%s</span></div>'
        '<div class="chart"><div class="tip"></div><svg viewBox="0 0 760 310" role="img" aria-label="%s"></svg></div></div>'
        % (L["chart"], _esc(project["currency"]), L["chart_sub"], BLUE, L["pos"], ORANGE, L["neg"], L["chart"]),
        '<div class="panel"><h2>%s</h2><p class="sub">&nbsp;</p><div class="scroll"><table><tbody>'
        '<tr><td>%s</td><td class="v-maxinv"></td></tr><tr><td>%s</td><td class="v-minrev"></td></tr>'
        '<tr><td>%s</td><td class="v-safety"></td></tr></tbody></table></div></div>'
        % (L["thresholds"], L["maxinv"], L["minrev"], L["safety"]),
        '<details><summary>%s</summary><p class="sub" style="margin-top:8px">%s</p>'
        '<textarea class="json" readonly aria-label="JSON"></textarea><div class="bar-actions">'
        '<button type="button" class="primary dl">%s</button><button type="button" class="copy">%s</button></div></details>'
        % (L["export"], L["export_h"], L["download"], L["copy"]),
    ]
    note = L["note"]
    if ignored:
        note = L["ignored"] + ", ".join(L["ign"][k] for k in ignored) + ". " + note
    body.append('<p class="foot">%s%s</p></div>' % (
        _esc(note), ("<br>" + signature_html(lang)) if signature else ""))
    section = ('<section class="roi-report sim" lang="%s"><style>%s</style>%s'
               '<script type="application/json">%s</script><script>%s%s</script></section>'
               % (L["lang"], CSS, "".join(body), data, ENGINE_JS, UI_JS))
    if fragment:
        return section
    return ('<!DOCTYPE html>\n<html lang="%s"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><style>body{margin:0;background:#f8fafc}</style></head><body>%s</body></html>\n'
            % (L["lang"], _esc(project["name"]), section))
