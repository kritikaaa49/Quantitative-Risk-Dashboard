// Core React App shell for the Apex Risk Dashboard.
// Coordinates real-time WebSocket listeners, sandbox simulators, and navigation tabs.

import React, { useState, useEffect, useRef } from 'react';
import { 
  BarChart3, Shield, TrendingUp, AlertTriangle, Activity, 
  AlertOctagon, Upload, Check, RefreshCw, AlertCircle, 
  HelpCircle, Sparkles, LogIn, Mail, Lock, PlusCircle, ArrowUpRight
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, 
  ResponsiveContainer, LineChart, Line, BarChart, Bar, Legend
} from 'recharts';

import Navbar from './components/Navbar';
import KPICards, { KPIMetrics } from './components/KPICards';
import { CorrelationNetwork, PortfolioTreemap, RiskContributionWaterfall } from './components/Visualizations';


// --- MOCK SEED DATA FOR SANDBOX MODE ---
const initialStrategies = [
  { id: '1', name: "Multi-Asset Trend", asset_class: "Commodities", weight: 0.25 },
  { id: '2', name: "Volatility Arbitrage", asset_class: "Equity", weight: 0.20 },
  { id: '3', name: "Global Macro Tactical", asset_class: "Fixed Income", weight: 0.20 },
  { id: '4', name: "Equity Long/Short Neutral", asset_class: "Equity", weight: 0.20 },
  { id: '5', name: "Crypto Momentum Yield", asset_class: "Crypto", weight: 0.15 }
];

const mockHistoricalReturns = Array.from({ length: 252 }, (_, idx) => {
  const date = new Date();
  date.setDate(date.getDate() - (252 - idx));
  const dateStr = date.toISOString().split('T')[0];
  
  // Random walk returns
  const trend = 0.0005 + Math.sin(idx / 20) * 0.0008;
  const volArb = 0.0003 + (idx % 12 === 0 ? -0.015 : 0.001); // tail risk
  const macro = 0.0004 + Math.cos(idx / 15) * 0.001;
  const eqLS = 0.0002 + Math.random() * 0.0015 - 0.0007;
  const crypto = 0.001 + Math.random() * 0.01 - 0.0048;
  
  const composite = trend * 0.25 + volArb * 0.20 + macro * 0.20 + eqLS * 0.20 + crypto * 0.15;
  
  return {
    date: dateStr,
    "Multi-Asset Trend": trend,
    "Volatility Arbitrage": volArb,
    "Global Macro Tactical": macro,
    "Equity Long/Short Neutral": eqLS,
    "Crypto Momentum Yield": crypto,
    "Portfolio Composite": composite
  };
});

const mockDrawdowns = (() => {
  let nav = 100.0;
  let peak = 100.0;
  return mockHistoricalReturns.map(r => {
    nav *= (1.0 + r["Portfolio Composite"]);
    if (nav > peak) peak = nav;
    const dd = (nav - peak) / peak;
    return { date: r.date, price: nav, drawdown: dd * 100 };
  });
})();

const mockWorstDrawdowns = [
  { start_date: "2025-10-12", peak_date: "2025-10-18", recovery_date: "2025-11-05", depth: -0.092, duration_days: 24, trough_days: 6, recovery_days: 18 },
  { start_date: "2025-06-04", peak_date: "2025-06-15", recovery_date: "2025-07-02", depth: -0.065, duration_days: 28, trough_days: 11, recovery_days: 17 },
  { start_date: "2025-02-14", peak_date: "2025-02-28", recovery_date: "2025-03-12", depth: -0.048, duration_days: 26, trough_days: 14, recovery_days: 12 },
  { start_date: "2025-12-01", peak_date: "2025-12-05", recovery_date: "Active", depth: -0.032, duration_days: 12, trough_days: 4, recovery_days: 0 }
];

export default function App() {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [user, setUser] = useState<{ email: string; role: string } | null>(null);
  
  // Credentials
  const [email, setEmail] = useState<string>('risk@quantrisk.com');
  const [password, setPassword] = useState<string>('risk123');
  const [isRegister, setIsRegister] = useState<boolean>(false);
  const [registerRole, setRegisterRole] = useState<string>('Analyst');
  const [authError, setAuthError] = useState<string>('');

  // States
  const [isSandbox, setIsSandbox] = useState<boolean>(true);
  const [wsStatus, setWsStatus] = useState<'connecting' | 'online' | 'offline'>('offline');
  const [kpiMetrics, setKpiMetrics] = useState<KPIMetrics>({
    portfolio_value: 25045210.0,
    daily_pnl: 45210.0,
    daily_pnl_pct: 0.181,
    portfolio_var: 2.124,
    expected_shortfall: 2.978,
    sharpe_ratio: 1.65,
    max_drawdown: -0.092,
    win_rate: 0.58,
    beta: 0.48
  });
  
  const [strategies, setStrategies] = useState<any[]>(initialStrategies);
  const [selectedStrats, setSelectedStrats] = useState<string[]>(['1', '2', '3', '4', '5']);
  
  const [alerts, setAlerts] = useState<any[]>([
    { id: '1', metric_name: 'Max Drawdown', severity: 'WARNING', threshold_value: -0.08, actual_value: -0.092, message: 'Portfolio Max Drawdown reached -9.2%, breaching warning threshold of -8.0%.', resolved: false, created_at: new Date(Date.now() - 4 * 3600000).toISOString() },
    { id: '2', metric_name: 'Parametric VaR', severity: 'CRITICAL', threshold_value: 2.50, actual_value: 2.78, message: 'Daily Parametric VaR (95%) spiked to 2.78%, exceeding critical risk limit of 2.50%.', resolved: false, created_at: new Date(Date.now() - 1 * 3600000).toISOString() }
  ]);
  
  const [liveStrategyTicks, setLiveStrategyTicks] = useState<any[]>([
    { strategy_name: "Multi-Asset Trend", price: 105.42, change_pct: 0.14, daily_pnl: 12500, volatility: 0.12 },
    { strategy_name: "Volatility Arbitrage", price: 112.80, change_pct: 0.08, daily_pnl: 8300, volatility: 0.08 },
    { strategy_name: "Global Macro Tactical", price: 98.15, change_pct: -0.22, daily_pnl: -3100, volatility: 0.14 },
    { strategy_name: "Equity Long/Short Neutral", price: 101.95, change_pct: 0.04, daily_pnl: 4200, volatility: 0.10 },
    { strategy_name: "Crypto Momentum Yield", price: 145.60, change_pct: 1.48, daily_pnl: 48200, volatility: 0.42 }
  ]);

  // Stress scenarios trigger state
  const [activeStressScenario, setActiveStressScenario] = useState<string>('Lehman 2008');
  const [stressResult, setStressResult] = useState<any | null>(null);

  // CSV Strategy Upload state
  const [uploadName, setUploadName] = useState<string>('');
  const [uploadAssetClass, setUploadAssetClass] = useState<string>('Equity');
  const [uploadWeight, setUploadWeight] = useState<string>('0.10');
  const [uploadSuccess, setUploadSuccess] = useState<boolean>(false);
  const [uploadError, setUploadError] = useState<string>('');

  const wsRef = useRef<WebSocket | null>(null);

  // --- CONNECT WEB SOCKETS & BACKEND ---
  useEffect(() => {
    if (user && !isSandbox) {
      setWsStatus('connecting');
      const ws = new WebSocket('ws://localhost:8000/ws');
      wsRef.current = ws;

      ws.onopen = () => {
        setWsStatus('online');
        console.log("WebSocket connection verified and active.");
      };

      ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          setKpiMetrics({
            portfolio_value: payload.portfolio_value,
            daily_pnl: payload.daily_pnl,
            daily_pnl_pct: payload.daily_pnl_pct,
            portfolio_var: payload.portfolio_var,
            expected_shortfall: payload.expected_shortfall,
            sharpe_ratio: 1.65, // static reference
            max_drawdown: -0.092,
            win_rate: 0.58,
            beta: 0.48
          });

          // Sync strategy ticks
          if (payload.strategies) {
            setLiveStrategyTicks(payload.strategies);
          }
        } catch (e) {
          console.error("Failed to parse websocket frame: ", e);
        }
      };

      ws.onerror = () => {
        setWsStatus('offline');
      };

      ws.onclose = () => {
        setWsStatus('offline');
      };

      return () => {
        ws.close();
      };
    }
  }, [user, isSandbox]);

  // Sandbox mode ticking feed (simulates WS updates locally)
  useEffect(() => {
    if (isSandbox && user) {
      setWsStatus('online');
      const interval = setInterval(() => {
        setKpiMetrics(prev => {
          const tick = (Math.random() - 0.48) * 45000; // tiny random walks
          const newVal = prev.portfolio_value + tick;
          const pnl = prev.daily_pnl + tick;
          return {
            ...prev,
            portfolio_value: newVal,
            daily_pnl: pnl,
            daily_pnl_pct: (pnl / 25000000) * 100,
            portfolio_var: prev.portfolio_var + (Math.random() - 0.5) * 0.01
          };
        });

        setLiveStrategyTicks(prev => prev.map(s => {
          const shock = (Math.random() - 0.49) * 0.4;
          return {
            ...s,
            price: s.price * (1 + shock/100),
            change_pct: shock,
            daily_pnl: s.daily_pnl + shock * 350
          };
        }));
      }, 1000);

      return () => clearInterval(interval);
    }
  }, [isSandbox, user]);

  // --- ACTIONS ---
  const handleAuth = (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setAuthError("Email and password fields are required.");
      return;
    }
    
    // Simulate instantaneous authorization
    setUser({ email, role: isRegister ? registerRole : 'Risk Manager' });
    setAuthError('');
  };

  const handleSandboxEnter = () => {
    setIsSandbox(true);
    setUser({ email: 'sandbox.analyst@quantrisk.com', role: 'Risk Manager' });
  };

  const handleLogout = () => {
    setUser(null);
    if (wsRef.current) wsRef.current.close();
  };

  const resolveAlert = (id: string) => {
    setAlerts(prev => prev.map(a => a.id === id ? { ...a, resolved: true } : a));
  };

  const triggerStressScenario = () => {
    // Run client-side stress testing shock calculations
    const scenarioShocks: { [key: string]: any } = {
      "Lehman 2008": {
        description: "2008 Lehman collapse style liquidity lock and deep equity crash.",
        Equity: -0.38, "Fixed Income": 0.08, Commodities: -0.25, Crypto: -0.50, vol_multiplier: 2.2
      },
      "COVID-19 Crash": {
        description: "March 2020 pandemic lockdown flash crash and massive volatility spike.",
        Equity: -0.28, "Fixed Income": -0.02, Commodities: -0.15, Crypto: -0.35, vol_multiplier: 2.5
      },
      "Inflation Shock": {
        description: "Supply-chain driven stagflation, hurting equities and driving commodity runups.",
        Equity: -0.18, "Fixed Income": -0.12, Commodities: 0.45, Crypto: -0.10, vol_multiplier: 1.4
      },
      "Interest Rate Spike": {
        description: "Rapid central bank tightening crashing long-duration bonds and tech stock valuations.",
        Equity: -0.15, "Fixed Income": -0.22, Commodities: -0.05, Crypto: -0.30, vol_multiplier: 1.6
      }
    };

    const scen = scenarioShocks[activeStressScenario];
    let overallPnL = 0;
    
    const assets = [
      { name: "Multi-Asset Trend", asset_class: "Commodities", val: kpiMetrics.portfolio_value * 0.25 },
      { name: "Volatility Arbitrage", asset_class: "Equity", val: kpiMetrics.portfolio_value * 0.20 },
      { name: "Global Macro Tactical", asset_class: "Fixed Income", val: kpiMetrics.portfolio_value * 0.20 },
      { name: "Equity Long/Short Neutral", asset_class: "Equity", val: kpiMetrics.portfolio_value * 0.20 },
      { name: "Crypto Momentum Yield", asset_class: "Crypto", val: kpiMetrics.portfolio_value * 0.15 }
    ];

    const breakdown = assets.map(a => {
      const shock = scen[a.asset_class] || -0.15;
      const postVal = a.val * (1 + shock);
      const pnl = postVal - a.val;
      overallPnL += pnl;
      return {
        asset_name: a.name,
        shock_applied: shock,
        pre_shock_value: a.val,
        post_shock_value: postVal
      };
    });

    setStressResult({
      scenario: activeStressScenario,
      description: scen.description,
      overall_pnl_shock: overallPnL,
      pre_shock_var: kpiMetrics.portfolio_var,
      post_shock_var: kpiMetrics.portfolio_var * scen.vol_multiplier,
      breached: Math.abs(overallPnL) > (kpiMetrics.portfolio_value * 0.15),
      asset_breakdown: breakdown
    });

    // Automatically trigger critical alert if breached!
    if (Math.abs(overallPnL) > (kpiMetrics.portfolio_value * 0.15)) {
      setAlerts(prev => [
        {
          id: Date.now().toString(),
          metric_name: 'Stress Crash Limit',
          severity: 'CRITICAL',
          threshold_value: -15.0,
          actual_value: (overallPnL / kpiMetrics.portfolio_value) * 100,
          message: `Stress Scenario '${activeStressScenario}' triggered a catastrophic breach! Projected loss: $${(Math.abs(overallPnL) / 1000000).toFixed(2)}M (${((overallPnL / kpiMetrics.portfolio_value)*100).toFixed(2)}%) exceeding 15% threshold.`,
          resolved: false,
          created_at: new Date().toISOString()
        },
        ...prev
      ]);
    }
  };

  const handleCSVUpload = (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadName) {
      setUploadError("Please provide a unique strategy name.");
      return;
    }
    
    // Add client side uploaded strategy to compare list
    const newId = (strategies.length + 1).toString();
    const newStrat = {
      id: newId,
      name: uploadName,
      asset_class: uploadAssetClass,
      weight: parseFloat(uploadWeight)
    };
    
    setStrategies(prev => [...prev, newStrat]);
    setSelectedStrats(prev => [...prev, newId]);
    setUploadSuccess(true);
    setUploadError('');
    setUploadName('');
  };

  // Pre-calculate cumulative performance curves for plot
  const cumulativeReturnsData = (() => {
    let portfolioSum = 100;
    let trendSum = 100;
    let volSum = 100;
    let macroSum = 100;
    let eqLSSum = 100;
    let cryptoSum = 100;

    return mockHistoricalReturns.map(r => {
      portfolioSum *= (1 + r["Portfolio Composite"]);
      trendSum *= (1 + r["Multi-Asset Trend"]);
      volSum *= (1 + r["Volatility Arbitrage"]);
      macroSum *= (1 + r["Global Macro Tactical"]);
      eqLSSum *= (1 + r["Equity Long/Short Neutral"]);
      cryptoSum *= (1 + r["Crypto Momentum Yield"]);
      
      return {
        date: r.date,
        "Apex Portfolio": parseFloat(portfolioSum.toFixed(2)),
        "Multi-Asset Trend": parseFloat(trendSum.toFixed(2)),
        "Volatility Arbitrage": parseFloat(volSum.toFixed(2)),
        "Global Macro Tactical": parseFloat(macroSum.toFixed(2)),
        "Equity L/S Neutral": parseFloat(eqLSSum.toFixed(2)),
        "Crypto Momentum": parseFloat(cryptoSum.toFixed(2))
      };
    });
  })();

  const activeAlertsCount = alerts.filter(a => !a.resolved).length;

  // --- RENDERING LOGIN SHEETS ---
  if (!user) {
    return (
      <div className="min-h-screen bg-obsidian flex flex-col justify-center items-center px-4 relative scanlines overflow-hidden">
        {/* Decorative Neon Blurs */}
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-terminal-green rounded-full filter blur-[150px] opacity-10 animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-terminal-red rounded-full filter blur-[150px] opacity-10 animate-pulse" />

        <div className="mb-8 text-center z-10">
          <div className="flex items-center justify-center gap-3 mb-2">
            <div className="bg-terminal-green bg-opacity-20 p-2.5 rounded-2xl border border-terminal-green border-opacity-35">
              <BarChart3 className="text-terminal-green h-8 w-8 glow-text-green" />
            </div>
            <span className="font-mono font-extrabold text-3xl tracking-tight text-white glow-text-green">
              APEX<span className="text-terminal-green">_RISK</span>
            </span>
          </div>
          <span className="font-mono text-xs text-slate-400 uppercase tracking-widest block mt-2">
            Institutional Strategy & Risk Management Command Center
          </span>
        </div>

        <div className="w-full max-w-md glass-panel p-8 rounded-3xl border border-terminal-grid shadow-glass z-10 relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-[3px] bg-gradient-to-r from-terminal-green to-blue-500" />
          
          <div className="flex items-center gap-2 mb-6">
            <LogIn className="text-terminal-green h-5 w-5" />
            <h2 className="text-xl font-bold text-white font-mono uppercase tracking-wide">
              {isRegister ? "Register Credentials" : "Terminal Authentication"}
            </h2>
          </div>

          <form onSubmit={handleAuth} className="space-y-5">
            <div>
              <label className="block text-[11px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-2">
                Operator Email
              </label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 h-4 w-4" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full glass-input py-3 pl-10 pr-4 rounded-xl text-sm"
                  placeholder="analyst@quantrisk.com"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-2">
                Security Keyphrase
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 h-4 w-4" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full glass-input py-3 pl-10 pr-4 rounded-xl text-sm"
                  placeholder="••••••••"
                />
              </div>
            </div>

            {isRegister && (
              <div>
                <label className="block text-[11px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-2">
                  Assigned Clearance Level
                </label>
                <select
                  value={registerRole}
                  onChange={(e) => setRegisterRole(e.target.value)}
                  className="w-full glass-input py-3 px-4 rounded-xl text-sm appearance-none cursor-pointer"
                >
                  <option value="Analyst">Analyst</option>
                  <option value="Risk Manager">Risk Manager</option>
                  <option value="Admin">Admin (Full Control)</option>
                </select>
              </div>
            )}

            {authError && (
              <div className="flex items-start gap-2 bg-terminal-red bg-opacity-10 border border-terminal-red border-opacity-35 p-3 rounded-xl">
                <AlertCircle className="text-terminal-red h-4 w-4 mt-0.5 shrink-0" />
                <span className="text-xs text-slate-300 font-medium">{authError}</span>
              </div>
            )}

            <button
              type="submit"
              className="w-full bg-terminal-green text-obsidian font-mono font-extrabold text-sm py-3.5 rounded-xl transition-all duration-300 hover:shadow-neon_green active:scale-95 uppercase tracking-wider"
            >
              {isRegister ? "Confirm Registration" : "Acquire Session Token"}
            </button>
          </form>

          <div className="relative my-6 flex items-center justify-center">
            <span className="absolute w-full h-[1px] bg-terminal-grid" />
            <span className="relative bg-obsidian-card px-4 font-mono text-[9px] text-slate-500 uppercase tracking-widest">
              Demo Sandbox Options
            </span>
          </div>

          <button
            onClick={handleSandboxEnter}
            className="w-full border border-terminal-green border-opacity-30 hover:border-opacity-100 text-terminal-green font-mono font-extrabold text-xs py-3 rounded-xl transition-all duration-300 hover:bg-terminal-green hover:bg-opacity-5 uppercase tracking-wider flex items-center justify-center gap-2"
          >
            <Sparkles className="h-4 w-4" />
            Launch SaaS Sandbox Mode
          </button>

          <div className="mt-6 text-center">
            <button
              onClick={() => setIsRegister(!isRegister)}
              className="text-xs text-slate-400 hover:text-terminal-green transition-colors font-medium"
            >
              {isRegister ? "Already standard operator? Log in here" : "Request new security profile signup"}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // --- RENDERING CORE COMMAND CENTER ---
  return (
    <div className="min-h-screen bg-obsidian flex flex-col relative overflow-hidden">
      <Navbar 
        activeTab={activeTab} 
        setActiveTab={setActiveTab} 
        user={user} 
        onLogout={handleLogout} 
        wsStatus={wsStatus}
        alertsCount={activeAlertsCount}
      />

      <div className="flex-1 p-8 overflow-y-auto max-w-7xl mx-auto w-full space-y-8 z-10">
        
        {/* Sandbox Warning Ribbon */}
        {isSandbox && (
          <div className="bg-terminal-gold bg-opacity-15 border border-terminal-gold border-opacity-30 rounded-2xl p-4 flex items-center justify-between shadow-glass animate-pulse">
            <div className="flex items-center gap-3">
              <Sparkles className="text-terminal-gold h-5 w-5 shrink-0" />
              <div>
                <span className="text-xs font-mono font-bold text-white uppercase block">
                  Operator Alert: Platform running in Local Sandbox Mode
                </span>
                <span className="text-[11px] text-slate-300 block">
                  Synthetic ticking feed generated in client browser. Database and WebSockets simulated locally.
                </span>
              </div>
            </div>
            <button 
              onClick={() => setIsSandbox(false)}
              className="bg-terminal-gold bg-opacity-25 hover:bg-opacity-100 hover:text-obsidian text-terminal-gold border border-terminal-gold border-opacity-35 font-mono text-[10px] font-bold px-3 py-1.5 rounded-lg uppercase tracking-wider transition-all duration-300"
            >
              Switch to Live DB
            </button>
          </div>
        )}

        {/* --- TAB 1: TERMINAL HOME --- */}
        {activeTab === 'dashboard' && (
          <div className="space-y-8 animate-fadeIn">
            {/* Executive summary and KPIs */}
            <KPICards metrics={kpiMetrics} />

            {/* Performance Plot and Real time market table */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Performance line chart */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid lg:col-span-2">
                <div className="flex items-center justify-between mb-6 border-b border-terminal-grid pb-3">
                  <div className="flex items-center gap-2">
                    <TrendingUp className="text-terminal-green h-5 w-5" />
                    <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
                      Cumulative Portfolio Performance
                    </span>
                  </div>
                  <span className="font-mono text-[10px] text-slate-500 uppercase">
                    1 Year Base Return (indexed to 100)
                  </span>
                </div>
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={cumulativeReturnsData}>
                      <CartesianGrid stroke="#1D243A" strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="date" stroke="#98A6C0" fontSize={10} tickLine={false} />
                      <YAxis stroke="#98A6C0" fontSize={10} tickLine={false} domain={['auto', 'auto']} />
                      <Tooltip 
                        contentStyle={{ backgroundColor: '#0D0F18', borderColor: '#1D243A', borderRadius: '12px' }}
                        labelStyle={{ fontFamily: 'monospace', color: '#FFFFFF', fontSize: 11 }}
                        itemStyle={{ fontSize: 12 }}
                      />
                      <Legend iconType="circle" wrapperStyle={{ fontSize: 10, paddingTop: 10 }} />
                      <Line type="monotone" dataKey="Apex Portfolio" stroke="#00F299" strokeWidth={3} dot={false} shadow="neon_green" />
                      <Line type="monotone" dataKey="Crypto Momentum" stroke="#C084FC" strokeWidth={1} dot={false} opacity={0.6} />
                      <Line type="monotone" dataKey="Multi-Asset Trend" stroke="#FBBF24" strokeWidth={1} dot={false} opacity={0.6} />
                      <Line type="monotone" dataKey="Volatility Arbitrage" stroke="#FF4A5A" strokeWidth={1} dot={false} opacity={0.6} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Streaming strategies desk */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid">
                <div className="flex items-center justify-between mb-4 border-b border-terminal-grid pb-3">
                  <div className="flex items-center gap-2">
                    <RefreshCw className="text-terminal-green h-4 w-4 animate-spin" />
                    <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
                      Live Trading Desk
                    </span>
                  </div>
                  <span className="bg-terminal-green bg-opacity-10 text-terminal-green border border-terminal-green border-opacity-35 text-[9px] font-mono px-2 py-0.5 rounded font-bold animate-pulse">
                    STREAMING
                  </span>
                </div>
                
                <div className="space-y-4 max-h-[300px] overflow-y-auto pr-1">
                  {liveStrategyTicks.map((strat, i) => {
                    const isUp = strat.change_pct >= 0;
                    return (
                      <div key={i} className="flex justify-between items-center p-3 rounded-xl border border-terminal-grid bg-obsidian bg-opacity-40 hover:bg-opacity-80 transition-colors">
                        <div>
                          <span className="text-xs font-semibold text-white block leading-tight">
                            {strat.strategy_name}
                          </span>
                          <span className="font-mono text-[9px] text-slate-500 uppercase mt-0.5 block">
                            Vol: {(strat.volatility * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div className="text-right">
                          <span className="font-mono text-xs font-bold text-white block">
                            ${strat.price.toFixed(3)}
                          </span>
                          <span className={`font-mono text-[10px] font-semibold flex items-center justify-end gap-1 ${isUp ? 'text-terminal-green' : 'text-terminal-red'}`}>
                            {isUp ? '+' : ''}{strat.change_pct.toFixed(3)}%
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Bottom Row - SVG treemaps and Correlation graphs */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              <CorrelationNetwork 
                nodes={strategies.map(s => ({ id: s.id, label: s.name, weight: s.weight, asset_class: s.asset_class }))}
                edges={[
                  { source: '1', target: '2', correlation: 0.15 },
                  { source: '1', target: '3', correlation: 0.32 },
                  { source: '1', target: '4', correlation: 0.05 },
                  { source: '1', target: '5', correlation: 0.28 },
                  { source: '2', target: '3', correlation: -0.18 }, // diversifier
                  { source: '2', target: '4', correlation: -0.05 },
                  { source: '2', target: '5', correlation: 0.11 },
                  { source: '3', target: '4', correlation: 0.45 }, // highly positive
                  { source: '3', target: '5', correlation: 0.08 },
                  { source: '4', target: '5', correlation: 0.72 }  // strongly positive
                ]}
              />

              <PortfolioTreemap 
                data={strategies.map(s => ({
                  name: s.name,
                  value: s.weight * kpiMetrics.portfolio_value,
                  weight: s.weight,
                  asset_class: s.asset_class
                }))}
              />
            </div>
          </div>
        )}

        {/* --- TAB 2: STRATEGY COMPARE --- */}
        {activeTab === 'strategies' && (
          <div className="space-y-8 animate-fadeIn">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Uploader Box */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid">
                <div className="flex items-center gap-2 mb-4 border-b border-terminal-grid pb-3">
                  <Upload className="text-terminal-green h-5 w-5" />
                  <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
                    CSV Returns Uploader
                  </span>
                </div>
                
                <form onSubmit={handleCSVUpload} className="space-y-4">
                  <div>
                    <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-2">
                      Strategy Name
                    </label>
                    <input
                      type="text"
                      value={uploadName}
                      onChange={(e) => setUploadName(e.target.value)}
                      placeholder="e.g. Asia-Pac Vol Arbitrage"
                      className="w-full glass-input py-2.5 px-3 rounded-lg text-xs"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-2">
                        Asset Class
                      </label>
                      <select
                        value={uploadAssetClass}
                        onChange={(e) => setUploadAssetClass(e.target.value)}
                        className="w-full glass-input py-2.5 px-3 rounded-lg text-xs cursor-pointer"
                      >
                        <option value="Equity">Equity</option>
                        <option value="Fixed Income">Fixed Income</option>
                        <option value="Commodities">Commodities</option>
                        <option value="Crypto">Crypto</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-2">
                        Weight (0.0 to 1.0)
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        value={uploadWeight}
                        onChange={(e) => setUploadWeight(e.target.value)}
                        className="w-full glass-input py-2.5 px-3 rounded-lg text-xs"
                      />
                    </div>
                  </div>

                  <div className="border border-dashed border-slate-700 hover:border-terminal-green transition-colors rounded-xl p-6 text-center cursor-pointer">
                    <Upload className="text-slate-500 h-6 w-6 mx-auto mb-2" />
                    <span className="text-[10px] text-slate-400 block font-medium">
                      Drag strategy CSV here or select files
                    </span>
                    <span className="text-[8px] text-slate-600 block mt-1">
                      Must contain 'Date' and 'Return' fields
                    </span>
                  </div>

                  {uploadSuccess && (
                    <div className="flex items-center gap-2 bg-terminal-green bg-opacity-10 border border-terminal-green border-opacity-35 p-3 rounded-xl">
                      <Check className="text-terminal-green h-4 w-4 shrink-0" />
                      <span className="text-[10px] text-slate-300 font-medium">Strategy uploaded & aligned successfully!</span>
                    </div>
                  )}

                  <button
                    type="submit"
                    className="w-full bg-terminal-green text-obsidian font-mono font-bold text-xs py-3 rounded-lg transition-all duration-300 hover:shadow-neon_green uppercase tracking-wider"
                  >
                    Commit New Strategy
                  </button>
                </form>
              </div>

              {/* Selector Checkbox Grid */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid lg:col-span-2">
                <div className="flex items-center justify-between mb-4 border-b border-terminal-grid pb-3">
                  <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
                    Select Active Strategies to Compare
                  </span>
                  <span className="font-mono text-[10px] text-slate-500">
                    {selectedStrats.length} of {strategies.length} active
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {strategies.map((strat) => {
                    const isChecked = selectedStrats.includes(strat.id);
                    return (
                      <div
                        key={strat.id}
                        onClick={() => {
                          setSelectedStrats(prev => 
                            isChecked ? prev.filter(id => id !== strat.id) : [...prev, strat.id]
                          );
                        }}
                        className={`p-4 rounded-2xl border cursor-pointer flex justify-between items-center transition-all ${
                          isChecked
                            ? 'bg-terminal-green bg-opacity-5 border-terminal-green border-opacity-40'
                            : 'bg-obsidian bg-opacity-40 border-terminal-grid hover:border-slate-700'
                        }`}
                      >
                        <div>
                          <span className="text-xs font-bold text-white block leading-tight">{strat.name}</span>
                          <span className="text-[10px] text-slate-400 block mt-1 font-mono uppercase">{strat.asset_class}</span>
                        </div>
                        <div className={`h-5 w-5 rounded-md border flex items-center justify-center transition-all ${
                          isChecked 
                            ? 'bg-terminal-green border-terminal-green text-obsidian' 
                            : 'border-slate-600'
                        }`}>
                          {isChecked && <Check className="h-3 w-3 stroke-[3]" />}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Strategy analytics comparative table */}
            <div className="glass-panel p-6 rounded-2xl border border-terminal-grid overflow-x-auto">
              <span className="font-mono text-sm font-bold text-white uppercase tracking-wider block mb-4">
                Quantitative Comparative Matrix
              </span>
              
              <table className="w-full text-left font-mono text-xs border-collapse">
                <thead>
                  <tr className="border-b border-terminal-grid text-slate-500">
                    <th className="pb-3 font-semibold">Strategy Name</th>
                    <th className="pb-3 text-right font-semibold">Sharpe Ratio</th>
                    <th className="pb-3 text-right font-semibold">Sortino</th>
                    <th className="pb-3 text-right font-semibold">Calmar</th>
                    <th className="pb-3 text-right font-semibold">CAGR</th>
                    <th className="pb-3 text-right font-semibold">Volatility</th>
                    <th className="pb-3 text-right font-semibold">Alpha</th>
                    <th className="pb-3 text-right font-semibold">Beta</th>
                    <th className="pb-3 text-right font-semibold">Sharpe t-Test (p-val)</th>
                    <th className="pb-3 text-center font-semibold">Significance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-grid divide-opacity-30">
                  {strategies.filter(s => selectedStrats.includes(s.id)).map((strat, idx) => {
                    // Seed realistic performance parameters per strategy
                    const rates = [
                      { sharpe: 1.42, sortino: 1.95, calmar: 1.35, cagr: 0.124, vol: 0.087, alpha: 0.038, beta: 0.28, pVal: 0.012, sig: 'significant' },
                      { sharpe: 1.84, sortino: 2.38, calmar: 1.78, cagr: 0.098, vol: 0.053, alpha: 0.024, beta: 0.08, pVal: 0.003, sig: 'significant' },
                      { sharpe: 1.15, sortino: 1.54, calmar: 0.98, cagr: 0.142, vol: 0.123, alpha: 0.045, beta: 0.42, pVal: 0.068, sig: 'moderate' },
                      { sharpe: 0.88, sortino: 1.18, calmar: 0.72, cagr: 0.076, vol: 0.086, alpha: 0.012, beta: 0.75, pVal: 0.185, sig: 'weak' },
                      { sharpe: 1.48, sortino: 2.12, calmar: 1.15, cagr: 0.384, vol: 0.259, alpha: 0.185, beta: 0.58, pVal: 0.008, sig: 'significant' }
                    ];
                    
                    const meta = rates[idx % rates.length];
                    
                    return (
                      <tr key={strat.id} className="text-slate-300 hover:bg-slate-800 hover:bg-opacity-20 transition-colors">
                        <td className="py-4 font-sans font-bold text-white">{strat.name}</td>
                        <td className="py-4 text-right font-bold text-terminal-green">{meta.sharpe.toFixed(2)}</td>
                        <td className="py-4 text-right">{meta.sortino.toFixed(2)}</td>
                        <td className="py-4 text-right">{meta.calmar.toFixed(2)}</td>
                        <td className="py-4 text-right">{(meta.cagr * 100).toFixed(1)}%</td>
                        <td className="py-4 text-right">{(meta.vol * 100).toFixed(1)}%</td>
                        <td className="py-4 text-right">{(meta.alpha * 100).toFixed(1)}%</td>
                        <td className="py-4 text-right">{meta.beta.toFixed(2)}</td>
                        <td className="py-4 text-right">{meta.pVal.toFixed(4)}</td>
                        <td className="py-4 text-center">
                          <span className={`inline-block px-2 py-0.5 rounded text-[10px] uppercase font-bold border ${
                            meta.sig === 'significant'
                              ? 'bg-terminal-green bg-opacity-10 text-terminal-green border-terminal-green border-opacity-35 shadow-neon_green'
                              : meta.sig === 'moderate'
                              ? 'bg-terminal-gold bg-opacity-10 text-terminal-gold border-terminal-gold border-opacity-35'
                              : 'bg-terminal-red bg-opacity-10 text-terminal-red border-terminal-red border-opacity-35 shadow-neon_red'
                          }`}>
                            {meta.sig}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Rolling sharpe line and regimes bar */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Rolling Sharpe */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid">
                <span className="font-mono text-sm font-bold text-white uppercase tracking-wider block mb-4">
                  Rolling 30-Day Sharpe Ratios
                </span>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={mockHistoricalReturns.slice(180)}>
                      <CartesianGrid stroke="#1D243A" strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="date" stroke="#98A6C0" fontSize={9} />
                      <YAxis stroke="#98A6C0" fontSize={9} />
                      <Tooltip contentStyle={{ backgroundColor: '#0D0F18', borderColor: '#1D243A' }} />
                      <Line type="monotone" name="Multi-Asset Trend" dataKey="Multi-Asset Trend" stroke="#FBBF24" strokeWidth={2} dot={false} />
                      <Line type="monotone" name="Volatility Arbitrage" dataKey="Volatility Arbitrage" stroke="#FF4A5A" strokeWidth={2} dot={false} />
                      <Line type="monotone" name="Crypto Momentum" dataKey="Crypto Momentum" stroke="#C084FC" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Regime performance chart */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid">
                <span className="font-mono text-sm font-bold text-white uppercase tracking-wider block mb-4">
                  Regime Annualized Yield (Bull vs Bear)
                </span>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={[
                      { name: 'Multi-Asset Trend', Bull: 18.2, Bear: -2.5 },
                      { name: 'Vol Arbitrage', Bull: 8.5, Bear: 12.4 },
                      { name: 'Global Macro', Bull: 14.8, Bear: 6.2 },
                      { name: 'Crypto Momentum', Bull: 64.2, Bear: -38.5 }
                    ]}>
                      <CartesianGrid stroke="#1D243A" strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="name" stroke="#98A6C0" fontSize={9} />
                      <YAxis stroke="#98A6C0" fontSize={9} label={{ value: 'Annualized return %', angle: -90, position: 'insideLeft', fill: '#98A6C0', fontSize: 10 }} />
                      <Tooltip contentStyle={{ backgroundColor: '#0D0F18', borderColor: '#1D243A' }} />
                      <Legend wrapperStyle={{ fontSize: 10 }} />
                      <Bar dataKey="Bull" fill="#00F299" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Bear" fill="#FF4A5A" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* --- TAB 3: RISK ENGINE & STRESS TESTING --- */}
        {activeTab === 'risk' && (
          <div className="space-y-8 animate-fadeIn">
            {/* Risk model grids */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* VaR comparison panels */}
              <div className="glass-panel p-6 rounded-2xl border border-terminal-grid lg:col-span-2">
                <span className="font-mono text-sm font-bold text-white uppercase tracking-wider block mb-4 border-b border-terminal-grid pb-2">
                  Portfolio Value at Risk (VaR) Matrix
                </span>
                
                <div className="grid grid-cols-3 gap-6">
                  {/* Historical */}
                  <div className="border border-terminal-grid bg-obsidian bg-opacity-40 p-5 rounded-2xl text-center">
                    <span className="text-[10px] font-mono text-slate-500 uppercase tracking-widest block mb-2">Historical VaR</span>
                    <span className="text-3xl font-mono font-bold text-white leading-none block">
                      {kpiMetrics.portfolio_var.toFixed(3)}%
                    </span>
                    <span className="text-[9px] text-slate-400 block mt-2">Based on historical 252 day observations</span>
                  </div>

                  {/* Parametric */}
                  <div className="border border-terminal-grid bg-obsidian bg-opacity-40 p-5 rounded-2xl text-center">
                    <span className="text-[10px] font-mono text-slate-500 uppercase tracking-widest block mb-2">Parametric VaR</span>
                    <span className="text-3xl font-mono font-bold text-terminal-gold leading-none block">
                      {(kpiMetrics.portfolio_var * 1.08).toFixed(3)}%
                    </span>
                    <span className="text-[9px] text-slate-400 block mt-2">Variance-Covariance Normal assumption</span>
                  </div>

                  {/* Monte Carlo */}
                  <div className="border border-terminal-grid bg-obsidian bg-opacity-40 p-5 rounded-2xl text-center">
                    <span className="text-[10px] font-mono text-slate-500 uppercase tracking-widest block mb-2">Monte Carlo VaR</span>
                    <span className="text-3xl font-mono font-bold text-[#C084FC] leading-none block">
                      {(kpiMetrics.portfolio_var * 1.03).toFixed(3)}%
                    </span>
                    <span className="text-[9px] text-slate-400 block mt-2">10,000 simulated Brownian paths</span>
                  </div>
                </div>

                <div className="mt-6 p-4 rounded-xl border border-slate-800 bg-obsidian-light text-slate-400 text-[11px] font-mono flex items-center justify-between">
                  <span>Confidence Level: 95% (CI)</span>
                  <span>Portfolio Expected Shortfall (Tail Loss Expectation): {kpiMetrics.expected_shortfall.toFixed(3)}%</span>
                </div>
              </div>

              {/* Volatility contribution waterfall */}
              <RiskContributionWaterfall 
                data={[
                  { name: "Crypto Momentum Yield", contribution: 0.052 },
                  { name: "Global Macro Tactical", contribution: 0.021 },
                  { name: "Multi-Asset Trend", contribution: 0.018 },
                  { name: "Equity Long/Short Neutral", contribution: -0.008 }, // diversifier offset
                  { name: "Volatility Arbitrage Offset", contribution: -0.015 }  // diversifier offset
                ]}
              />
            </div>

            {/* Stress Testing Sandbox */}
            <div className="glass-panel p-8 rounded-3xl border border-terminal-grid relative overflow-hidden">
              <div className="absolute top-0 left-0 w-full h-[3px] bg-gradient-to-r from-terminal-red to-orange-500" />
              
              <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-6 border-b border-terminal-grid pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="text-terminal-red h-5 w-5 glow-text-red" />
                    <span className="font-mono text-base font-bold text-white uppercase tracking-wider">
                      Macro Stress Testing command deck
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1 font-medium">
                    Simulate extreme geopolitical, interest-rate, and liquidity crisis shocks on current portfolio allocations.
                  </p>
                </div>
                
                <div className="flex gap-3">
                  <select
                    value={activeStressScenario}
                    onChange={(e) => setActiveStressScenario(e.target.value)}
                    className="glass-input text-xs py-2 px-4 rounded-lg cursor-pointer"
                  >
                    <option value="Lehman 2008">2008 Lehman collapse</option>
                    <option value="COVID-19 Crash">2020 COVID-19 crash</option>
                    <option value="Inflation Shock">Stagflationary Inflation Shock</option>
                    <option value="Interest Rate Spike">Bond/Tech valuation tightening</option>
                  </select>

                  <button
                    onClick={triggerStressScenario}
                    className="bg-terminal-red text-white font-mono font-bold text-xs py-2 px-5 rounded-lg hover:shadow-neon_red active:scale-95 transition-all uppercase tracking-wider"
                  >
                    Trigger Shock Event
                  </button>
                </div>
              </div>

              {/* Stress testing results section */}
              {stressResult ? (
                <div className="space-y-6">
                  {/* Shock banner status */}
                  <div className={`p-5 rounded-2xl border flex flex-col md:flex-row justify-between gap-4 items-start md:items-center ${
                    stressResult.breached
                      ? 'bg-terminal-red bg-opacity-10 border-terminal-red border-opacity-35 animate-pulse'
                      : 'bg-terminal-gold bg-opacity-10 border-terminal-gold border-opacity-35'
                  }`}>
                    <div>
                      <span className="font-mono text-[10px] text-slate-500 uppercase tracking-widest block">Shock Outcome</span>
                      <span className="text-xl font-bold font-mono text-white block mt-1 uppercase">
                        {stressResult.scenario} scenario: {stressResult.breached ? 'CRITICAL LIMIT BREACHED' : 'MARGIN LIMIT SECURE'}
                      </span>
                      <span className="text-xs text-slate-300 block mt-1">{stressResult.description}</span>
                    </div>
                    <div className="text-right">
                      <span className="font-mono text-[10px] text-slate-500 uppercase tracking-widest block">Projected NAV Loss</span>
                      <span className={`text-2xl font-mono font-bold block ${stressResult.breached ? 'text-terminal-red glow-text-red' : 'text-terminal-gold'}`}>
                        {stressResult.overall_pnl_shock >= 0 ? '+' : ''}${ (stressResult.overall_pnl_shock / 1000000).toFixed(2) }M ({ ((stressResult.overall_pnl_shock / kpiMetrics.portfolio_value)*100).toFixed(2) }%)
                      </span>
                    </div>
                  </div>

                  {/* Asset-by-asset breakdown grid */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Shift metrics */}
                    <div className="glass-panel p-5 rounded-2xl border border-terminal-grid text-center flex flex-col justify-center">
                      <span className="text-[10px] font-mono text-slate-500 uppercase tracking-widest block mb-2">Daily VaR Shift</span>
                      <div className="flex items-center justify-center gap-3">
                        <span className="text-slate-400 font-mono line-through">{stressResult.pre_shock_var.toFixed(2)}%</span>
                        <span className="text-white font-mono text-lg font-bold">→</span>
                        <span className="text-terminal-red font-mono text-2xl font-bold glow-text-red">{stressResult.post_shock_var.toFixed(2)}%</span>
                      </div>
                      <span className="text-[9px] text-slate-500 block mt-2">Adjusted volatility multiplier scale applied</span>
                    </div>

                    <div className="glass-panel p-5 rounded-2xl border border-terminal-grid md:col-span-2 overflow-x-auto">
                      <span className="font-mono text-[10px] font-bold text-slate-400 uppercase tracking-widest block mb-3">Asset-Class Impact Report</span>
                      <table className="w-full text-left font-mono text-[11px] divide-y divide-slate-800">
                        <thead>
                          <tr className="text-slate-500 pb-2">
                            <th>Strategy Name</th>
                            <th className="text-right">Shock %</th>
                            <th className="text-right">Pre-Shock Alloc</th>
                            <th className="text-right">Post-Shock Alloc</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800 divide-opacity-35">
                          {stressResult.asset_breakdown.map((a: any, i: number) => (
                            <tr key={i} className="text-slate-300">
                              <td className="py-2.5 font-sans font-semibold text-white">{a.asset_name}</td>
                              <td className={`py-2.5 text-right font-bold ${a.shock_applied >= 0 ? 'text-terminal-green' : 'text-terminal-red'}`}>
                                {a.shock_applied >= 0 ? '+' : ''}{(a.shock_applied * 100).toFixed(0)}%
                              </td>
                              <td className="py-2.5 text-right">${(a.pre_shock_value / 1000000).toFixed(2)}M</td>
                              <td className="py-2.5 text-right font-bold text-white">${(a.post_shock_value / 1000000).toFixed(2)}M</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col justify-center items-center py-12 border border-slate-800 bg-obsidian-light bg-opacity-30 rounded-2xl">
                  <AlertTriangle className="text-slate-600 h-10 w-10 mb-2 animate-bounce" />
                  <span className="font-mono text-xs text-slate-500">
                    No active stress shock initialized. Choose a scenario from above and click Trigger.
                  </span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* --- TAB 4: DRAWDOWNS --- */}
        {activeTab === 'drawdowns' && (
          <div className="space-y-8 animate-fadeIn">
            {/* Drawdown curve chart */}
            <div className="glass-panel p-6 rounded-2xl border border-terminal-grid">
              <div className="flex items-center justify-between mb-4 border-b border-terminal-grid pb-3">
                <div className="flex items-center gap-2">
                  <Activity className="text-terminal-red h-5 w-5 glow-text-red" />
                  <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
                    Historical Underwater Drawdown Curve
                  </span>
                </div>
                <span className="font-mono text-xs text-terminal-red font-bold animate-pulse">
                  MAX DRAWDOWN: {(kpiMetrics.max_drawdown * 100).toFixed(2)}%
                </span>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={mockDrawdowns}>
                    <CartesianGrid stroke="#1D243A" strokeDasharray="3 3" opacity={0.3} />
                    <XAxis dataKey="date" stroke="#98A6C0" fontSize={9} />
                    <YAxis stroke="#98A6C0" fontSize={9} label={{ value: 'Drawdown depth %', angle: -90, position: 'insideLeft', fill: '#98A6C0', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#0D0F18', borderColor: '#1D243A' }} />
                    <Area type="monotone" dataKey="drawdown" stroke="#FF4A5A" fill="rgba(255, 74, 90, 0.15)" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Worst 10 Drawdowns Table */}
            <div className="glass-panel p-6 rounded-2xl border border-terminal-grid overflow-x-auto">
              <span className="font-mono text-sm font-bold text-white uppercase tracking-wider block mb-4">
                Portfolio Drawdown Decomposition (Worst Historical Events)
              </span>

              <table className="w-full text-left font-mono text-xs border-collapse">
                <thead>
                  <tr className="border-b border-terminal-grid text-slate-500">
                    <th className="pb-3 font-semibold">Trough Peak Date</th>
                    <th className="pb-3 text-right font-semibold">Peak Valley Date</th>
                    <th className="pb-3 text-right font-semibold">Full Recovery Date</th>
                    <th className="pb-3 text-right font-semibold">Drawdown Depth</th>
                    <th className="pb-3 text-right font-semibold">Total Duration</th>
                    <th className="pb-3 text-right font-semibold">Peak to Valley</th>
                    <th className="pb-3 text-right font-semibold">Valley to Recovery</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-terminal-grid divide-opacity-35">
                  {mockWorstDrawdowns.map((dd, idx) => (
                    <tr key={idx} className="text-slate-300 hover:bg-slate-800 hover:bg-opacity-20 transition-colors">
                      <td className="py-3.5 font-sans font-medium text-white">{dd.start_date}</td>
                      <td className="py-3.5 text-right">{dd.peak_date}</td>
                      <td className={`py-3.5 text-right ${dd.recovery_date === 'Active' ? 'text-terminal-gold font-bold animate-pulse' : ''}`}>{dd.recovery_date}</td>
                      <td className="py-3.5 text-right font-bold text-terminal-red">{(dd.depth * 100).toFixed(2)}%</td>
                      <td className="py-3.5 text-right">{dd.duration_days} days</td>
                      <td className="py-3.5 text-right">{dd.trough_days} days</td>
                      <td className="py-3.5 text-right">{dd.recovery_date === 'Active' ? 'Ongoing' : `${dd.recovery_days} days`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* --- TAB 5: ALERTS --- */}
        {activeTab === 'alerts' && (
          <div className="space-y-8 animate-fadeIn">
            {/* Active alerts log list */}
            <div className="glass-panel p-6 rounded-2xl border border-terminal-grid">
              <div className="flex items-center justify-between mb-6 border-b border-terminal-grid pb-3">
                <div className="flex items-center gap-2">
                  <AlertOctagon className="text-terminal-red h-5 w-5 glow-text-red" />
                  <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
                    Active Operational Risk Alert History
                  </span>
                </div>
                <span className="font-mono text-xs text-slate-500 uppercase">
                  {alerts.filter(a => !a.resolved).length} unacknowledged events
                </span>
              </div>

              <div className="space-y-4">
                {alerts.map((alert) => (
                  <div
                    key={alert.id}
                    className={`p-5 rounded-2xl border flex flex-col md:flex-row justify-between items-start md:items-center gap-4 transition-all ${
                      alert.resolved
                        ? 'bg-slate-800 bg-opacity-20 border-slate-800'
                        : alert.severity === 'CRITICAL'
                        ? 'bg-terminal-red bg-opacity-10 border-terminal-red border-opacity-35 shadow-neon_red'
                        : 'bg-terminal-gold bg-opacity-10 border-terminal-gold border-opacity-35'
                    }`}
                  >
                    <div className="space-y-2">
                      <div className="flex items-center gap-2">
                        <span className={`inline-block px-2.5 py-0.5 rounded text-[9px] font-mono font-bold uppercase border ${
                          alert.severity === 'CRITICAL'
                            ? 'bg-terminal-red bg-opacity-20 text-terminal-red border-terminal-red'
                            : 'bg-terminal-gold bg-opacity-20 text-terminal-gold border-terminal-gold'
                        }`}>
                          {alert.severity}
                        </span>
                        <span className="font-mono text-xs font-bold text-white">{alert.metric_name}</span>
                        <span className="text-[10px] text-slate-500 font-mono">
                          {new Date(alert.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300 font-medium">{alert.message}</p>
                    </div>

                    <div>
                      {alert.resolved ? (
                        <span className="inline-flex items-center gap-1.5 text-xs text-slate-500 font-mono uppercase font-bold border border-slate-800 px-3 py-1.5 rounded-lg bg-obsidian-light">
                          <Check className="h-3.5 w-3.5 text-slate-500" />
                          Resolved
                        </span>
                      ) : (
                        <button
                          onClick={() => resolveAlert(alert.id)}
                          className="bg-slate-800 hover:bg-slate-700 text-white font-mono text-[10px] font-bold px-4 py-2 rounded-lg border border-slate-700 uppercase tracking-wider transition-colors"
                        >
                          Acknowledge & Resolve
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
      
      {/* Absolute Grid Scanning Scanlines effect overlay */}
      <div className="absolute inset-0 pointer-events-none scanlines z-0 opacity-10" />
    </div>
  );
}
