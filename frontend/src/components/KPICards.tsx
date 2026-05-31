import React, { useEffect, useState } from 'react';
import { TrendingUp, TrendingDown, DollarSign, Percent, ShieldAlert, Zap, AlertOctagon, Target } from 'lucide-react';

interface KPIMetrics {
  portfolio_value: number;
  daily_pnl: number;
  daily_pnl_pct: number;
  portfolio_var: number;
  expected_shortfall: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  beta: number;
}

interface KPICardsProps {
  metrics: KPIMetrics;
}

const KPICards: React.FC<KPICardsProps> = ({ metrics }) => {
  const [prevValue, setPrevValue] = useState<number>(metrics.portfolio_value);
  const [blinkClass, setBlinkClass] = useState<string>('');

  // Handle flash blinking effect on websocket value changes
  useEffect(() => {
    if (metrics.portfolio_value !== prevValue) {
      const isUp = metrics.portfolio_value > prevValue;
      setBlinkClass(isUp ? 'blink-green' : 'blink-red');
      setPrevValue(metrics.portfolio_value);

      const timer = setTimeout(() => {
        setBlinkClass('');
      }, 800);
      return () => clearTimeout(timer);
    }
  }, [metrics.portfolio_value, prevValue]);

  const formatCurrency = (val: number) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(val);
  };

  const formatPercent = (val: number) => {
    return `${(val * 100).toFixed(2)}%`;
  };

  const isPnlPositive = metrics.daily_pnl >= 0;

  const cardData = [
    {
      title: "Portfolio NAV (Live)",
      value: formatCurrency(metrics.portfolio_value),
      subtext: "Total Assets Under Management",
      icon: DollarSign,
      iconColor: "text-blue-400 bg-blue-500 bg-opacity-10",
      accentClass: blinkClass
    },
    {
      title: "Daily P&L (Live)",
      value: `${isPnlPositive ? '+' : ''}${formatCurrency(metrics.daily_pnl)}`,
      subtext: `${isPnlPositive ? '+' : ''}${metrics.daily_pnl_pct.toFixed(3)}% today`,
      icon: isPnlPositive ? TrendingUp : TrendingDown,
      iconColor: isPnlPositive ? "text-terminal-green bg-terminal-green bg-opacity-10" : "text-terminal-red bg-terminal-red bg-opacity-10",
      valueColor: isPnlPositive ? "text-terminal-green" : "text-terminal-red",
      accentClass: isPnlPositive ? "border-l-2 border-terminal-green" : "border-l-2 border-terminal-red"
    },
    {
      title: "Value at Risk (95% VaR)",
      value: `${metrics.portfolio_var.toFixed(3)}%`,
      subtext: `Daily Risk Ceiling: 2.50%`,
      icon: ShieldAlert,
      iconColor: metrics.portfolio_var > 2.50 ? "text-terminal-red bg-terminal-red bg-opacity-10" : "text-terminal-gold bg-terminal-gold bg-opacity-10",
      valueColor: metrics.portfolio_var > 2.50 ? "text-terminal-red glow-text-red" : "text-terminal-gold",
      accentClass: metrics.portfolio_var > 2.50 ? "border-l-2 border-terminal-red" : ""
    },
    {
      title: "Expected Shortfall (ES)",
      value: `${metrics.expected_shortfall.toFixed(3)}%`,
      subtext: "Tail conditional loss expectation",
      icon: AlertOctagon,
      iconColor: "text-orange-400 bg-orange-500 bg-opacity-10",
      valueColor: "text-orange-400"
    },
    {
      title: "Annualized Sharpe Ratio",
      value: metrics.sharpe_ratio.toFixed(2),
      subtext: "Risk-adjusted performance",
      icon: Target,
      iconColor: "text-terminal-green bg-terminal-green bg-opacity-10",
      valueColor: "text-terminal-green glow-text-green"
    },
    {
      title: "Maximum Drawdown",
      value: `${(metrics.max_drawdown * 100).toFixed(2)}%`,
      subtext: "Historical peak-to-trough drop",
      icon: Percent,
      iconColor: "text-red-400 bg-red-500 bg-opacity-10",
      valueColor: "text-red-400"
    },
    {
      title: "Strategy Win Rate",
      value: `${(metrics.win_rate * 100).toFixed(1)}%`,
      subtext: `Win vs Loss trading day ratio`,
      icon: Zap,
      iconColor: "text-purple-400 bg-purple-500 bg-opacity-10"
    },
    {
      title: "Composite Portfolio Beta",
      value: metrics.beta.toFixed(2),
      subtext: "Sensitivity against S&P 500",
      icon: TrendingUp,
      iconColor: "text-indigo-400 bg-indigo-500 bg-opacity-10"
    }
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      {cardData.map((card, i) => {
        const Icon = card.icon;
        return (
          <div
            key={i}
            className={`glass-panel p-5 rounded-2xl border border-terminal-grid flex flex-col justify-between transition-all duration-300 ${card.accentClass || ''}`}
          >
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-mono font-medium text-slate-400 uppercase tracking-wider">
                {card.title}
              </span>
              <div className={`p-2 rounded-lg ${card.iconColor}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            
            <div>
              <span className={`text-2xl font-mono font-bold block ${card.valueColor || 'text-white'}`}>
                {card.value}
              </span>
              <span className="text-[11px] text-slate-500 font-medium block mt-1">
                {card.subtext}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default KPICards;
export type { KPIMetrics };
