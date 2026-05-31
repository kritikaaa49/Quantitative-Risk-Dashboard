from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List, Dict, Any
import numpy as np
import pandas as pd
from datetime import date

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import Portfolio, Strategy, DailyReturn
from app.schemas.schemas import StressTestRequest, StressTestResponse
from app.services.risk_engine import (
    calculate_historical_var, calculate_parametric_var, calculate_monte_carlo_var,
    calculate_expected_shortfall, run_stress_test_scenario
)

router = APIRouter()

@router.get("/portfolio-var/{portfolio_id}", status_code=status.HTTP_200_OK)
async def get_multi_confidence_var(
    portfolio_id: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Fetch portfolio and returns
    result = await db.execute(
        select(Portfolio)
        .filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
        .options(
            selectinload(Portfolio.strategies)
            .selectinload(Strategy.returns)
        )
    )
    portfolio = result.scalars().first()
    if not portfolio or not portfolio.strategies:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Portfolio or strategies not found."
        )

    # Align returns
    all_returns_df = pd.DataFrame()
    for strategy in portfolio.strategies:
        ret_data = [{"date": r.date, "return": r.daily_return} for r in strategy.returns]
        if not ret_data:
            continue
        df = pd.DataFrame(ret_data)
        df.set_index("date", inplace=True)
        df.rename(columns={"return": strategy.name}, inplace=True)
        all_returns_df = pd.concat([all_returns_df, df], axis=1, join="outer")
        
    if all_returns_df.empty:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No return records found.")
        
    all_returns_df.fillna(0.0, inplace=True)
    
    portfolio_returns = np.zeros(len(all_returns_df))
    for strategy in portfolio.strategies:
        if strategy.name in all_returns_df.columns:
            portfolio_returns += all_returns_df[strategy.name].values * strategy.weight

    # Compute VaR Matrix
    conf_levels = [0.90, 0.95, 0.99]
    var_matrix = {}
    
    for cl in conf_levels:
        var_matrix[str(int(cl * 100))] = {
            "historical": round(calculate_historical_var(portfolio_returns, cl), 6),
            "parametric": round(calculate_parametric_var(portfolio_returns, cl), 6),
            "monte_carlo": round(calculate_monte_carlo_var(portfolio_returns, cl), 6),
            "expected_shortfall": round(calculate_expected_shortfall(portfolio_returns, cl), 6)
        }
        
    return {
        "portfolio_id": portfolio_id,
        "confidence_levels": var_matrix
    }

@router.post("/stress-test/{portfolio_id}", response_model=StressTestResponse)
async def stress_test_portfolio(
    portfolio_id: str,
    request: StressTestRequest,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Fetch portfolio
    result = await db.execute(
        select(Portfolio)
        .filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
        .options(selectinload(Portfolio.strategies))
    )
    portfolio = result.scalars().first()
    if not portfolio or not portfolio.strategies:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found.")
        
    # Build list of active assets from strategies
    assets = []
    for strategy in portfolio.strategies:
        allocated_val = portfolio.total_value * strategy.weight
        assets.append({
            "name": strategy.name,
            "asset_class": strategy.asset_class,
            "value": allocated_val
        })
        
    # Run stress test scenario
    stress_results = run_stress_test_scenario(request.scenario, assets)
    return stress_results

@router.get("/correlation-matrix/{portfolio_id}", status_code=status.HTTP_200_OK)
async def get_correlation_matrix(
    portfolio_id: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Fetch strategies
    result = await db.execute(
        select(Portfolio)
        .filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
        .options(
            selectinload(Portfolio.strategies)
            .selectinload(Strategy.returns)
        )
    )
    portfolio = result.scalars().first()
    if not portfolio or not portfolio.strategies:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio or strategies not found.")
        
    # Align returns in pandas
    all_returns_df = pd.DataFrame()
    for strategy in portfolio.strategies:
        ret_data = [{"date": r.date, "return": r.daily_return} for r in strategy.returns]
        if not ret_data:
            continue
        df = pd.DataFrame(ret_data)
        df.set_index("date", inplace=True)
        df.rename(columns={"return": strategy.name}, inplace=True)
        all_returns_df = pd.concat([all_returns_df, df], axis=1, join="outer")
        
    if all_returns_df.empty:
        return []
        
    all_returns_df.fillna(0.0, inplace=True)
    
    # Calculate correlation matrix
    corr_df = all_returns_df.corr()
    
    # Format as node-link or matrix for visual network rendering
    # We will output nodes and edges with link weights (correlation strength)
    nodes = []
    edges = []
    
    cols = corr_df.columns.tolist()
    for i, col in enumerate(cols):
        # Find weight from portfolio
        strat = next((s for s in portfolio.strategies if s.name == col), None)
        weight = strat.weight if strat else 0.20
        asset_class = strat.asset_class if strat else "Equity"
        
        nodes.append({
            "id": col,
            "label": col,
            "weight": weight,
            "asset_class": asset_class
        })
        
        for j in range(i + 1, len(cols)):
            col2 = cols[j]
            corr_val = float(corr_df.loc[col, col2])
            edges.append({
                "source": col,
                "target": col2,
                "correlation": round(corr_val, 4)
            })
            
    return {
        "nodes": nodes,
        "edges": edges,
        "raw_matrix": corr_df.to_dict()
    }
