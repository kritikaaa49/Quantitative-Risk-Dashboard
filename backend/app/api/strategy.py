from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
import pandas as pd
import numpy as np
import io
from datetime import date, datetime

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import Portfolio, Strategy, DailyReturn
from app.schemas.schemas import StrategyResponse, StrategyCompareResponse, MetricCompare
from app.services.risk_engine import (
    calculate_sharpe_ratio, calculate_sortino_ratio, calculate_calmar_ratio,
    calculate_information_ratio, calculate_alpha_beta, calculate_annualized_volatility,
    calculate_cagr, run_sharpe_significance_test, analyze_drawdowns, analyze_regimes
)

router = APIRouter()

@router.post("/upload", response_model=StrategyResponse, status_code=status.HTTP_201_CREATED)
async def upload_strategy(
    portfolio_id: str = Form(...),
    name: str = Form(...),
    asset_class: str = Form(...),
    weight: float = Form(...),
    file: UploadFile = File(...),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify portfolio ownership
    port_result = await db.execute(
        select(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
    )
    portfolio = port_result.scalars().first()
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The target portfolio was not found or you lack access permissions."
        )

    # Read CSV file
    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not parse CSV file. Ensure it is a valid CSV format: {e}"
        )

    # Normalize column names
    df.columns = [c.strip().lower() for c in df.columns]
    
    # Identify Date column
    date_col = None
    for col in ["date", "timestamp", "time", "day"]:
        if col in df.columns:
            date_col = col
            break
            
    # Identify Return or Price column
    ret_col = None
    price_col = None
    for col in ["return", "daily_return", "yield", "change", "ret"]:
        if col in df.columns:
            ret_col = col
            break
    for col in ["price", "close", "closing_price", "value", "nav"]:
        if col in df.columns:
            price_col = col
            break
            
    if not date_col:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV must contain a date column (named 'Date', 'Timestamp', etc.)"
        )
        
    if not ret_col and not price_col:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV must contain either a returns column (e.g. 'return') or a price column (e.g. 'price')"
        )

    # Parse dates
    try:
        df[date_col] = pd.to_datetime(df[date_col]).dt.date
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to parse date formats. Use standard formats like YYYY-MM-DD."
        )

    df.sort_values(by=date_col, inplace=True)
    df.dropna(subset=[date_col], inplace=True)

    # Calculate returns if only price was provided
    if not ret_col and price_col:
        df["calculated_return"] = df[price_col].pct_change().fillna(0.0)
        ret_col = "calculated_return"
        if "close" not in df.columns:
            df["close"] = df[price_col]
    elif ret_col and not price_col:
        # Calculate synthetic price from returns starting at 100
        cum_prices = [100.0]
        for ret in df[ret_col].values[1:]:
            cum_prices.append(cum_prices[-1] * (1.0 + ret))
        df["close"] = cum_prices
    else:
        df["close"] = df[price_col]

    # Create new strategy
    new_strategy = Strategy(
        portfolio_id=portfolio_id,
        name=name,
        asset_class=asset_class,
        weight=weight
    )
    db.add(new_strategy)
    await db.flush() # populate ID

    # Bulk insert DailyReturns
    daily_returns_objs = []
    for _, row in df.iterrows():
        daily_returns_objs.append(
            DailyReturn(
                strategy_id=new_strategy.id,
                date=row[date_col],
                daily_return=float(row[ret_col]),
                closing_price=float(row["close"])
            )
        )
    db.add_all(daily_returns_objs)
    await db.commit()
    await db.refresh(new_strategy)
    
    return new_strategy

@router.get("/", response_model=List[StrategyResponse])
async def list_strategies(
    portfolio_id: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify portfolio access
    port_result = await db.execute(
        select(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
    )
    if not port_result.scalars().first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found.")
        
    result = await db.execute(
        select(Strategy)
        .filter(Strategy.portfolio_id == portfolio_id)
        .options(selectinload(Strategy.returns))
    )
    return result.scalars().all()

@router.post("/compare", response_model=List[StrategyCompareResponse])
async def compare_strategies(
    strategy_ids: List[str],
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if len(strategy_ids) == 0:
        return []
        
    # Fetch all strategies with returns
    result = await db.execute(
        select(Strategy)
        .filter(Strategy.id.in_(strategy_ids))
        .options(selectinload(Strategy.returns))
    )
    strategies = result.scalars().all()
    
    if len(strategies) != len(strategy_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more specified strategy IDs were not found."
        )
        
    # We will generate a mock benchmark series to align and run Alpha/Beta against (or just use one strategy as index)
    # S&P 500 drift 8%, vol 15%
    n_days = 252
    bench_returns = np.random.normal(0.0003, 0.009, n_days)
    
    comparisons = []
    
    for strategy in strategies:
        ret_data = [{"date": r.date, "return": r.daily_return, "price": r.closing_price} for r in strategy.returns]
        if not ret_data:
            continue
            
        df = pd.DataFrame(ret_data)
        df.sort_values(by="date", inplace=True)
        
        returns_arr = df["return"].values
        dates_list = df["date"].tolist()
        
        if len(returns_arr) < 5:
            continue
            
        # Calculate core performance
        sharpe = calculate_sharpe_ratio(returns_arr)
        sortino = calculate_sortino_ratio(returns_arr)
        calmar = calculate_calmar_ratio(returns_arr)
        vol = calculate_annualized_volatility(returns_arr)
        cagr = calculate_cagr(returns_arr)
        
        # Calculate Alpha/Beta and Information Ratio relative to synthetic benchmark
        alpha, beta = calculate_alpha_beta(returns_arr, bench_returns)
        info_ratio = calculate_information_ratio(returns_arr, bench_returns)
        
        # Sharpe Significance t-Test
        t_test = run_sharpe_significance_test(returns_arr)
        
        # Drawdowns
        dd_data = analyze_drawdowns(returns_arr, dates_list)
        
        # Regimes
        regime_data = analyze_regimes(returns_arr, dates_list)
        
        # Calculate Rolling 30-day Sharpe ratio
        rolling_sharpe = []
        window = 30
        for i in range(window, len(returns_arr)):
            sub_rets = returns_arr[i - window : i]
            sub_sr = calculate_sharpe_ratio(sub_rets)
            rolling_sharpe.append({
                "date": dates_list[i].isoformat(),
                "sharpe": round(sub_sr, 4)
            })
            
        # Structure regime averages
        reg_perf = {
            "market_trend": {
                "Bull": round(regime_data["bull_mean"], 4),
                "Bear": round(regime_data["bear_mean"], 4)
            },
            "volatility": {
                "High Vol": round(regime_data["high_vol_mean"], 4),
                "Low Vol": round(regime_data["low_vol_mean"], 4)
            }
        }
        
        # Compile response
        metrics = MetricCompare(
            sharpe_ratio=round(sharpe, 4),
            sortino_ratio=round(sortino, 4),
            calmar_ratio=round(calmar, 4),
            information_ratio=round(info_ratio, 4),
            alpha=round(alpha, 4),
            beta=round(beta, 4),
            cagr=round(cagr, 4),
            volatility=round(vol, 4),
            p_value=round(t_test["p_value"], 6),
            significance=t_test["significance"],
            max_drawdown=round(dd_data["max_drawdown"], 4)
        )
        
        comparisons.append(StrategyCompareResponse(
            strategy_name=strategy.name,
            metrics=metrics,
            rolling_sharpe=rolling_sharpe,
            drawdown_series=[{"date": d["date"], "drawdown": round(d["drawdown"] * 100, 4)} for d in dd_data["drawdown_series"]],
            regime_performance=reg_perf
        ))
        
    return comparisons
