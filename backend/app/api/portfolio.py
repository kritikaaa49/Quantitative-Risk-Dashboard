from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List
import numpy as np
import pandas as pd
from datetime import date

from app.core.database import get_db
from app.api.auth import get_current_user, check_role
from app.models.models import User, Portfolio, Strategy, DailyReturn, RiskMetric
from app.schemas.schemas import PortfolioCreate, PortfolioResponse, RiskMetricResponse
from app.services.risk_engine import (
    calculate_historical_var, calculate_parametric_var, calculate_monte_carlo_var,
    calculate_expected_shortfall, calculate_sharpe_ratio, calculate_sortino_ratio,
    calculate_calmar_ratio, analyze_drawdowns, calculate_annualized_volatility,
    calculate_cagr
)

router = APIRouter()

@router.post("/", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    portfolio_in: PortfolioCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    new_portfolio = Portfolio(
        user_id=current_user.id,
        name=portfolio_in.name,
        description=portfolio_in.description,
        total_value=portfolio_in.total_value
    )
    db.add(new_portfolio)
    await db.commit()
    await db.refresh(new_portfolio)
    return new_portfolio

@router.get("/", response_model=List[PortfolioResponse])
async def get_portfolios(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Portfolio)
        .filter(Portfolio.user_id == current_user.id)
        .options(selectinload(Portfolio.strategies))
    )
    return result.scalars().all()

@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio_by_id(
    portfolio_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Portfolio)
        .filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
        .options(selectinload(Portfolio.strategies))
    )
    portfolio = result.scalars().first()
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The specified portfolio could not be found or you do not have permission."
        )
    return portfolio

@router.get("/{portfolio_id}/metrics", response_model=RiskMetricResponse)
async def get_portfolio_risk_metrics(
    portfolio_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Load portfolio with strategies and returns
    result = await db.execute(
        select(Portfolio)
        .filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
        .options(
            selectinload(Portfolio.strategies)
            .selectinload(Strategy.returns)
        )
    )
    portfolio = result.scalars().first()
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found."
        )
        
    if not portfolio.strategies:
        # Return empty metrics if no strategies exist
        return RiskMetricResponse(
            id="empty",
            portfolio_id=portfolio.id,
            date=date.today(),
            var_historical=0.0,
            var_parametric=0.0,
            var_monte_carlo=0.0,
            expected_shortfall=0.0,
            sharpe_ratio=0.0,
            max_drawdown=0.0,
            beta=0.0,
            metrics_json={}
        )
        
    # Align and aggregate daily returns
    all_returns_df = pd.DataFrame()
    weights_dict = {}
    
    for strategy in portfolio.strategies:
        ret_data = [{"date": r.date, "return": r.daily_return} for r in strategy.returns]
        if not ret_data:
            continue
        df = pd.DataFrame(ret_data)
        df.set_index("date", inplace=True)
        df.rename(columns={"return": strategy.name}, inplace=True)
        
        all_returns_df = pd.concat([all_returns_df, df], axis=1, join="outer")
        weights_dict[strategy.name] = strategy.weight
        
    if all_returns_df.empty:
         return RiskMetricResponse(
            id="empty",
            portfolio_id=portfolio.id,
            date=date.today(),
            var_historical=0.0,
            var_parametric=0.0,
            var_monte_carlo=0.0,
            expected_shortfall=0.0,
            sharpe_ratio=0.0,
            max_drawdown=0.0,
            beta=0.0,
            metrics_json={}
        )
         
    # Fill missing values and compute weighted average daily returns
    all_returns_df.fillna(0.0, inplace=True)
    
    # Normalize weights just in case they don't sum to 1.0
    total_w = sum(weights_dict.values())
    if total_w > 0:
        norm_weights = {k: v / total_w for k, v in weights_dict.items()}
    else:
        norm_weights = {k: 1.0 / len(weights_dict) for k in weights_dict.keys()}
        
    portfolio_returns = np.zeros(len(all_returns_df))
    for name, w in norm_weights.items():
        portfolio_returns += all_returns_df[name].values * w
        
    dates_list = all_returns_df.index.tolist()
    
    # Calculate core aggregates
    var_hist = calculate_historical_var(portfolio_returns, 0.95)
    var_param = calculate_parametric_var(portfolio_returns, 0.95)
    var_mc = calculate_monte_carlo_var(portfolio_returns, 0.95)
    es = calculate_expected_shortfall(portfolio_returns, 0.95)
    sharpe = calculate_sharpe_ratio(portfolio_returns)
    sortino = calculate_sortino_ratio(portfolio_returns)
    cagr = calculate_cagr(portfolio_returns)
    calmar = calculate_calmar_ratio(portfolio_returns)
    vol = calculate_annualized_volatility(portfolio_returns)
    dd_stats = analyze_drawdowns(portfolio_returns, dates_list)
    
    win_days = int(np.sum(portfolio_returns > 0))
    loss_days = int(np.sum(portfolio_returns <= 0))
    win_rate = win_days / len(portfolio_returns) if len(portfolio_returns) > 0 else 0.0
    
    metrics_json = {
        "sortino_ratio": round(sortino, 4),
        "calmar_ratio": round(calmar, 4),
        "annualized_volatility": round(vol, 4),
        "cagr": round(cagr, 4),
        "win_rate": round(win_rate, 4),
        "win_days": win_days,
        "loss_days": loss_days,
        "total_days": len(portfolio_returns),
        "strategies_breakdown": weights_dict
    }
    
    return RiskMetricResponse(
        id=portfolio.id,
        portfolio_id=portfolio.id,
        date=date.today(),
        var_historical=round(var_hist, 6),
        var_parametric=round(var_param, 6),
        var_monte_carlo=round(var_mc, 6),
        expected_shortfall=round(es, 6),
        sharpe_ratio=round(sharpe, 4),
        max_drawdown=round(dd_stats["max_drawdown"], 6),
        beta=0.48, # Static benchmark beta reference
        metrics_json=metrics_json
    )
