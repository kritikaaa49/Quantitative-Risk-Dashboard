import React from 'react';
import { Activity, Shield, LogOut, TrendingUp, AlertTriangle, BarChart3, AlertOctagon } from 'lucide-react';

interface NavbarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  user: { email: string; role: string } | null;
  onLogout: () => void;
  wsStatus: 'connecting' | 'online' | 'offline';
  alertsCount: number;
}

const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  setActiveTab,
  user,
  onLogout,
  wsStatus,
  alertsCount
}) => {
  const tabs = [
    { id: 'dashboard', label: 'Terminal Home', icon: BarChart3 },
    { id: 'strategies', label: 'Strategy Compare', icon: TrendingUp },
    { id: 'risk', label: 'Risk Engine & Stress', icon: AlertTriangle },
    { id: 'drawdowns', label: 'Drawdowns', icon: Activity },
    { id: 'alerts', label: 'Alert Center', icon: AlertOctagon, badge: alertsCount > 0 ? alertsCount : undefined }
  ];

  return (
    <nav className="border-b border-terminal-grid bg-obsidian-light px-6 py-4 flex items-center justify-between sticky top-0 z-50 backdrop-blur-md bg-opacity-80">
      {/* Brand logo */}
      <div className="flex items-center gap-3">
        <div className="bg-terminal-green bg-opacity-20 p-2 rounded-lg border border-terminal-green border-opacity-30">
          <BarChart3 className="text-terminal-green h-6 w-6" />
        </div>
        <div>
          <span className="font-mono font-extrabold text-xl tracking-tight text-white glow-text-green">
            APEX<span className="text-terminal-green">_RISK</span>
          </span>
          <span className="font-mono text-[9px] block text-terminal-text tracking-widest uppercase">
            Quant Analytics v1.0
          </span>
        </div>
      </div>

      {/* Tabs */}
      {user && (
        <div className="flex items-center gap-1 bg-obsidian-card p-1 rounded-xl border border-terminal-grid">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-terminal-green bg-opacity-10 text-terminal-green border border-terminal-green border-opacity-25'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800 hover:bg-opacity-40 border border-transparent'
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{tab.label}</span>
                {tab.badge !== undefined && (
                  <span className="bg-terminal-red text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full animate-pulse ml-1">
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}

      {/* Right side connection & user items */}
      <div className="flex items-center gap-6">
        {/* WS Ticker Connection Status */}
        <div className="flex items-center gap-2 bg-obsidian-card px-3 py-1.5 rounded-lg border border-terminal-grid text-xs">
          <span className={`h-2 w-2 rounded-full ${
            wsStatus === 'online' 
              ? 'bg-terminal-green shadow-neon_green animate-pulse' 
              : wsStatus === 'connecting'
              ? 'bg-terminal-gold animate-bounce'
              : 'bg-terminal-red shadow-neon_red animate-ping'
          }`} />
          <span className="font-mono text-slate-400 uppercase tracking-wider text-[10px]">
            {wsStatus === 'online' ? 'Feed: Active' : wsStatus === 'connecting' ? 'Feed: Syncing' : 'Feed: Offline'}
          </span>
        </div>

        {user && (
          <div className="flex items-center gap-4 border-l border-terminal-grid pl-6">
            <div className="text-right">
              <span className="text-xs text-slate-300 font-medium block">
                {user.email}
              </span>
              {/* Role badge */}
              <span className={`inline-flex items-center gap-1 text-[9px] font-mono uppercase font-bold px-2 py-0.5 rounded border ${
                user.role === 'Admin'
                  ? 'bg-terminal-green bg-opacity-10 text-terminal-green border-terminal-green border-opacity-30'
                  : user.role === 'Risk Manager'
                  ? 'bg-terminal-gold bg-opacity-10 text-terminal-gold border-terminal-gold border-opacity-30'
                  : 'bg-blue-500 bg-opacity-10 text-blue-400 border-blue-500 border-opacity-30'
              }`}>
                <Shield className="h-2.5 w-2.5" />
                {user.role}
              </span>
            </div>

            <button
              onClick={onLogout}
              className="text-slate-400 hover:text-terminal-red p-2 hover:bg-terminal-red hover:bg-opacity-5 rounded-lg transition-colors border border-transparent hover:border-terminal-red hover:border-opacity-25"
              title="Logout session"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>
    </nav>
  );
};

export default Navbar;
