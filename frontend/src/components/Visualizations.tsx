import React, { useState } from 'react';
import { HelpCircle, Network, Columns, Percent } from 'lucide-react';

interface Node {
  id: string;
  label: string;
  weight: number;
  asset_class: string;
}

interface Edge {
  source: string;
  target: string;
  correlation: number;
}

interface CorrelationMatrixProps {
  nodes: Node[];
  edges: Edge[];
}

export const CorrelationNetwork: React.FC<CorrelationMatrixProps> = ({ nodes, edges }) => {
  const [selectedNode, setSelectedNode] = useState<string | null>(null);

  // Position nodes in a clean circle layout
  const width = 500;
  const height = 350;
  const centerX = width / 2;
  const centerY = height / 2;
  const radius = 110;

  const positionedNodes = nodes.map((node, index) => {
    const angle = (index * 2 * Math.PI) / nodes.length;
    return {
      ...node,
      x: centerX + radius * Math.cos(angle),
      y: centerY + radius * Math.sin(angle)
    };
  });

  const getNodePosition = (id: string) => {
    const node = positionedNodes.find(n => n.id === id);
    return node ? { x: node.x, y: node.y } : { x: centerX, y: centerY };
  };

  const getEdgeColor = (corr: number) => {
    if (corr > 0.6) return '#FF4A5A'; // high positive correlation (risk multiplier)
    if (corr > 0.2) return '#FFAE42'; // moderate correlation
    if (corr < -0.1) return '#00F299'; // negative correlation (diversifier)
    return '#475569'; // low correlation
  };

  const getEdgeDash = (corr: number) => {
    if (corr < 0) return '4,4'; // negative correlation dotted
    return 'none';
  };

  return (
    <div className="glass-panel p-6 rounded-2xl border border-terminal-grid h-full relative">
      <div className="flex items-center justify-between mb-4 border-b border-terminal-grid pb-3">
        <div className="flex items-center gap-2">
          <Network className="text-terminal-green h-5 w-5" />
          <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
            Correlation Network Topology
          </span>
        </div>
        <div className="group relative">
          <HelpCircle className="text-slate-500 h-4 w-4 cursor-help hover:text-slate-300" />
          <div className="hidden group-hover:block absolute right-0 top-6 w-60 p-3 bg-obsidian-light text-slate-300 text-xs rounded-xl border border-terminal-grid shadow-glass z-20">
            Dotted green edges = negative correlation (diversification benefits). Solid red edges = high correlation (contagion risk). Node sizes represent strategy weights.
          </div>
        </div>
      </div>

      <div className="flex justify-center items-center">
        <svg width="100%" height={height} viewBox={`0 0 ${width} ${height}`} className="max-w-md">
          {/* Render lines first so they are in background */}
          {edges.map((edge, i) => {
            const p1 = getNodePosition(edge.source);
            const p2 = getNodePosition(edge.target);
            const color = getEdgeColor(edge.correlation);
            const strokeWidth = Math.abs(edge.correlation) * 5 + 0.5;
            
            // Highlight connections for selected node
            const isHighlighted = selectedNode === null || 
                                  edge.source === selectedNode || 
                                  edge.target === selectedNode;
                                  
            const opacity = isHighlighted ? 0.8 : 0.08;

            return (
              <g key={i}>
                <line
                  x1={p1.x}
                  y1={p1.y}
                  x2={p2.x}
                  y2={p2.y}
                  stroke={color}
                  strokeWidth={strokeWidth}
                  strokeDasharray={getEdgeDash(edge.correlation)}
                  opacity={opacity}
                  className="transition-all duration-300"
                />
                {isHighlighted && Math.abs(edge.correlation) > 0.15 && (
                  <text
                    x={(p1.x + p2.x) / 2}
                    y={(p1.y + p2.y) / 2 - 3}
                    fill="#98A6C0"
                    fontSize="9"
                    fontFamily="monospace"
                    textAnchor="middle"
                    opacity={opacity}
                  >
                    {edge.correlation.toFixed(2)}
                  </text>
                )}
              </g>
            );
          })}

          {/* Render circles */}
          {positionedNodes.map((node) => {
            const size = 15 + node.weight * 25; // Node weight scales radius
            const isSelected = selectedNode === node.id;
            
            let color = '#FF4A5A';
            if (node.asset_class === 'Equity') color = '#3B82F6';
            else if (node.asset_class === 'Fixed Income') color = '#8B5CF6';
            else if (node.asset_class === 'Commodities') color = '#F59E0B';
            else if (node.asset_class === 'Crypto') color = '#00F299';

            return (
              <g
                key={node.id}
                transform={`translate(${node.x}, ${node.y})`}
                className="cursor-pointer group"
                onClick={() => setSelectedNode(isSelected ? null : node.id)}
              >
                <circle
                  r={size}
                  fill="#0D101E"
                  stroke={color}
                  strokeWidth={isSelected ? 4 : 2}
                  className="transition-all duration-300 hover:fill-slate-800"
                />
                <circle
                  r={size - 4}
                  fill={color}
                  opacity={isSelected ? 0.35 : 0.1}
                />
                <text
                  dy=".3em"
                  textAnchor="middle"
                  fill="#FFFFFF"
                  fontSize="8"
                  fontWeight="600"
                  fontFamily="monospace"
                  pointerEvents="none"
                >
                  {node.label.split(' ')[0]}
                </text>
                
                {/* Tooltip on hover */}
                <title>{`${node.label} (${node.asset_class}): weight ${(node.weight * 100).toFixed(0)}%`}</title>
              </g>
            );
          })}
        </svg>
      </div>
      
      <div className="flex flex-wrap justify-between mt-2 gap-2 text-[10px] font-mono text-slate-400">
        <div className="flex gap-3">
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#3B82F6]"/>Equity</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#8B5CF6]"/>Fixed Income</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#F59E0B]"/>Commodities</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-[#00F299]"/>Crypto</span>
        </div>
        <div>
          <span className="text-terminal-green cursor-pointer" onClick={() => setSelectedNode(null)}>Reset selection</span>
        </div>
      </div>
    </div>
  );
};

interface TreemapProps {
  data: { name: string; value: number; weight: number; asset_class: string }[];
}

export const PortfolioTreemap: React.FC<TreemapProps> = ({ data }) => {
  const width = 500;
  const height = 240;

  // Simple hardcoded 2D layout calculation for a clean structured Treemap
  // We divide the box into sections by asset_class
  const groups: { [key: string]: typeof data } = {};
  data.forEach(item => {
    if (!groups[item.asset_class]) groups[item.asset_class] = [];
    groups[item.asset_class].push(item);
  });

  const getAssetClassColor = (ac: string) => {
    if (ac === 'Equity') return 'rgba(59, 130, 246, 0.15)';
    if (ac === 'Fixed Income') return 'rgba(139, 92, 246, 0.15)';
    if (ac === 'Commodities') return 'rgba(245, 158, 11, 0.15)';
    if (ac === 'Crypto') return 'rgba(0, 242, 153, 0.15)';
    return 'rgba(71, 85, 105, 0.15)';
  };

  const getAssetClassBorder = (ac: string) => {
    if (ac === 'Equity') return '#3B82F6';
    if (ac === 'Fixed Income') return '#8B5CF6';
    if (ac === 'Commodities') return '#F59E0B';
    if (ac === 'Crypto') return '#00F299';
    return '#475569';
  };

  // Hardcode pre-calculated box partitions for responsive beauty
  const layouts = [
    { x: 0, y: 0, w: '55%', h: '60%', item: data[0] }, // Multi-Asset Trend
    { x: '55%', y: 0, w: '45%', h: '50%', item: data[1] }, // Vol Arb
    { x: 0, y: '60%', w: '35%', h: '40%', item: data[2] }, // Global Macro
    { x: '35%', y: '60%', w: '35%', h: '40%', item: data[3] }, // Equity L/S
    { x: '70%', y: '50%', w: '30%', h: '50%', item: data[4] }  // Crypto Momentum
  ];

  return (
    <div className="glass-panel p-6 rounded-2xl border border-terminal-grid h-full">
      <div className="flex items-center gap-2 mb-4 border-b border-terminal-grid pb-3">
        <Columns className="text-terminal-green h-5 w-5" />
        <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
          Portfolio Asset Class Treemap
        </span>
      </div>

      <div className="relative w-full overflow-hidden rounded-xl border border-terminal-grid bg-obsidian-light" style={{ height }}>
        {layouts.map((box, i) => {
          if (!box.item) return null;
          const bg = getAssetClassColor(box.item.asset_class);
          const border = getAssetClassBorder(box.item.asset_class);

          return (
            <div
              key={i}
              className="absolute p-3 flex flex-col justify-between transition-all duration-300 hover:brightness-125 border border-opacity-40"
              style={{
                left: box.x,
                top: box.y,
                width: box.w,
                height: box.h,
                backgroundColor: bg,
                borderColor: border
              }}
            >
              <div>
                <span className="font-mono text-[9px] uppercase tracking-wider block font-bold" style={{ color: border }}>
                  {box.item.asset_class}
                </span>
                <span className="font-semibold text-xs text-white block mt-1 leading-tight truncate">
                  {box.item.name}
                </span>
              </div>
              <div className="flex justify-between items-baseline mt-2">
                <span className="font-mono text-[10px] text-slate-500">Allocation</span>
                <span className="font-mono text-xs font-bold text-white leading-none">
                  {(box.item.weight * 100).toFixed(0)}%
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

interface WaterfallProps {
  data: { name: string; contribution: number }[];
}

export const RiskContributionWaterfall: React.FC<WaterfallProps> = ({ data }) => {
  const height = 240;
  
  // Calculate relative sizes for waterfall display
  const maxVal = Math.max(...data.map(d => d.contribution));
  
  return (
    <div className="glass-panel p-6 rounded-2xl border border-terminal-grid h-full">
      <div className="flex items-center gap-2 mb-4 border-b border-terminal-grid pb-3">
        <Percent className="text-terminal-green h-5 w-5" />
        <span className="font-mono text-sm font-bold text-white uppercase tracking-wider">
          Strategy Volatility Contribution
        </span>
      </div>
      
      <div className="flex flex-col gap-3 justify-center py-2" style={{ minHeight: height - 40 }}>
        {data.map((item, i) => {
          const percentage = (item.contribution / maxVal) * 100;
          const isDiversifier = item.name.includes("Volatility") || item.name.includes("Neutral");
          const barColor = isDiversifier ? "bg-terminal-green bg-opacity-80" : "bg-terminal-red bg-opacity-80";
          const borderClass = isDiversifier ? "border border-terminal-green border-opacity-35 shadow-neon_green" : "border border-terminal-red border-opacity-35 shadow-neon_red";

          return (
            <div key={i} className="flex flex-col gap-1">
              <div className="flex justify-between items-center text-xs font-mono">
                <span className="text-slate-300 font-semibold">{item.name}</span>
                <span className="text-slate-400 font-bold">{item.contribution.toFixed(4)} vol units</span>
              </div>
              <div className="w-full bg-obsidian border border-slate-800 h-6 rounded-md overflow-hidden relative">
                <div 
                  className={`h-full transition-all duration-1000 ${barColor} ${borderClass}`}
                  style={{ width: `${percentage}%` }}
                />
                <span className="absolute right-2 top-1/2 -translate-y-1/2 font-mono text-[9px] text-slate-500 font-medium">
                  {isDiversifier ? "Diversifier Offset" : "Risk Contributor"}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
