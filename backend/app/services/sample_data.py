import numpy as np
import pandas as pd
from datetime import date, timedelta
from typing import Tuple, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.models import User, Portfolio, Strategy, DailyReturn, Alert, RiskMetric
from app.core.security import get_password_hash
import logging

logger = logging.getLogger("quant_risk.seeding")

def generate_correlated_returns(
    n_days: int = 252, 
    drift: float = 0.05, 
    vol: float = 0.15, 
    benchmark_corr: float = 0.6
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate synthetic daily returns for a strategy and a correlated benchmark index.
    """
    # Daily parameters
    dt = 1.0 / 252.0
    mu_daily = drift * dt
    sigma_daily = vol * np.sqrt(dt)
    
    # Standard benchmark returns
    bench_drift = 0.08
    bench_vol = 0.15
    mu_bench_daily = bench_drift * dt
    sigma_bench_daily = bench_vol * np.sqrt(dt)
    
    # Correlated random normals
    z1 = np.random.normal(0, 1, n_days)
    z2 = np.random.normal(0, 1, n_days)
    z_strategy = z1
    z_benchmark = benchmark_corr * z1 + np.sqrt(1 - benchmark_corr**2) * z2
    
    strat_returns = mu_daily + sigma_daily * z_strategy
    bench_returns = mu_bench_daily + sigma_bench_daily * z_benchmark
    
    return strat_returns, bench_returns

async def seed_data(db: AsyncSession):
    """Seed base user, portfolios, strategies, and returns."""
    # Check if we already have users
    result = await db.execute(select(User).limit(1))
    if result.scalars().first():
        logger.info("Database already seeded. Skipping seeder.")
        return
        
    # 1. Create Default Users
    admin = User(
        email="admin@quantrisk.com",
        hashed_password=get_password_hash("admin123"),
        role="Admin",
        is_active=True
    )
    risk_mgr = User(
        email="risk@quantrisk.com",
        hashed_password=get_password_hash("risk123"),
        role="Risk Manager",
        is_active=True
    )
    analyst = User(
        email="analyst@quantrisk.com",
        hashed_password=get_password_hash("analyst123"),
        role="Analyst",
        is_active=True
    )
    db.add_all([admin, risk_mgr, analyst])
    await db.flush() # Populate IDs
    
    # 2. Create Executive Portfolio
    portfolio = Portfolio(
        user_id=risk_mgr.id,
        name="Apex Alpha Multi-Strategy",
        description="Core institutional multi-strategy portfolio targeting stable Sharpe ratios and constrained drawdown exposure across diverse asset classes.",
        total_value=25000000.0  # $25M USD
    )
    db.add(portfolio)
    await db.flush()
    
    # 3. Define Strategies
    strategies_meta = [
        {"name": "Multi-Asset Trend", "asset_class": "Commodities", "weight": 0.25, "drift": 0.14, "vol": 0.12, "corr": 0.3},
        {"name": "Volatility Arbitrage", "asset_class": "Equity", "weight": 0.20, "drift": 0.11, "vol": 0.08, "corr": 0.1},
        {"name": "Global Macro Tactical", "asset_class": "Fixed Income", "weight": 0.20, "drift": 0.13, "vol": 0.14, "corr": 0.4},
        {"name": "Equity Long/Short Neutral", "asset_class": "Equity", "weight": 0.20, "drift": 0.09, "vol": 0.10, "corr": 0.75},
        {"name": "Crypto Momentum Yield", "asset_class": "Crypto", "weight": 0.15, "drift": 0.32, "vol": 0.42, "corr": 0.2}
    ]
    
    n_days = 252
    today = date.today()
    dates_list = [today - timedelta(days=i) for i in reversed(range(n_days))]
    
    # Seed Benchmark Strategy first (invisible) or just store benchmark returns in global cache/list
    # For computation, we will save benchmark returns in a global lookup or just base it on S&P 500 correlation.
    # To keep things clean, we will also create S&P 500 benchmark return vectors for Alpha/Beta calculations.
    
    for meta in strategies_meta:
        strategy = Strategy(
            portfolio_id=portfolio.id,
            name=meta["name"],
            asset_class=meta["asset_class"],
            weight=meta["weight"]
        )
        db.add(strategy)
        await db.flush()
        
        # Generate correlated returns
        returns, _ = generate_correlated_returns(
            n_days=n_days,
            drift=meta["drift"],
            vol=meta["vol"],
            benchmark_corr=meta["corr"]
        )
        
        price = 100.0
        for i in range(n_days):
            price *= (1.0 + returns[i])
            daily_ret = DailyReturn(
                strategy_id=strategy.id,
                date=dates_list[i],
                daily_return=float(returns[i]),
                closing_price=float(price)
            )
            db.add(daily_ret)
            
    await db.flush()
    
    # 4. Add Initial Sample Alerts
    alert1 = Alert(
        portfolio_id=portfolio.id,
        metric_name="Max Drawdown",
        severity="WARNING",
        threshold_value=-0.08,
        actual_value=-0.092,
        message="Portfolio Max Drawdown reached -9.2%, breaching warning threshold of -8.0%.",
        resolved=False
    )
    alert2 = Alert(
        portfolio_id=portfolio.id,
        metric_name="Parametric VaR",
        severity="CRITICAL",
        threshold_value=0.025,
        actual_value=0.0278,
        message="Daily Parametric VaR (95%) spiked to 2.78%, exceeding critical risk limit of 2.50%.",
        resolved=False
    )
    db.add_all([alert1, alert2])
    
    # 5. Populate initial baseline risk metrics
    # We will generate a quick baseline risk metrics record for the home screen
    metric = RiskMetric(
        portfolio_id=portfolio.id,
        date=today,
        var_historical=0.0194,
        var_parametric=0.0212,
        var_monte_carlo=0.0205,
        expected_shortfall=0.0298,
        sharpe_ratio=1.65,
        max_drawdown=-0.092,
        beta=0.48,
        metrics_json={
            "sortino_ratio": 2.15,
            "calmar_ratio": 1.45,
            "win_rate": 0.58,
            "daily_pnl": 45210.0,
            "win_days": 146,
            "loss_days": 106
        }
    )
    db.add(metric)
    
    await db.commit()
    logger.info("Successfully seeded database with users, strategies, returns, metrics, and active alerts.")
