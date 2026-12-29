#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيبني واجهة درع (ملف HTML واحد) من الكتالوج.

الاستخدام:  python3 gui/build_gui.py [--catalog PATH] [--out PATH] [--no-font]
الخط (Cairo) بيتحط جوه الملف نفسه، فالواجهة بتشتغل أوفلاين على النظام من غير نت.
"""
import argparse
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_CATALOG = os.path.join(ROOT, "catalog", "der3-catalog.json")
DEFAULT_FONT = os.path.join(ROOT, "assets", "fonts", "Cairo.ttf")
DEFAULT_LOGO = os.path.join(ROOT, "assets", "logo", "der3-logo-transparent.png")
DEFAULT_ICON = os.path.join(ROOT, "assets", "logo", "der3-icon-64.png")

HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DEEPLINUX — GO DEEP. THINK BEYOND.</title>
<link rel="icon" type="image/png" href="data:image/png;base64,__ICON__">
<style>
@font-face{font-family:'Cairo';src:url(data:font/ttf;base64,__FONT__) format('truetype');font-weight:200 1000;font-display:block;}
:root{
  --bg:#08070F; --bg2:#0D0B18;
  --glass:rgba(255,255,255,.045); --glass2:rgba(255,255,255,.075);
  --line:rgba(255,255,255,.09); --line2:rgba(255,255,255,.16);
  --txt:#F2F0FA; --dim:#9A96B4; --dim2:#6E6A88;
  --vio:#8B5CF6; --vio2:#A78BFA; --cy:#22D3EE; --ok:#34D399; --warn:#FBBF24;
  --r:18px; --s:8px;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{
  background:
    radial-gradient(900px 520px at 88% -8%, rgba(139,92,246,.28), transparent 60%),
    radial-gradient(760px 480px at 6% 4%, rgba(34,211,238,.13), transparent 62%),
    radial-gradient(700px 700px at 50% 120%, rgba(139,92,246,.12), transparent 60%),
    linear-gradient(180deg,var(--bg2),var(--bg) 55%);
  color:var(--txt); font-family:'Cairo',system-ui,sans-serif; font-weight:400;
  line-height:1.65; -webkit-font-smoothing:antialiased;
  padding:calc(var(--s)*3) calc(var(--s)*4) calc(var(--s)*6);
}
::selection{background:rgba(139,92,246,.35)}
/* ---------- الشريط العلوي ---------- */
.top{display:flex;align-items:center;gap:calc(var(--s)*3);padding:calc(var(--s)*2) calc(var(--s)*3);
  background:var(--glass);border:1px solid var(--line);border-radius:var(--r);
  backdrop-filter:blur(22px) saturate(140%);-webkit-backdrop-filter:blur(22px) saturate(140%);
  position:sticky;top:calc(var(--s)*2);z-index:40;box-shadow:0 18px 40px -24px #000}
.brand{display:flex;align-items:center;gap:calc(var(--s)*1.5);min-width:250px}
.logo{width:46px;height:46px;border-radius:14px;display:grid;place-items:center;flex:0 0 auto;
  background:radial-gradient(circle at 30% 15%,rgba(139,92,246,.42),rgba(10,8,20,.96) 70%);
  border:1px solid rgba(255,255,255,.16);
  box-shadow:0 10px 26px -12px rgba(139,92,246,.9), inset 0 1px 0 rgba(255,255,255,.18)}
.logo img{height:30px;width:auto;display:block;filter:drop-shadow(0 2px 5px rgba(0,0,0,.75))}
.brand h1{font-size:21px;font-weight:800;letter-spacing:.6px;line-height:1.1;
  font-family:'Cairo',system-ui,sans-serif}
.brand p{font-size:11.5px;color:var(--dim);font-weight:400;margin-top:2px}
.search{flex:1;position:relative}
.search svg{position:absolute;right:16px;top:50%;transform:translateY(-50%);opacity:.5}
.search input{width:100%;height:46px;padding:0 46px 0 18px;border-radius:14px;
  background:rgba(255,255,255,.05);border:1px solid var(--line);color:var(--txt);
  font-family:'Cairo';font-size:14px;outline:none;transition:.18s}
.search input::placeholder{color:var(--dim2)}
.search input:focus{border-color:rgba(139,92,246,.6);background:rgba(139,92,246,.09);
  box-shadow:0 0 0 4px rgba(139,92,246,.12)}
.pill{height:34px;padding:0 14px;border-radius:11px;display:flex;align-items:center;gap:7px;
  font-size:12px;font-weight:600;border:1px solid var(--line);background:rgba(255,255,255,.04);
  color:var(--dim);white-space:nowrap}
.pill b{color:var(--vio2);font-weight:700}
.dot{width:7px;height:7px;border-radius:50%;background:var(--ok);box-shadow:0 0 10px var(--ok)}
/* ---------- التخطيط ---------- */
.shell{display:grid;grid-template-columns:1fr 286px;gap:calc(var(--s)*3);margin-top:calc(var(--s)*3);align-items:start}
.rail{position:sticky;top:calc(var(--s)*14);display:flex;flex-direction:column;gap:calc(var(--s)*1.25);
  padding:calc(var(--s)*2);background:var(--glass);border:1px solid var(--line);border-radius:var(--r);
  backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px)}
.rail h2{font-size:11px;font-weight:700;color:var(--dim2);letter-spacing:1.5px;margin:0 8px 4px}
.cat{display:flex;align-items:center;gap:12px;padding:11px 12px;border-radius:13px;cursor:pointer;
  border:1px solid transparent;transition:.16s;color:var(--dim);font-size:14px;font-weight:500}
.cat:hover{background:rgba(255,255,255,.05);color:var(--txt)}
.cat.on{background:linear-gradient(90deg,rgba(139,92,246,.22),rgba(139,92,246,.06));
  border-color:rgba(139,92,246,.42);color:#fff;font-weight:600}
.cat .ic{width:32px;height:32px;border-radius:10px;display:grid;place-items:center;flex:0 0 auto;
  background:rgba(255,255,255,.06);border:1px solid var(--line)}
.cat.on .ic{background:rgba(139,92,246,.3);border-color:rgba(167,139,250,.5)}
.cat .n{margin-inline-start:auto;font-size:11.5px;color:var(--dim2);font-weight:600}
/* ---------- الهيرو ---------- */
.hero{padding:calc(var(--s)*3) calc(var(--s)*3.5);border-radius:var(--r);margin-bottom:calc(var(--s)*3);
  background:linear-gradient(120deg,rgba(139,92,246,.18),rgba(34,211,238,.07) 55%,transparent);
  border:1px solid var(--line);position:relative;overflow:hidden}
.hero:after{content:"";position:absolute;inset:auto -60px -120px auto;width:340px;height:340px;border-radius:50%;
  background:radial-gradient(circle,rgba(139,92,246,.35),transparent 65%);filter:blur(20px)}
.hero h2{font-size:27px;font-weight:800;letter-spacing:-.6px}
.hero h2 span{background:linear-gradient(95deg,var(--vio2),var(--cy));-webkit-background-clip:text;
  background-clip:text;color:transparent}
.hero p{color:var(--dim);font-size:14px;margin-top:6px;max-width:620px}
.stats{display:flex;gap:calc(var(--s)*3.5);margin-top:calc(var(--s)*2.5);flex-wrap:wrap}
.stat b{display:block;font-size:22px;font-weight:800;letter-spacing:-.5px}
.stat span{font-size:11.5px;color:var(--dim2);font-weight:500}
/* ---------- الكروت ---------- */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(268px,1fr));gap:calc(var(--s)*2)}
.card{padding:calc(var(--s)*2.25) calc(var(--s)*2.5);border-radius:var(--r);cursor:pointer;
  background:var(--glass);border:1px solid var(--line);transition:.2s;position:relative;overflow:hidden;
  backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
.card:hover{transform:translateY(-3px);border-color:var(--line2);background:var(--glass2);
  box-shadow:0 22px 44px -26px rgba(139,92,246,.75)}
.card .hd{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.card .nm{font-family:ui-monospace,'SF Mono',Menlo,monospace;font-size:15px;font-weight:600;
  direction:ltr;color:#fff;letter-spacing:-.2px}
.card .ar{font-size:12.5px;color:var(--vio2);font-weight:600;margin-top:2px}
.card .ds{font-size:12.5px;color:var(--dim);margin-top:10px;line-height:1.7;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card .ft{display:flex;align-items:center;gap:8px;margin-top:calc(var(--s)*1.75);flex-wrap:wrap}
.tag{font-size:10.5px;padding:3px 9px;border-radius:8px;border:1px solid var(--line);
  color:var(--dim);background:rgba(255,255,255,.03);font-weight:500}
.tag.l1{color:#6EE7B7;border-color:rgba(110,231,183,.28);background:rgba(52,211,153,.08)}
.tag.l2{color:#FCD34D;border-color:rgba(252,211,77,.26);background:rgba(251,191,36,.08)}
.tag.l3{color:#FCA5A5;border-color:rgba(252,165,165,.26);background:rgba(248,113,113,.08)}
.tag.ok{color:#6EE7B7;border-color:rgba(110,231,183,.3)}
.sec{font-size:13px;font-weight:700;color:var(--dim);letter-spacing:.3px;margin:0 0 calc(var(--s)*2);
  display:flex;align-items:center;gap:10px}
.sec:after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
/* ---------- لوحة التفاصيل ---------- */
.scrim{position:fixed;inset:0;background:rgba(4,3,10,.66);backdrop-filter:blur(6px);opacity:0;
  pointer-events:none;transition:.22s;z-index:60}
.scrim.on{opacity:1;pointer-events:auto}
.panel{position:fixed;top:0;left:0;height:100%;width:min(520px,94vw);z-index:70;
  background:linear-gradient(180deg,rgba(18,15,32,.97),rgba(10,8,20,.99));
  border-inline-end:1px solid var(--line2);box-shadow:40px 0 90px -40px #000;
  transform:translateX(-102%);transition:transform .28s cubic-bezier(.22,1,.36,1);
  display:flex;flex-direction:column}
.panel.on{transform:none}
.panel .ph{padding:calc(var(--s)*3) calc(var(--s)*3.5) calc(var(--s)*2);border-bottom:1px solid var(--line)}
.panel .pb{padding:calc(var(--s)*3) calc(var(--s)*3.5);overflow:auto;flex:1}
.panel .pf{padding:calc(var(--s)*2.5) calc(var(--s)*3.5);border-top:1px solid var(--line);
  display:flex;gap:10px;background:rgba(255,255,255,.02)}
.panel h3{font-family:ui-monospace,Menlo,monospace;font-size:22px;direction:ltr;text-align:right;
  font-weight:700;letter-spacing:-.4px}
.panel .sub{color:var(--vio2);font-weight:600;font-size:14px;margin-top:2px}
.panel .close{position:absolute;top:calc(var(--s)*3);left:calc(var(--s)*3);width:34px;height:34px;
  border-radius:11px;border:1px solid var(--line);background:rgba(255,255,255,.05);color:var(--dim);
  cursor:pointer;display:grid;place-items:center;font-size:18px;line-height:1}
.panel .close:hover{color:#fff;border-color:var(--line2)}
.lbl{font-size:10.5px;font-weight:700;color:var(--dim2);letter-spacing:1.2px;margin-bottom:8px}
.body-txt{font-size:14px;color:#DCD9EC;line-height:1.95}
.cmd{margin-top:calc(var(--s)*2.5);background:rgba(0,0,0,.42);border:1px solid var(--line);
  border-radius:13px;padding:14px 16px;font-family:ui-monospace,Menlo,monospace;font-size:13px;
  direction:ltr;text-align:left;color:#A5F3FC;overflow:auto;white-space:pre-wrap;word-break:break-all}
.btn{height:38px;padding:0 18px;border-radius:12px;border:1px solid var(--line2);
  background:rgba(255,255,255,.06);color:var(--txt);font-family:'Cairo';font-size:13px;font-weight:600;
  cursor:pointer;display:inline-flex;align-items:center;gap:7px;transition:.16s}
.btn:hover{background:rgba(255,255,255,.11)}
.btn.pri{background:linear-gradient(140deg,rgba(139,92,246,.95),rgba(124,58,237,.9));
  border-color:rgba(167,139,250,.6);box-shadow:0 12px 28px -14px rgba(139,92,246,.9)}
.btn.pri:hover{filter:brightness(1.08)}
.btn:disabled{opacity:.45;cursor:not-allowed}
.kv{display:flex;justify-content:space-between;padding:11px 0;border-bottom:1px solid rgba(255,255,255,.05);font-size:13px}
.kv span{color:var(--dim2)}.kv b{font-weight:600}
.note{margin-top:calc(var(--s)*2);padding:12px 14px;border-radius:12px;font-size:12.5px;line-height:1.8;
  background:rgba(251,191,36,.08);border:1px solid rgba(251,191,36,.25);color:#FDE68A}
.foot{margin-top:calc(var(--s)*5);padding-top:calc(var(--s)*2.5);border-top:1px solid var(--line);
  display:flex;justify-content:space-between;align-items:center;color:var(--dim2);font-size:11.5px}
.foot a{color:var(--dim);text-decoration:none}
.empty{padding:calc(var(--s)*8);text-align:center;color:var(--dim2);font-size:14px}
@media(max-width:1080px){.shell{grid-template-columns:1fr}
  .rail{position:static;order:-1;flex-direction:row;flex-wrap:nowrap;overflow-x:auto;
    padding:calc(var(--s)*1.25);gap:6px;scrollbar-width:none}
  .rail::-webkit-scrollbar{display:none}
  .rail h2{display:none}.cat{white-space:nowrap;flex:0 0 auto;padding:9px 12px;font-size:13px}
  .cat .ic{width:26px;height:26px;border-radius:8px}.cat .ic svg{width:14px;height:14px}
  .brand p{display:none}.brand{min-width:auto}}
@media(max-width:720px){body{padding:calc(var(--s)*2)}
  .top{flex-wrap:wrap;position:static;gap:10px;padding:calc(var(--s)*1.75)}
  .brand{flex:1;min-width:0}.brand h1{font-size:21px}
  .search{order:3;flex:1 1 100%}.search input{height:42px}
  .pill.base{display:none}
  .grid{grid-template-columns:1fr}.hero h2{font-size:22px}.hero{padding:calc(var(--s)*2.5)}
  .stats{gap:calc(var(--s)*2.5)}.stat b{font-size:19px}
  .panel{width:100%}}
</style>
</head>
<body>
<div class="top">
  <div class="brand">
    <div class="logo"><img src="data:image/png;base64,__LOGO__" alt="DEEPLINUX"></div>
    <div><h1>DEEPLINUX</h1><p>درع · طبقة أمن سيبراني عربية</p></div>
  </div>
  <div class="search">
    __SEARCHICON__
    <input id="q" type="search" placeholder="دوّر: حقن، واي فاي، nmap…" autocomplete="off">
  </div>
  <div class="pill base"><span class="dot"></span> DEEPLINUX <b id="basever">1.0</b></div>
  <div class="pill">الإصدار <b>__VERSION__</b></div>
</div>

<div class="shell">
  <main>
    <section class="hero">
      <h2>ستين أداة، <span>بشرح عربي</span> وشكل واحد</h2>
      <p>درع هو طبقة الأدوات جوه DEEPLINUX: أدوات أمن سيبراني مفتوحة المصدر، مختارة ومنظمة في 8 أقسام، وكل أداة جنبها شرح عربي ومثال جاهز.</p>
      <div class="stats">
        <div class="stat"><b>__NTOOLS__</b><span>أداة مختارة</span></div>
        <div class="stat"><b>__NCATS__</b><span>قسم</span></div>
        <div class="stat"><b id="stat-ok">—</b><span>متاح على الجهاز</span></div>
        <div class="stat"><b>عربي</b><span>وصف ومثال لكل أداة</span></div>
      </div>
    </section>
    <div class="sec" id="sec-title">كل الأدوات</div>
    <div class="grid" id="grid"></div>
    <div class="foot">
      <span>DEEPLINUX 1.0 · درع __VERSION__ · أدوات مفتوحة المصدر وبتاعة أصحابها · للاستخدام الأخلاقي بموافقة كتابية</span>
      <span>اختبار أخلاقي بس — بموافقة كتابية</span>
    </div>
  </main>
  <aside class="rail" id="rail"><h2>الأقسام</h2></aside>
</div>

<div class="scrim" id="scrim"></div>
<div class="panel" id="panel">
  <div class="ph">
    <button class="close" id="close">×</button>
    <div class="lbl">أداة</div>
    <h3 id="p-name"></h3>
    <div class="sub" id="p-ar"></div>
  </div>
  <div class="pb">
    <div class="lbl">الشرح</div>
    <div class="body-txt" id="p-desc"></div>
    <div class="lbl" style="margin-top:24px">مثال جاهز</div>
    <div class="cmd" id="p-cmd"></div>
    <div id="p-note"></div>
    <div style="margin-top:24px">
      <div class="kv"><span>القسم</span><b id="p-cat"></b></div>
      <div class="kv"><span>المستوى</span><b id="p-lvl"></b></div>
      <div class="kv"><span>الحزمة في النظام</span><b id="p-pkg" style="font-family:ui-monospace,monospace;direction:ltr"></b></div>
      <div class="kv"><span>الحالة على الجهاز</span><b id="p-st"></b></div>
    </div>
  </div>
  <div class="pf">
    <button class="btn pri" id="p-run">تشغيل</button>
    <button class="btn" id="p-copy">نسخ الأمر</button>
    <button class="btn" id="p-cli">أمر الترمنال</button>
  </div>
</div>

<script>
const CAT = __CATALOG__;
const LVL = {"1":"مبتدئ","2":"متوسط","3":"متقدم"};
const LVC = {"1":"l1","2":"l2","3":"l3"};
const ICONS = {
  recon:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>',
  web:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 2.5 15.4 0 18M12 3c-2.5 2.6-2.5 15.4 0 18"/></svg>',
  pass:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="8" cy="12" r="4.2"/><path d="M12.2 12H21M18 12v3.2M15 12v2.4"/></svg>',
  wifi:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M2.5 8.5a15 15 0 0 1 19 0M6 12.4a10 10 0 0 1 12 0M9.4 16.2a5 5 0 0 1 5.2 0"/><circle cx="12" cy="19.6" r="1.2" fill="currentColor" stroke="none"/></svg>',
  mitm:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3" y="3" width="6" height="6" rx="1.6"/><rect x="15" y="15" width="6" height="6" rx="1.6"/><path d="M9 6h6a3 3 0 0 1 3 3v6"/></svg>',
  exploit:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="7" y="7" width="10" height="12" rx="5"/><path d="M12 7V4M9 4h6M4 10h3M17 10h3M5 17l2-2M19 17l-2-2"/></svg>',
  post:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="m7 9 3 3-3 3M12.5 15H17"/></svg>',
  forensics:'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/></svg>'
};
let state = {cat:null, q:'', status:{}, okCount:0, openId:null};
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

function norm(s){return s.toLowerCase().replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[\u064B-\u0652]/g,'')}

function renderRail(){
  const rail = $('#rail');
  rail.innerHTML = '<h2>الأقسام</h2>' + CAT.categories.map(c=>{
    const n = CAT.tools.filter(t=>t.cat===c.id).length;
    return `<div class="cat ${state.cat===c.id?'on':''}" data-c="${c.id}">
      <div class="ic">${ICONS[c.id]||ICONS.recon}</div><span>${esc(c.ar)}</span><span class="n">${n}</span></div>`;
  }).join('');
  rail.querySelectorAll('.cat').forEach(el=>el.onclick=()=>{
    state.cat = state.cat===el.dataset.c ? null : el.dataset.c; render();
  });
}

function renderGrid(){
  let list = CAT.tools.filter(t=>!state.cat || t.cat===state.cat);
  if(state.q){
    const q = norm(state.q);
    list = list.filter(t => norm([t.id,t.cmd,t.ar,t.desc,t.tags.join(' ')].join(' ')).includes(q));
  }
  const c = CAT.categories.find(x=>x.id===state.cat);
  $('#sec-title').textContent = state.q ? `نتيجة البحث عن «${state.q}» — ${list.length}`
    : c ? `${c.ar} — ${list.length} أداة` : `كل الأدوات — ${list.length}`;
  const grid = $('#grid');
  if(!list.length){ grid.innerHTML = '<div class="empty">مفيش حاجة بالاسم دا. جرّب كلمة تانية زي «حقن» أو «wifi».</div>'; return; }
  grid.innerHTML = list.map(t=>{
    const st = state.status[t.id];
    return `<article class="card" data-t="${t.id}">
      <div class="hd"><div><div class="nm">${esc(t.cmd)}</div><div class="ar">${esc(t.ar)}</div></div></div>
      <p class="ds">${esc(t.desc)}</p>
      <div class="ft"><span class="tag ${LVC[t.lvl]}">${LVL[t.lvl]}</span>
        <span class="tag">${esc((CAT.categories.find(x=>x.id===t.cat)||{}).ar||'')}</span>
        ${st===true?'<span class="tag ok">متاح</span>':''}</div>
    </article>`;
  }).join('');
  grid.querySelectorAll('.card').forEach(el=>el.onclick=()=>openTool(el.dataset.t, true));
}

function render(){ renderRail(); renderGrid(); }

function openTool(id, push){
  const t = CAT.tools.find(x=>x.id===id); if(!t) return;
  const c = CAT.categories.find(x=>x.id===t.cat)||{};
  $('#p-name').textContent = t.cmd;
  $('#p-ar').textContent = t.ar;
  $('#p-desc').textContent = t.desc;
  $('#p-cmd').textContent = t.example;
  $('#p-cat').textContent = c.ar||'';
  $('#p-lvl').textContent = LVL[t.lvl];
  $('#p-pkg').textContent = t.pkg;
  const st = state.status[t.id];
  $('#p-st').innerHTML = st===true ? '<span style="color:#6EE7B7">متاح</span>'
    : st===false ? '<span style="color:#FCA5A5">مش مثبت</span>' : '<span style="color:#9A96B4">—</span>';
  $('#p-note').innerHTML = st===false ? `<div class="note">مش مثبت على الجهاز. ثبته بالأمر:<br>
    <code style="direction:ltr;display:inline-block;font-family:monospace">sudo apt install -y ${esc(t.pkg)}</code></div>` : '';
  $('#p-run').disabled = st===false;
  $('#p-run').textContent = st===false ? 'تشغيل (مش مثبت)' : 'تشغيل';
  $('#p-run').onclick = async ()=>{
    try{
      const r = await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({id:t.id,args:[]})});
      const j = await r.json();
      $('#p-note').innerHTML = `<div class="note" style="${j.ok?'background:rgba(52,211,153,.1);border-color:rgba(52,211,153,.3);color:#A7F3D0':''}">
        ${j.ok? 'اتشغلت في ترمنال: <code style="direction:ltr">'+esc(j.command)+'</code>' : esc(j.error||'فشل')}</div>`;
    }catch(e){
      $('#p-note').innerHTML = '<div class="note">التشغيل من الواجهة بيشتغل لما تفتحها بـ <code>der3 gui</code>.</div>';
    }
  };
  $('#p-copy').onclick = ()=>{ navigator.clipboard?.writeText(t.example);
    $('#p-copy').textContent='اتنسخ ✓'; setTimeout(()=>$('#p-copy').textContent='نسخ الأمر',1200); };
  $('#p-cli').onclick = ()=>{ navigator.clipboard?.writeText('der3 show '+t.id);
    $('#p-cli').textContent='اتنسخ ✓'; setTimeout(()=>$('#p-cli').textContent='أمر الترمنال',1200); };
  state.openId = t.id;
  $('#panel').classList.add('on'); $('#scrim').classList.add('on');
  if(push) history.replaceState(null,'','#/tool/'+t.id);
}
function closePanel(){ state.openId = null;
  $('#panel').classList.remove('on'); $('#scrim').classList.remove('on');
  history.replaceState(null,'',location.pathname); }

$('#close').onclick = closePanel;
$('#scrim').onclick = closePanel;
document.addEventListener('keydown', e=>{ if(e.key==='Escape') closePanel(); });
$('#q').addEventListener('input', e=>{ state.q = e.target.value.trim(); renderGrid(); });
$('#basever').textContent = '1.0';

render();
fetch('/api/status').then(r=>r.json()).then(s=>{
  state.status = s; state.okCount = Object.values(s).filter(Boolean).length;
  $('#stat-ok').textContent = state.okCount; render();
  if(state.openId) openTool(state.openId, false);
}).catch(()=>{ $('#stat-ok').textContent = '—'; });

const h = location.hash.match(/^#\/tool\/(.+)$/);
if(h) openTool(h[1], false);
</script>
</body>
</html>
"""

SHIELD = ('<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#0B0818" '
          'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
          '<path d="M12 2.6 20 6v6c0 5-3.4 8.2-8 9.4C7.4 20.2 4 17 4 12V6z"/>'
          '<path d="m8.6 12.2 2.4 2.4 4.4-4.6"/></svg>')

SEARCHICON = ('<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#9A96B4" '
              'stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/>'
              '<path d="m20 20-3.6-3.6"/></svg>')


def _b64(path):
    if path and os.path.isfile(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    return ""


def build(catalog_path, out_path, font_path=None, logo_path=None, icon_path=None):
    with open(catalog_path, encoding="utf-8") as f:
        cat = json.load(f)
    font_b64 = ""
    if font_path and os.path.isfile(font_path):
        with open(font_path, "rb") as f:
            font_b64 = base64.b64encode(f.read()).decode("ascii")
    html = (HTML
            .replace("__FONT__", font_b64)
            .replace("__LOGO__", _b64(logo_path))
            .replace("__ICON__", _b64(icon_path))
            .replace("__SEARCHICON__", SEARCHICON)
            .replace("__TAGLINE__", cat["tagline"])
            .replace("__VERSION__", cat["version"])
            .replace("__NTOOLS__", str(len(cat["tools"])))
            .replace("__NCATS__", str(len(cat["categories"])))
            .replace("__CATALOG__", json.dumps(cat, ensure_ascii=False)))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path, len(html)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--catalog", default=DEFAULT_CATALOG)
    p.add_argument("--out", default=os.path.join(HERE, "der3.html"))
    p.add_argument("--font", default=DEFAULT_FONT)
    p.add_argument("--logo", default=DEFAULT_LOGO)
    p.add_argument("--icon", default=DEFAULT_ICON)
    p.add_argument("--no-font", action="store_true")
    a = p.parse_args()
    out, size = build(a.catalog, a.out, None if a.no_font else a.font, a.logo, a.icon)
    print(f"اتبنى: {out} ({size/1024:.0f} كيلو)")


if __name__ == "__main__":
    main()
