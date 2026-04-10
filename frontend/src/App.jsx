import { useState, useEffect, useRef } from "react";
import {
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer,
} from "recharts";
import { AlertTriangle, ChevronRight, CheckCircle, Radio, ArrowLeft, Send, Loader2 } from "lucide-react";

/* ═══════════════════════════════════════════════════════════════════
   SESHΛT — Agentic AI Governance Scanner · v4 CONNECTED
   ═══════════════════════════════════════════════════════════════════ */

const GOLD = "#D4A017", OBSIDIAN = "#06080D";
const GRADE_C = { A: "#10B981", B: "#3B82F6", C: "#D4A017", D: "#EF4444", F: "#DC2626" };
const RISK_COLORS = { unacceptable: "#DC2626", high: "#EF4444", limited: "#D4A017", minimal: "#10B981" };
const RISK_LABELS = { unacceptable: "INACCEPTABLE", high: "HAUT", limited: "LIMITÉ", minimal: "MINIMAL" };
const MAT_C = { 0: "#EF4444", 1: "#F59E0B", 2: "#0EA5E9", 3: "#10B981" };

// ── API ──
const API = window.location.port === "3000" ? "http://localhost:8000/api" : `${window.location.origin}/api`;
async function apiFetch(path, opts = {}) {
  const r = await fetch(`${API}${path}`, { headers: { "Content-Type": "application/json" }, ...opts, body: opts.body ? JSON.stringify(opts.body) : undefined });
  if (!r.ok) { const e = await r.json().catch(() => ({})); throw new Error(e.detail || r.statusText); }
  return r.json();
}

// ── Mock fallback ──
const MOCK_DASH = {
  organization: { name: "Démo", size_label: "ETI" },
  summary: { total_agents: 3, assessed_agents: 0, overall_score: 0, grade: "F", total_gaps: 0, critical_gaps: 0 },
  financial: { exposure_mid_formatted: "0 €", quick_wins_formatted: "0 €", max_ai_act_fine_formatted: "35.0M €" },
  spider_data: [], top_risks: [],
  agents: [
    { id: "copilot-m365", name: "Microsoft Copilot M365", vendor: "Microsoft", eu_risk_level: "limited", user_count: 500, has_assessment: false, source: "manual" },
    { id: "chatgpt-enterprise", name: "ChatGPT Enterprise", vendor: "OpenAI", eu_risk_level: "minimal", user_count: 150, has_assessment: false, source: "manual" },
    { id: "github-copilot", name: "GitHub Copilot", vendor: "GitHub", eu_risk_level: "limited", user_count: 30, has_assessment: false, source: "manual" },
  ],
};

// ═══════════════ COMPONENTS ═══════════════

function OracleBg() {
  const c = useRef(null);
  useEffect(() => {
    const cv = c.current; if (!cv) return;
    const ctx = cv.getContext("2d"); let w, h, frame;
    const gl = "𓀀𓁀𓂀𓃀𓄀𓅀𓆀𓇀𓈀𓉀𓊀𓋀𓌀𓍀𓇋𓂧𓃭𓆣𓅃".split("");
    const ps = []; const resize = () => { w = cv.width = window.innerWidth; h = cv.height = window.innerHeight * 4; }; resize();
    for (let i = 0; i < 40; i++) ps.push({ x: Math.random()*w, y: Math.random()*h, s: 0.1+Math.random()*0.2, sz: 9+Math.random()*6, o: 0.015+Math.random()*0.02, g: gl[~~(Math.random()*gl.length)], r: Math.random()*0.4-0.2 });
    const draw = () => { ctx.clearRect(0,0,w,h); ctx.strokeStyle="rgba(212,160,23,0.01)"; ctx.lineWidth=0.5; for(let x=0;x<w;x+=80){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();} for(let y=0;y<h;y+=80){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();} ps.forEach(p=>{ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.r);ctx.font=`${p.sz}px serif`;ctx.fillStyle=`rgba(212,160,23,${p.o})`;ctx.fillText(p.g,0,0);ctx.restore();p.y+=p.s;if(p.y>h){p.y=-20;p.x=Math.random()*w;}}); frame=requestAnimationFrame(draw);}; draw();
    window.addEventListener("resize",resize); return()=>{cancelAnimationFrame(frame);window.removeEventListener("resize",resize);};
  }, []);
  return <canvas ref={c} className="fixed inset-0 pointer-events-none" style={{ zIndex: 0 }} />;
}

function Logo() {
  return (
    <svg width={92} height={22} viewBox="0 0 420 100" fill="none">
      <defs><linearGradient id="gG" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stopColor="#F5D061"/><stop offset="50%" stopColor="#D4A017"/><stop offset="100%" stopColor="#B8860B"/></linearGradient><linearGradient id="gG2" x1="0%" y1="100%" x2="100%" y2="0%"><stop offset="0%" stopColor="#D4A017"/><stop offset="100%" stopColor="#F5D061"/></linearGradient><filter id="gl"><feGaussianBlur stdDeviation="1.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
      {"SESH".split("").map((ch,i)=><text key={i} x={10+i*52} y="76" fontFamily="'Cormorant Garamond',serif" fontSize="74" fontWeight="600" fill="url(#gG)" letterSpacing="6">{ch}</text>)}
      <g filter="url(#gl)"><polygon points="256,10 282,76 230,76" fill="none" stroke="url(#gG2)" strokeWidth="3.5" strokeLinejoin="round"/><line x1="238" y1="56" x2="274" y2="56" stroke="url(#gG2)" strokeWidth="2.5"/><ellipse cx="256" cy="44" rx="6.5" ry="4.5" fill="none" stroke="#F5D061" strokeWidth="1.2" opacity="0.8"/><circle cx="256" cy="44" r="1.8" fill="#F5D061" opacity="0.9"/></g>
      <text x="296" y="76" fontFamily="'Cormorant Garamond',serif" fontSize="74" fontWeight="600" fill="url(#gG)" letterSpacing="6">T</text>
    </svg>
  );
}

function Mk({ s = 28 }) {
  return <svg width={s} height={s} viewBox="0 0 50 50" fill="none"><defs><linearGradient id="mG" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stopColor="#F5D061"/><stop offset="100%" stopColor="#B8860B"/></linearGradient></defs><polygon points="25,3 47,43 3,43" fill="none" stroke="url(#mG)" strokeWidth="2" strokeLinejoin="round"/><line x1="10" y1="33" x2="40" y2="33" stroke="url(#mG)" strokeWidth="1.5"/><ellipse cx="25" cy="25" rx="5" ry="3.5" fill="none" stroke="#F5D061" strokeWidth="1.2"/><circle cx="25" cy="25" r="1.5" fill="#F5D061"/></svg>;
}

function AnimN({ value, decimals = 0, duration = 2000 }) {
  const [d, setD] = useState(0); const ref = useRef(null); const st = useRef(false);
  useEffect(() => { const el = ref.current; if(!el) return; const obs = new IntersectionObserver(([e])=>{if(e.isIntersecting&&!st.current){st.current=true;const s=performance.now();const a=(n)=>{const t=Math.min((n-s)/duration,1);setD((1-Math.pow(1-t,4))*value);if(t<1)requestAnimationFrame(a);};requestAnimationFrame(a);}},{threshold:0.3}); obs.observe(el); return()=>obs.disconnect(); }, [value]);
  return <span ref={ref}>{d.toFixed(decimals)}</span>;
}

function Pulse({ score, grade, size = 280 }) {
  const color = GRADE_C[grade] || GOLD, r = size/2-24, circ = 2*Math.PI*r*0.75, off = circ-(score/100)*circ;
  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      {[0,1,2].map(i=><div key={i} className="absolute rounded-full" style={{ width:size+i*40,height:size+i*40,border:`1px solid rgba(212,160,23,${0.04-i*0.012})`,animation:`pr ${3+i*0.7}s ease-out infinite`,animationDelay:`${i*0.5}s`}}/>)}
      <div className="absolute w-full h-full" style={{animation:"rs 8s linear infinite"}}><div className="absolute top-1/2 left-1/2 w-1/2 h-[1px]" style={{background:"linear-gradient(90deg,rgba(212,160,23,0.15),transparent)",transformOrigin:"left center"}}/></div>
      <svg width={size} height={size} className="-rotate-[135deg] relative z-10">
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke="rgba(212,160,23,0.04)" strokeWidth="2" strokeDasharray={circ} strokeDashoffset={circ*0.25} strokeLinecap="round"/>
        {Array.from({length:40}).map((_,i)=>{const a=(-135+i*6.75)*Math.PI/180;return <line key={i} x1={size/2+(r+4)*Math.cos(a)} y1={size/2+(r+4)*Math.sin(a)} x2={size/2+(r+(i%5===0?11:7))*Math.cos(a)} y2={size/2+(r+(i%5===0?11:7))*Math.sin(a)} stroke={`rgba(212,160,23,${i%5===0?.15:.05})`} strokeWidth={i%5===0?1.5:.5}/>})}
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke={color} strokeWidth="5" strokeDasharray={circ} strokeDashoffset={off+circ*0.25} strokeLinecap="round" style={{transition:"stroke-dashoffset 2.5s cubic-bezier(0.16,1,0.3,1)",filter:`drop-shadow(0 0 15px ${color}40)`}}/>
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center z-20">
        <span className="text-6xl tracking-tight" style={{color,fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}><AnimN value={score} decimals={1}/></span>
        <span className="text-[9px] tracking-[0.4em] mt-1 opacity-20 uppercase">score global</span>
        <div className="mt-3 px-5 py-1 border" style={{borderColor:`${color}30`,background:`${color}06`}}>
          <span className="text-2xl tracking-[0.2em]" style={{color,fontFamily:"'Cormorant Garamond',serif",fontWeight:600}}>{grade}</span>
        </div>
      </div>
      <style>{`@keyframes pr{0%{transform:scale(1);opacity:1}100%{transform:scale(1.15);opacity:0}}@keyframes rs{from{transform:rotate(0)}to{transform:rotate(360deg)}}@keyframes gp{0%,100%{opacity:.6}50%{opacity:1}}`}</style>
    </div>
  );
}

function Sec({ title, sub, children, right }) {
  return <div><div className="flex items-end justify-between mb-4"><div><p className="text-[10px] tracking-[0.25em] uppercase opacity-20">{title}</p>{sub&&<p className="text-[10px] opacity-10 mt-0.5">{sub}</p>}</div>{right}</div><div className="border border-[#D4A017]/[0.06] bg-white/[0.008]">{children}</div></div>;
}

function SC({ label, value, sub, accent = GOLD }) {
  return <div className="p-4 bg-white/[0.008] hover:bg-white/[0.02] transition-all relative"><div className="absolute top-0 left-0 w-3 h-3 border-t border-l" style={{borderColor:`${accent}20`}}/><div className="absolute bottom-0 right-0 w-3 h-3 border-b border-r" style={{borderColor:`${accent}20`}}/><p className="text-[9px] tracking-[0.2em] uppercase opacity-20 mb-2">{label}</p><p className="text-2xl" style={{color:accent,fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}>{value}</p>{sub&&<p className="text-[10px] opacity-15 mt-1">{sub}</p>}</div>;
}

// ═══════════════ DASHBOARD ═══════════════

function Dashboard({ data: d, onAgent, onScan, scanning }) {
  const days = Math.max(0, Math.ceil((new Date("2026-08-02") - new Date()) / 86400000));
  return (
    <div className="space-y-10">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-5 flex flex-col items-center py-4">
          <Pulse score={d.summary.overall_score} grade={d.summary.grade} size={240}/>
          {d.spider_data?.length > 0 ? (
            <div className="flex gap-10 mt-6">
              <div className="text-center"><p className="text-[8px] tracking-[0.3em] uppercase opacity-15 mb-1">OWASP</p><p className="text-xl" style={{color:"#0EA5E9",fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}>{d._owaspScore||"—"}</p></div>
              <div className="w-px bg-white/[0.04]"/>
              <div className="text-center"><p className="text-[8px] tracking-[0.3em] uppercase opacity-15 mb-1">EU AI ACT</p><p className="text-xl" style={{color:"#A78BFA",fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}>{d._euaiScore||"—"}</p></div>
            </div>
          ) : <p className="text-[10px] opacity-15 mt-6">Évaluez un agent pour voir les scores</p>}
        </div>
        <div className="lg:col-span-3 grid grid-cols-1 gap-[1px] border border-[#D4A017]/[0.06]">
          <SC label="Agents IA" value={d.summary.total_agents} sub={`${d.summary.assessed_agents} évalué(s)`}/>
          <SC label="Gaps critiques" value={d.summary.critical_gaps} sub={`${d.summary.total_gaps} total`} accent="#EF4444"/>
          <SC label="Exposition" value={d.financial.exposure_mid_formatted||"0 €"} sub="scénario moyen / an"/>
          <SC label="Quick wins" value={d.financial.quick_wins_formatted||"0 €"} sub="risque éliminable" accent="#10B981"/>
        </div>
        <div className="lg:col-span-4 border border-[#D4A017]/[0.06] bg-white/[0.008] p-5">
          <p className="text-[9px] tracking-[0.2em] uppercase opacity-15 mb-3">OWASP Agentic Top 10</p>
          {d.spider_data?.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}><RadarChart data={d.spider_data}><PolarGrid stroke="rgba(212,160,23,0.06)"/><PolarAngleAxis dataKey="category_short" tick={{fill:"rgba(255,255,255,0.25)",fontSize:8,fontFamily:"'JetBrains Mono'"}}/><PolarRadiusAxis angle={90} domain={[0,100]} tick={false} axisLine={false}/><Radar dataKey="score" stroke="#D4A017" fill="#D4A017" fillOpacity={0.06} strokeWidth={1.5} dot={{fill:"#D4A017",r:2,strokeWidth:0}}/></RadarChart></ResponsiveContainer>
          ) : <div className="h-[260px] flex items-center justify-center"><p className="text-[10px] opacity-15 text-center">Évaluez un agent pour<br/>voir le radar</p></div>}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <Sec title="Inventaire des Agents IA" right={<button onClick={onScan} disabled={scanning} className="text-[8px] tracking-[0.15em] uppercase px-3 py-1 border border-[#D4A017]/15 text-[#D4A017]/40 hover:text-[#D4A017]/80 hover:border-[#D4A017]/30 transition-all flex items-center gap-1.5 disabled:opacity-30">{scanning?<Loader2 size={10} className="animate-spin"/>:<Radio size={10}/>}{scanning?"Scan...":"Scanner Entra ID"}</button>}>
          <div className="divide-y divide-white/[0.02]">
            {d.agents.map(a=>{const rc=RISK_COLORS[a.eu_risk_level]||GOLD;return(
              <div key={a.id} onClick={()=>onAgent(a.id)} className="px-6 py-4 flex items-center justify-between hover:bg-white/[0.015] transition-all cursor-pointer group">
                <div className="flex items-center gap-4">
                  <div className="w-10 h-10 border flex items-center justify-center relative" style={{borderColor:`${rc}20`}}><span className="text-sm" style={{color:`${rc}90`,fontFamily:"'Cormorant Garamond',serif"}}>{a.name.charAt(0)}</span>{a.has_assessment&&<div className="absolute -top-1 -right-1 w-2.5 h-2.5 rounded-full bg-emerald-500 border-2" style={{borderColor:OBSIDIAN}}/>}</div>
                  <div><p className="text-[13px] opacity-70 group-hover:opacity-90 transition-opacity">{a.name}</p><p className="text-[10px] opacity-20 mt-0.5">{a.vendor} · {a.user_count} utilisateurs{a.source==="entra_id"?" · Entra ID":""}</p></div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-[7px] tracking-[0.15em] uppercase px-2 py-0.5 border" style={{borderColor:`${rc}20`,color:`${rc}90`,background:`${rc}06`}}>{RISK_LABELS[a.eu_risk_level]||a.eu_risk_level}</span>
                  {a.has_assessment?<CheckCircle size={12} className="text-emerald-500/60"/>:<span className="text-[8px] opacity-20">Évaluer →</span>}
                  <ChevronRight size={12} className="opacity-0 group-hover:opacity-20 transition-opacity"/>
                </div>
              </div>
            );})}
          </div>
        </Sec>
        <Sec title="Top Risques Financiers">
          <div className="divide-y divide-white/[0.02]">
            {(d.top_risks||[]).length>0 ? d.top_risks.slice(0,6).map((r,i)=>(
              <div key={i} className="px-6 py-4 hover:bg-white/[0.02]"><div className="flex items-start justify-between"><div className="flex items-start gap-3"><span className="text-[10px] font-mono opacity-15">{String(i+1).padStart(2,"0")}</span><div><p className="text-sm opacity-70">{r.requirement_title}</p><p className="text-[10px] opacity-25 mt-0.5">{r.incident_label} · {r.probability_pct}%/an</p></div></div><span className="text-sm" style={{color:GOLD,fontFamily:"'Cormorant Garamond',serif"}}>{r.exposure_mid_formatted}</span></div></div>
            )) : <div className="px-6 py-12 text-center"><p className="text-[10px] opacity-15">Évaluez un agent pour voir les risques</p></div>}
          </div>
        </Sec>
      </div>

      <div className="border border-[#D4A017]/[0.08] bg-gradient-to-r from-[#D4A017]/[0.015] to-transparent p-6 flex items-center justify-between">
        <div className="flex items-center gap-5"><div className="w-10 h-10 border border-[#D4A017]/20 flex items-center justify-center"><AlertTriangle size={16} className="text-[#D4A017]/60"/></div><div><p className="text-sm opacity-70">EU AI Act — Obligations systèmes IA à haut risque</p><p className="text-[10px] opacity-25 mt-0.5">Entrée en vigueur le 2 août 2026 · Amendes jusqu'à {d.financial.max_ai_act_fine_formatted||"35.0M €"}</p></div></div>
        <div className="text-right"><span className="text-5xl" style={{color:GOLD,fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}><AnimN value={days}/></span><p className="text-[9px] tracking-[0.3em] uppercase opacity-20 mt-1">jours</p></div>
      </div>
    </div>
  );
}

// ═══════════════ QUESTIONNAIRE ═══════════════

function Quest({ agentId, agentName, onBack, onDone }) {
  const [owasp, setOwasp] = useState(null);
  const [euai, setEuai] = useState(null);
  const [ans, setAns] = useState({});
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const [sec, setSec] = useState(0);

  useEffect(() => { Promise.all([apiFetch("/frameworks/owasp").catch(()=>null), apiFetch("/frameworks/euai").catch(()=>null)]).then(([o,e])=>{setOwasp(o);setEuai(e);}); }, []);

  const sections = [];
  if (owasp) owasp.categories.forEach(c => sections.push({ id: c.id, title: c.title, desc: c.description, fw: "OWASP", reqs: c.sub_requirements }));
  if (euai) euai.obligations.forEach(o => sections.push({ id: o.id, title: `${o.article} — ${o.title}`, desc: o.description, fw: "EU AI Act", reqs: o.sub_requirements }));

  const total = sections.reduce((s,x)=>s+x.reqs.length,0);
  const done = Object.keys(ans).length;
  const pct = total > 0 ? Math.round((done/total)*100) : 0;
  const cur = sections[sec];

  const submit = async () => {
    setBusy(true); setErr(null);
    try { const r = await apiFetch(`/assessments/${agentId}`,{method:"POST",body:{answers:ans}}); onDone(r); }
    catch(e) { setErr(e.message); setBusy(false); }
  };

  if (!owasp||!euai) return <div className="flex items-center justify-center py-20"><Loader2 size={24} className="animate-spin text-[#D4A017]/40"/><span className="ml-3 text-[10px] tracking-[0.2em] uppercase opacity-20">Chargement du référentiel...</span></div>;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button onClick={onBack} className="w-8 h-8 border border-white/10 flex items-center justify-center hover:border-[#D4A017]/30 transition-colors"><ArrowLeft size={14} className="opacity-40"/></button>
          <div><h2 className="text-2xl opacity-70" style={{fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}>Évaluation — {agentName}</h2><p className="text-[10px] tracking-[0.2em] uppercase opacity-15 mt-1">{total} questions · {done} réponses · {pct}%</p></div>
        </div>
        <button onClick={submit} disabled={busy||done===0} className="flex items-center gap-2 px-5 py-2 border transition-all disabled:opacity-20" style={{borderColor:`${GOLD}30`,color:GOLD,background:`${GOLD}08`}}>{busy?<Loader2 size={14} className="animate-spin"/>:<Send size={14}/>}<span className="text-[10px] tracking-[0.15em] uppercase">{busy?"Calcul...":"Soumettre"}</span></button>
      </div>

      <div><div className="flex items-center justify-between mb-2"><span className="text-[9px] tracking-[0.2em] uppercase opacity-20">Progression</span><span className="text-xs font-mono" style={{color:GOLD}}>{pct}%</span></div><div className="w-full h-[3px] bg-white/[0.04]"><div className="h-full transition-all duration-500" style={{width:`${pct}%`,background:GOLD}}/></div></div>

      <div className="flex gap-1 overflow-x-auto pb-2">
        {sections.map((s,i)=>{const sd=s.reqs.filter(r=>ans[r.id]!==undefined).length;const ok=sd===s.reqs.length;return(
          <button key={s.id} onClick={()=>setSec(i)} className={`flex-shrink-0 px-3 py-1.5 border text-[8px] tracking-[0.1em] uppercase transition-all ${sec===i?"border-[#D4A017]/30 text-[#D4A017]/80 bg-[#D4A017]/[0.05]":"border-white/[0.04] opacity-30 hover:opacity-50"}`}>{s.id.replace("EUAI-","")}{ok?" ✓":sd>0?` ${sd}/${s.reqs.length}`:""}</button>
        );})}
      </div>

      {cur && (
        <Sec title={`${cur.fw} — ${cur.id}`} sub={cur.title}>
          <div className="px-6 py-4 border-b border-white/[0.03]"><p className="text-[11px] opacity-40 leading-relaxed">{cur.desc}</p></div>
          <div className="divide-y divide-white/[0.02]">
            {cur.reqs.map(req=>(
              <div key={req.id} className="px-6 py-5">
                <div className="flex items-start gap-3 mb-4"><span className="text-[9px] font-mono opacity-15 mt-1 flex-shrink-0">{req.id}</span><div><p className="text-[13px] opacity-70 leading-relaxed">{req.question}</p><p className="text-[10px] opacity-25 mt-2 leading-relaxed">{req.guidance}</p></div></div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2 ml-8">
                  {Object.entries(req.maturity_levels).map(([lv,desc])=>{const n=parseInt(lv);const sel=ans[req.id]===n;const c=MAT_C[n];return(
                    <button key={lv} onClick={()=>setAns(p=>({...p,[req.id]:n}))} className="text-left p-3 border transition-all hover:bg-white/[0.02]" style={{borderColor:sel?`${c}50`:"rgba(255,255,255,0.04)",background:sel?`${c}08`:"transparent"}}>
                      <div className="flex items-center gap-2 mb-1.5"><div className="w-5 h-5 rounded-full border flex items-center justify-center" style={{borderColor:sel?c:"rgba(255,255,255,0.1)",background:sel?`${c}20`:"transparent"}}><span className="text-[9px] font-mono" style={{color:sel?c:"rgba(255,255,255,0.3)"}}>{n}</span></div><span className="text-[9px] tracking-[0.1em] uppercase" style={{color:sel?c:"rgba(255,255,255,0.25)"}}>{["Non implémenté","Initial","Défini","Géré"][n]}</span></div>
                      <p className="text-[10px] opacity-30 leading-relaxed">{desc}</p>
                    </button>
                  );})}
                </div>
              </div>
            ))}
          </div>
        </Sec>
      )}

      <div className="flex items-center justify-between">
        <button onClick={()=>setSec(Math.max(0,sec-1))} disabled={sec===0} className="text-[9px] tracking-[0.15em] uppercase opacity-20 hover:opacity-50 disabled:opacity-5 transition-opacity">← Précédent</button>
        {sec<sections.length-1?<button onClick={()=>setSec(sec+1)} className="text-[9px] tracking-[0.15em] uppercase opacity-20 hover:opacity-50 transition-opacity">Suivant →</button>:
        <button onClick={submit} disabled={busy||done===0} className="flex items-center gap-2 px-5 py-2 border disabled:opacity-20" style={{borderColor:`${GOLD}30`,color:GOLD}}><Send size={12}/><span className="text-[10px] tracking-[0.15em] uppercase">Soumettre</span></button>}
      </div>
      {err&&<div className="border border-red-500/20 bg-red-500/[0.05] p-4 text-[11px] text-red-400">{err}</div>}
    </div>
  );
}

// ═══════════════ RESULTS ═══════════════

function Results({ data, onBack }) {
  const {scoring:sc,financial:fi,agent:ag} = data;
  const s = sc.scores;
  const ow = sc.category_scores.filter(c=>c.framework==="owasp");
  const eu = sc.category_scores.filter(c=>c.framework==="eu_ai_act");
  const pc = {critical:"#EF4444",high:"#F59E0B",medium:"#0EA5E9",low:"#10B981"};

  return (
    <div className="space-y-10">
      <div className="flex items-center gap-6">
        <button onClick={onBack} className="w-8 h-8 border border-white/10 flex items-center justify-center hover:border-[#D4A017]/30 transition-colors"><ArrowLeft size={14} className="opacity-40"/></button>
        <Pulse score={s.overall} grade={s.grade} size={160}/>
        <div>
          <h2 className="text-3xl opacity-70" style={{fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}>{ag.name}</h2>
          <p className="text-[10px] tracking-[0.2em] uppercase opacity-15 mt-2">OWASP {s.owasp}% · EU AI Act {s.eu_ai_act}% · {sc.summary.total_gaps} gaps · {sc.summary.critical_gaps} critiques</p>
          <p className="text-[10px] opacity-15 mt-1">Exposition: {fi.exposure.mid_formatted} · Quick wins: {fi.quick_wins_formatted}</p>
        </div>
      </div>

      <Sec title="OWASP Agentic Top 10">
        <div className="divide-y divide-white/[0.02]">
          {ow.map(cat=>{const c=cat.score>=60?"#10B981":cat.score>=30?"#D4A017":"#EF4444";return(
            <div key={cat.id} className="px-6 py-4 flex items-center gap-5"><span className="text-[9px] font-mono opacity-15 w-12">{cat.id}</span><div className="flex-1"><div className="flex items-center justify-between mb-2"><span className="text-[12px] opacity-50">{cat.title}</span><div className="flex items-center gap-3">{cat.gaps>0&&<span className="text-[8px] px-1.5 py-0.5 border" style={{borderColor:"#EF444425",color:"#EF4444"}}>{cat.gaps} gaps</span>}<span className="text-sm" style={{color:c,fontFamily:"'Cormorant Garamond',serif"}}>{cat.score.toFixed(1)}%</span></div></div><div className="w-full h-[2px] bg-white/[0.03]"><div className="h-full transition-all duration-[2s]" style={{width:`${cat.score}%`,background:`linear-gradient(90deg,${c}50,${c})`}}/></div></div></div>
          );})}
        </div>
      </Sec>

      <Sec title="EU AI Act — Conformité">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-[1px]">
          {eu.map(cat=>{const c=cat.score>=80?"#10B981":cat.score>=40?"#D4A017":"#EF4444";const l=cat.score>=80?"CONFORME":cat.score>=40?"PARTIEL":"NON CONFORME";const p=cat.title.split(" — ");return(
            <div key={cat.id} className="p-4 bg-white/[0.005] hover:bg-white/[0.02] transition-all"><p className="text-[9px] tracking-[0.1em] uppercase opacity-20 mb-1">{p[0]}</p><p className="text-[11px] opacity-40 mb-3">{p[1]}</p><p className="text-xl" style={{color:c,fontFamily:"'Cormorant Garamond',serif",fontWeight:300}}>{cat.score.toFixed(0)}%</p><div className="mt-2 w-full h-[2px] bg-white/[0.03]"><div className="h-full transition-all duration-[2s]" style={{width:`${cat.score}%`,background:c}}/></div><span className="text-[7px] tracking-[0.15em] uppercase mt-2 block" style={{color:c}}>{l}</span></div>
          );})}
        </div>
      </Sec>

      <Sec title="Gaps — Plan de Remédiation" sub={`${sc.summary.remediation_plan.immediate} immédiats · ${sc.summary.remediation_plan.short_term} court terme`}>
        <div className="divide-y divide-white/[0.02]">
          {sc.gaps.slice(0,12).map((g,i)=>(
            <div key={i} className="px-6 py-4 flex items-center gap-4 hover:bg-white/[0.01]"><div className="w-2 h-2 rounded-full flex-shrink-0" style={{background:pc[g.priority],boxShadow:`0 0 8px ${pc[g.priority]}40`}}/><div className="flex-1"><p className="text-[12px] opacity-60">{g.title}</p><p className="text-[10px] opacity-15 mt-0.5">{g.category} · {g.priority.toUpperCase()}</p></div><span className="text-[8px] tracking-[0.1em] uppercase opacity-15 border border-white/[0.04] px-2 py-0.5">{g.effort_label}</span></div>
          ))}
        </div>
      </Sec>

      <Sec title="Top Risques Financiers">
        <div className="divide-y divide-white/[0.02]">
          {fi.top_risks.slice(0,5).map((r,i)=>(
            <div key={i} className="px-6 py-4 flex items-start justify-between hover:bg-white/[0.02]"><div className="flex items-start gap-3"><span className="text-[10px] font-mono opacity-15">{String(i+1).padStart(2,"0")}</span><div><p className="text-sm opacity-70">{r.requirement_title}</p><p className="text-[10px] opacity-25 mt-0.5">{r.incident_label} · {r.probability_pct}%/an</p></div></div><span className="text-sm" style={{color:GOLD,fontFamily:"'Cormorant Garamond',serif"}}>{r.exposure_mid_formatted}</span></div>
          ))}
        </div>
      </Sec>
    </div>
  );
}

// ═══════════════ APP ═══════════════

export default function App() {
  const [pg, setPg] = useState("dash");
  const [dash, setDash] = useState(MOCK_DASH);
  const [selAgent, setSelAgent] = useState(null);
  const [result, setResult] = useState(null);
  const [scanning, setScanning] = useState(false);
  const [conn, setConn] = useState(false);

  const load = async () => { try { const d = await apiFetch("/dashboard"); if(d.summary){setDash(d);setConn(true);} } catch{setConn(false);} };
  useEffect(() => { load(); }, []);

  const goAgent = async (id) => {
    const a = dash.agents.find(x=>x.id===id); if(!a) return;
    if (a.has_assessment) { try { const r = await apiFetch(`/assessments/${id}`); setResult(r); setPg("results"); return; } catch{} }
    setSelAgent({id,name:a.name}); setPg("quest");
  };
  const onDone = (r) => { setResult(r); setPg("results"); load(); };
  const goBack = () => { setPg("dash"); setSelAgent(null); setResult(null); load(); };
  const scan = async () => { setScanning(true); try{await apiFetch("/inventory/scan-entra",{method:"POST",body:{demo_mode:true}});await load();}catch{}; setScanning(false); };

  return (
    <div className="min-h-screen text-white/85 relative" style={{background:OBSIDIAN}}>
      <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@300;400;500;600;700&family=DM+Sans:wght@300;400;500;600&family=JetBrains+Mono:wght@300;400;500&display=swap" rel="stylesheet"/>
      <OracleBg/>
      <div className="fixed inset-0 pointer-events-none" style={{background:"radial-gradient(ellipse at 15% 0%,rgba(212,160,23,0.025) 0%,transparent 55%)",zIndex:1}}/>

      <nav className="relative z-10 border-b border-[#D4A017]/[0.06]" style={{background:"rgba(6,8,13,0.9)",backdropFilter:"blur(30px)"}}>
        <div className="max-w-[1440px] mx-auto px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4 cursor-pointer" onClick={goBack}><Mk/><Logo/></div>
          <div className="flex items-center gap-4">
            {pg!=="dash"&&<button onClick={goBack} className="text-[10px] tracking-[0.2em] uppercase opacity-25 hover:opacity-50 transition-opacity">← Tableau de bord</button>}
            <div className="flex items-center gap-2"><div className="w-1.5 h-1.5 rounded-full" style={{background:conn?"#10B981":"#EF4444",animation:"gp 2s ease-in-out infinite"}}/><span className="text-[9px] tracking-[0.1em] uppercase opacity-20">{conn?"Connecté":"Démo"}</span></div>
          </div>
        </div>
      </nav>

      <main className="relative z-10 max-w-[1440px] mx-auto px-8 py-10" style={{fontFamily:"'DM Sans',sans-serif"}}>
        {pg==="dash"&&<Dashboard data={dash} onAgent={goAgent} onScan={scan} scanning={scanning}/>}
        {pg==="quest"&&selAgent&&<Quest agentId={selAgent.id} agentName={selAgent.name} onBack={goBack} onDone={onDone}/>}
        {pg==="results"&&result&&<Results data={result} onBack={goBack}/>}
      </main>

      <footer className="relative z-10 border-t border-[#D4A017]/[0.03] mt-20"><div className="max-w-[1440px] mx-auto px-8 py-6 flex items-center justify-between"><div className="flex items-center gap-3 opacity-10"><Mk s={14}/><span className="text-[8px] tracking-[0.2em] uppercase">SESHΛT v1.0.0</span></div><p className="text-[8px] tracking-[0.15em] uppercase" style={{opacity:0.08}}>OWASP Agentic Top 10 (2026) · EU AI Act · Open Source</p></div></footer>
    </div>
  );
}
