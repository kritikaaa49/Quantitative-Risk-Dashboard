import asyncio
import json
import random
from datetime import datetime
from typing import List, Dict, Set
from fastapi import WebSocket
import logging

logger = logging.getLogger("quant_risk.market_feed")

class ConnectionManager:
    def __init__(self):
        # Store active WebSocket connections
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Remaining: {len(self.active_connections)}")

    async def broadcast(self, message: str):
        # Gather all dead connections to clean up
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                dead_connections.append(connection)
                
        for conn in dead_connections:
            self.disconnect(conn)

manager = ConnectionManager()

# Active simulation parameters
strategies_prices = {
    "Multi-Asset Trend": {"price": 105.42, "daily_pnl": 12500.0, "base_vol": 0.12},
    "Volatility Arbitrage": {"price": 112.80, "daily_pnl": 8300.0, "base_vol": 0.08},
    "Global Macro Tactical": {"price": 98.15, "daily_pnl": -3100.0, "base_vol": 0.14},
    "Equity Long/Short Neutral": {"price": 101.95, "daily_pnl": 4200.0, "base_vol": 0.10},
    "Crypto Momentum Yield": {"price": 145.60, "daily_pnl": 48200.0, "base_vol": 0.42}
}

portfolio_value = 25000000.0
initial_portfolio_value = 25000000.0

async def market_feed_simulator():
    """
    Infinite loop running in the background generating stochastic market ticks
    and broadcasting them over WebSockets to represent a live trading desk environment.
    """
    global portfolio_value
    logger.info("Starting WebSocket Real-time Market Feed Simulator.")
    
    while True:
        try:
            # Sleep 1 second between updates
            await asyncio.sleep(1.0)
            
            if not manager.active_connections:
                continue
                
            tick_data = []
            portfolio_daily_change = 0.0
            
            for name, data in strategies_prices.items():
                vol = data["base_vol"]
                # Stochastic walk using a normal draw
                shock = random.normalvariate(0.0001, vol / np.sqrt(252 * 28800)) # tiny intraday ticks
                
                old_price = data["price"]
                new_price = old_price * (1.0 + shock)
                pct_change = (new_price - old_price) / old_price
                
                # Update daily PnL
                strat_weight = 0.20 # Simple average weight for live feedback
                if name == "Multi-Asset Trend": strat_weight = 0.25
                elif name == "Crypto Momentum Yield": strat_weight = 0.15
                
                asset_allocated = portfolio_value * strat_weight
                pnl_change = asset_allocated * pct_change
                data["daily_pnl"] += pnl_change
                data["price"] = new_price
                
                portfolio_daily_change += data["daily_pnl"]
                
                tick_data.append({
                    "strategy_name": name,
                    "price": round(new_price, 4),
                    "change_pct": round(pct_change * 100, 4),
                    "daily_pnl": round(data["daily_pnl"], 2),
                    "volatility": round(vol + random.uniform(-0.01, 0.01), 4) # dynamic noise
                })
            
            # Calculate composite portfolio metrics
            current_portfolio_value = initial_portfolio_value + portfolio_daily_change
            daily_var = 0.0212 + random.uniform(-0.0005, 0.0005)
            daily_es = daily_var * 1.4
            
            payload = {
                "timestamp": datetime.utcnow().isoformat(),
                "portfolio_value": round(current_portfolio_value, 2),
                "daily_pnl": round(portfolio_daily_change, 2),
                "daily_pnl_pct": round((portfolio_daily_change / initial_portfolio_value) * 100, 4),
                "portfolio_var": round(daily_var * 100, 4),
                "expected_shortfall": round(daily_es * 100, 4),
                "strategies": tick_data
            }
            
            await manager.broadcast(json.dumps(payload))
            
        except asyncio.CancelledError:
            logger.info("WebSocket Simulator task cancelled.")
            break
        except Exception as e:
            logger.error(f"Error in WebSocket simulator: {e}")
            await asyncio.sleep(5.0) # wait before retrying

import numpy as np # Import locally if needed, although it should be in global imports.
# Let's ensure np is defined. We will import numpy inside the module to be completely safe.
