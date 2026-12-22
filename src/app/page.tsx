"use client";

import { useMemo, useState } from "react";
import { Activity, Bell, BookOpen, BriefcaseBusiness, ChartNoAxesCombined, FlaskConical, LayoutDashboard, LockKeyhole, Menu, Search, Settings2, ShieldCheck, Sparkles, Wallet, Watch } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type Environment = "LIVE" | "DEMO";
type PageKey = "Overview" | "Portfolio" | "Markets" | "Watchlist" | "Research" | "Trading journal" | "Risk centre" | "Settings";

const nav = [
  { group: "WEALTH", items: [{ label: "Overview" as PageKey, icon: LayoutDashboard }, { label: "Portfolio" as PageKey, icon: BriefcaseBusiness }, { label: "Markets" as PageKey, icon: ChartNoAxesCombined }, { label: "Watchlist" as PageKey, icon: Watch }] },
  { group: "INTELLIGENCE", items: [{ label: "Research" as PageKey, icon: Sparkles }, { label: "Trading journal" as PageKey, icon: BookOpen }, { label: "Risk centre" as PageKey, icon: ShieldCheck }] },
  { group: "SYSTEM", items: [{ label: "Settings" as PageKey, icon: Settings2 }] }
];
const sampleHistory = [{ date: "Jul", value: 100000 }, { date: "Aug", value: 101200 }, { date: "Sep", value: 100700 }, { date: "Oct", value: 103400 }, { date: "Nov", value: 104100 }, { date: "Dec", value: 106250 }];
const sampleHoldings = [
  { name: "Apple Inc.", ticker: "AAPL", value: "CHF 28,420", weight: 26.7, change: "+2.41%", positive: true },
  { name: "Microsoft", ticker: "MSFT", value: "CHF 22,180", weight: 20.9, change: "+1.18%", positive: true },
  { name: "NVIDIA", ticker: "NVDA", value: "CHF 18,760", weight: 17.7, change: "−0.83%", positive: false },
  { name: "ASML", ticker: "ASML", value: "CHF 15,340", weight: 14.4, change: "+0.62%", positive: true },
  { name: "Amazon", ticker: "AMZN", value: "CHF 12,950", weight: 12.2, change: "+1.37%", positive: true }
];
const watchlist = [{ ticker: "GOOGL", name: "Alphabet Inc." }, { ticker: "TSLA", name: "Tesla, Inc." }, { ticker: "COST", name: "Costco Wholesale" }, { ticker: "LLY", name: "Eli Lilly" }];

function Metric({ title, value, note, trend, icon: Icon }: { title: string; value: string; note: string; trend?: "up" | "down"; icon: typeof Wallet }) {
  return <div className="card"><div className="metric-top"><span>{title}</span><Icon size={15}/></div><div className="metric-value">{value}</div><div className={trend === "up" ? "metric-foot positive" : trend === "down" ? "metric-foot negative" : "metric-foot neutral"}>{note}</div></div>;
}

export default function Home() {
  const [environment, setEnvironment] = useState<Environment>("LIVE");
  const [page, setPage] = useState<PageKey>("Overview");
  const [period, setPeriod] = useState("6M");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [filter, setFilter] = useState("");
  const [notice, setNotice] = useState(true);
  const account = useMemo(() => environment === "LIVE" ? { currency: "CHF", status: "NOT CONNECTED" } : { currency: "EUR", status: "NOT CONNECTED" }, [environment]);
  const activeNav = nav.flatMap(group => group.items);
  const isOverview = page === "Overview";
  const setView = (newPage: PageKey) => { setPage(newPage); setMobileOpen(false); };

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">I</div><div><div className="brand-name">INVESTMENT OS</div><div className="brand-sub">PERSONAL CAPITAL SYSTEM</div></div></div>
      {nav.map(group => <div className="nav-group" key={group.group}><div className="workspace-label">{group.group}</div>{group.items.map(item => <button key={item.label} className={page === item.label ? "nav-item active" : "nav-item"} onClick={() => setView(item.label)}><item.icon size={16}/>{item.label}</button>)}</div>)}
      <div className="side-bottom"><div className="connection-card"><div className="connection-title">Broker connection <LockKeyhole size={13}/></div><div className="connection-state">◉ {account.status}</div></div><div className="user-row"><div className="avatar">RS</div><div><div className="user-name">Personal workspace</div><div className="user-role">Owner access</div></div></div></div>
    </aside>
    <main className="main">
      <header className="topbar">
        <div className="top-left"><button className="mobile-menu" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle menu"><Menu size={18}/></button><div className="breadcrumb">Workspace <span>/</span> {page}</div></div>
        <div className="top-actions"><div className="env-switch"><button className={environment === "LIVE" ? "env-btn selected live" : "env-btn"} onClick={() => { setEnvironment("LIVE"); setPage("Overview"); }}>LIVE</button><button className={environment === "DEMO" ? "env-btn selected demo" : "env-btn"} onClick={() => { setEnvironment("DEMO"); setPage("Overview"); }}>DEMO</button></div><div className="readonly-pill"><ShieldCheck size={11}/> READ ONLY</div><button className="icon-btn" aria-label="Notifications"><Bell size={16}/></button></div>
      </header>
      {mobileOpen && <div className="mobile-nav">{activeNav.map(item => <button key={item.label} className="nav-item" onClick={() => setView(item.label)}>{item.label}</button>)}</div>}
      <div className="content">
        <div className="page-heading"><div><div className="eyebrow">{environment === "LIVE" ? "LIVE CAPITAL" : "DEMO LAB"} / {page.toUpperCase()}</div><h1>{isOverview ? (environment === "LIVE" ? "Your wealth, in focus." : "Your simulation desk.") : page}</h1><div className="subtitle">{isOverview ? (environment === "LIVE" ? "A clear view of your investments and long-term trajectory." : "Test ideas without touching your real portfolio.") : "A dedicated workspace inside Investment OS."}</div></div><div className="date-label">REPORTING CURRENCY · {account.currency}</div></div>
        {notice && <div className="status-banner"><LockKeyhole size={14}/><span><strong>Illustrative preview — broker not connected.</strong> Figures below are sample data and do not represent your account.</span><button onClick={() => setNotice(false)} aria-label="Dismiss notice">×</button></div>}
        {isOverview && <>
          <div className="grid metric-grid">
            {environment === "LIVE" ? <>
              <Metric title="Total portfolio value" value="CHF 106,250" note="Illustrative only · not broker data" icon={Wallet}/>
              <Metric title="Today's change" value="+ CHF 842.60" note="+0.80% · sample only" trend="up" icon={Activity}/>
              <Metric title="Total unrealised P/L" value="+ CHF 6,250" note="Illustrative · not broker data" trend="up" icon={ChartNoAxesCombined}/>
              <Metric title="Invested capital" value="CHF 100,000" note="Sample baseline" icon={BriefcaseBusiness}/>
            </> : <>
              <Metric title="Demo account value" value="EUR 0.00" note="No demo account linked" icon={Wallet}/>
              <Metric title="Open positions" value="0" note="No positions returned" icon={BriefcaseBusiness}/>
              <Metric title="Today's P/L" value="—" note="Waiting for demo connection" icon={Activity}/>
              <Metric title="Available cash" value="—" note="Waiting for demo connection" icon={ChartNoAxesCombined}/>
            </>}
          </div>
          <div className="grid content-grid">
            <section className="card"><div className="card-heading"><div><div className="card-title">Portfolio performance</div><div className="card-note">Illustrative trajectory · replace with verified broker history</div></div><div className="periods">{["1M","3M","6M","1Y","ALL"].map(p => <button key={p} onClick={() => setPeriod(p)} className={period === p ? "period-btn active" : "period-btn"}>{p}</button>)}</div></div><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><AreaChart data={sampleHistory}><defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#69d6a0" stopOpacity={.22}/><stop offset="100%" stopColor="#69d6a0" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#202c38" vertical={false}/><XAxis dataKey="date" tick={{ fill: "#778693", fontSize: 10 }} axisLine={false} tickLine={false}/><YAxis tick={{ fill: "#778693", fontSize: 9 }} axisLine={false} tickLine={false} width={36}/><Tooltip contentStyle={{ background: "#111b24", border: "1px solid #2a3946", borderRadius: 7, fontSize: 11 }}/><Area type="monotone" dataKey="value" stroke="#69d6a0" strokeWidth={2} fill="url(#fill)"/></AreaChart></ResponsiveContainer></div></section>
            <section className="card"><div className="card-heading"><div><div className="card-title">Asset allocation</div><div className="card-note">Sample portfolio composition</div></div><button className="secondary-btn" onClick={() => setView("Portfolio")}>Details</button></div>{[["Equities",82,"#69d6a0"],["ETFs",10,"#7ba9e8"],["Cash",8,"#d9b879"]].map(([label,value,color]) => <div className="alloc-row" key={String(label)}><div className="alloc-head"><span className="alloc-label"><span className="dot" style={{ background: String(color) }}/>{label}</span><span>{value}%</span></div><div className="alloc-track"><div className="alloc-fill" style={{ width: String(value) + "%", background: String(color) }}/></div></div>)}</section>
          </div>
          <section className="card section-row"><div className="card-heading"><div><div className="card-title">Top holdings</div><div className="card-note">Illustrative positions only — not sourced from Trading 212</div></div><button className="secondary-btn" onClick={() => setView("Portfolio")}>View portfolio</button></div><div className="table-scroll"><table className="holdings-table"><thead><tr><th>Asset</th><th>Market value</th><th>Weight</th><th>Day change</th></tr></thead><tbody>{sampleHoldings.map(h => <tr key={h.ticker}><td><div className="asset-name">{h.name}</div><div className="asset-ticker">{h.ticker}</div></td><td>{h.value}</td><td>{h.weight}%</td><td className={h.positive ? "positive" : "negative"}>{h.change}</td></tr>)}</tbody></table></div></section>
        </>}
        {page === "Portfolio" && <section className="card section-content"><div className="card-heading"><div><div className="card-title">Positions & holdings</div><div className="card-note">{environment} account · {account.currency} reporting view</div></div><span className="neutral">Broker not connected</span></div><div className="empty-state">Verified holdings will appear here after the read-only Trading 212 connection is configured.</div></section>}
        {page === "Markets" && <section className="card section-content"><div className="card-title">Market monitor</div><div className="card-note">No market feed connected. Prices will not be fabricated.</div><div className="empty-state"><ChartNoAxesCombined size={25}/><br/>Market data provider not configured. Quotes will include source and timestamp once enabled.</div></section>}
        {page === "Watchlist" && <section className="card section-content"><div className="card-heading"><div><div className="card-title">Your watchlist</div><div className="card-note">Symbols ready for market-data integration</div></div><Search size={16}/></div>{watchlist.filter(w => (w.ticker + w.name).toLowerCase().includes(filter.toLowerCase())).map(w => <div className="watch-row" key={w.ticker}><div><div className="watch-symbol">{w.ticker}</div><div className="watch-company">{w.name}</div></div><div className="watch-company">Awaiting market feed</div></div>)}<input value={filter} onChange={e => setFilter(e.target.value)} placeholder="Filter watchlist…" className="filter-input"/></section>}
        {page === "Research" && <section className="card section-content"><div className="card-heading"><div><div className="card-title">AI research desk</div><div className="card-note">Evidence-first research workspace</div></div><Sparkles size={17}/></div><div className="empty-state">Research is not configured yet. Future analysis will display source links, publication timestamps, assumptions and confidence. It will never place orders.</div></section>}
        {page === "Trading journal" && <section className="card section-content"><div className="card-title">Trading journal</div><div className="card-note">Keep a record of thesis, entry, exit and lessons learned.</div><div className="empty-state">Journal storage will be enabled after authentication and database setup.</div></section>}
        {page === "Risk centre" && <section className="card section-content"><div className="card-title">Risk centre</div><div className="card-note">Exposure, concentration, drawdown and currency risk.</div><div className="empty-state">Risk metrics require verified portfolio positions and historical valuations.</div></section>}
        {page === "Settings" && <section className="card section-content"><div className="card-title">System settings</div><div className="card-note">Environment isolation and account integrations.</div><div className="settings-row"><span>Current workspace</span><strong>{environment}</strong></div><div className="settings-row"><span>Trading permissions</span><strong className="positive">Read-only · orders disabled</strong></div><div className="settings-row"><span>Live broker connection</span><strong className="neutral">Not configured</strong></div><div className="settings-row"><span>Demo broker connection</span><strong className="neutral">Not configured</strong></div></section>}
        <footer className="footer"><span>INVESTMENT OS · PRIVATE CAPITAL WORKSPACE</span><span><ShieldCheck size={12}/> READ-ONLY MODE · NO ORDER EXECUTION</span></footer>
      </div>
    </main>
  </div>;
}
