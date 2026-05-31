# Core quantitative math calculations for strategy returns & portfolio risk metrics.
# Includes CAGR, Volatility, Sharpe, Sortino, Calmar, Alpha/Beta, VaR/Expected Shortfall, 
# and Sharpe t-significance checks.

import numpy as np
import pandas as pd
from scipy import stats
from typing import List, Dict, Any, Tuple
from datetime import date, datetime, timedelta


def calculate_cagr(returns: np.ndarray, periods_per_year: float = 252.0) -> float:
    """Calculate the Compound Annual Growth Rate."""
    if len(returns) == 0:
        return 0.0
    cum_ret = np.prod(1.0 + returns)
    years = len(returns) / periods_per_year
    if years == 0:
        return 0.0
    return float(cum_ret ** (1.0 / years) - 1.0)

def calculate_cagr_from_prices(prices: np.ndarray, periods_per_year: float = 252.0) -> float:
    """Calculate CAGR from a price series."""
    if len(prices) < 2:
        return 0.0
    years = len(prices) / periods_per_year
    return float((prices[-1] / prices[0]) ** (1.0 / years) - 1.0)

def calculate_annualized_volatility(returns: np.ndarray, periods_per_year: float = 252.0) -> float:
    """Calculate annualized standard deviation of returns."""
    if len(returns) < 2:
        return 0.0
    return float(np.std(returns, ddof=1) * np.sqrt(periods_per_year))

def calculate_sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.02, periods_per_year: float = 252.0) -> float:
    """Calculate annualized Sharpe Ratio."""
    if len(returns) < 2:
        return 0.0
    daily_rf = (1.0 + risk_free_rate) ** (1.0 / periods_per_year) - 1.0
    excess_returns = returns - daily_rf
    mean_excess = np.mean(excess_returns)
    std_excess = np.std(excess_returns, ddof=1)
    if std_excess == 0:
        return 0.0
    return float((mean_excess / std_excess) * np.sqrt(periods_per_year))

def calculate_sortino_ratio(returns: np.ndarray, risk_free_rate: float = 0.02, periods_per_year: float = 252.0) -> float:
    """Calculate annualized Sortino Ratio."""
    if len(returns) < 2:
        return 0.0
    daily_rf = (1.0 + risk_free_rate) ** (1.0 / periods_per_year) - 1.0
    excess_returns = returns - daily_rf
    downside_returns = excess_returns[excess_returns < 0]
    if len(downside_returns) < 2:
        return 0.0
    downside_std = np.std(downside_returns, ddof=1) * np.sqrt(periods_per_year)
    if downside_std == 0:
        return 0.0
    mean_excess = np.mean(excess_returns) * periods_per_year
    return float(mean_excess / downside_std)

def calculate_calmar_ratio(returns: np.ndarray, periods_per_year: float = 252.0) -> float:
    """Calculate Calmar Ratio."""
    if len(returns) < 2:
        return 0.0
    cagr = calculate_cagr(returns, periods_per_year)
    prices = np.cumprod(1.0 + returns)
    peaks = np.maximum.accumulate(prices)
    drawdowns = (prices - peaks) / peaks
    max_dd = np.min(drawdowns)
    if max_dd == 0:
        return 0.0
    return float(cagr / abs(max_dd))

def calculate_alpha_beta(returns: np.ndarray, benchmark_returns: np.ndarray, risk_free_rate: float = 0.02, periods_per_year: float = 252.0) -> Tuple[float, float]:
    """Calculate Alpha (annualized) and Beta against a benchmark."""
    if len(returns) < 2 or len(benchmark_returns) < 2:
        return 0.0, 1.0
    
    # Align lengths if different
    min_len = min(len(returns), len(benchmark_returns))
    r = returns[-min_len:]
    b = benchmark_returns[-min_len:]
    
    daily_rf = (1.0 + risk_free_rate) ** (1.0 / periods_per_year) - 1.0
    
    covariance = np.cov(r - daily_rf, b - daily_rf)
    cov_ab = covariance[0, 1]
    var_b = covariance[1, 1]
    
    if var_b == 0:
        return 0.0, 1.0
        
    beta = float(cov_ab / var_b)
    
    # Alpha = E[Rp] - Rf - Beta * (E[Rb] - Rf)
    mean_r = np.mean(r) * periods_per_year
    mean_b = np.mean(b) * periods_per_year
    annualized_rf = risk_free_rate
    
    alpha = float(mean_r - annualized_rf - beta * (mean_b - annualized_rf))
    return alpha, beta

def calculate_information_ratio(returns: np.ndarray, benchmark_returns: np.ndarray, periods_per_year: float = 252.0) -> float:
    """Calculate Information Ratio against a benchmark."""
    if len(returns) < 2 or len(benchmark_returns) < 2:
        return 0.0
    min_len = min(len(returns), len(benchmark_returns))
    active_returns = returns[-min_len:] - benchmark_returns[-min_len:]
    mean_active = np.mean(active_returns)
    tracking_error = np.std(active_returns, ddof=1)
    if tracking_error == 0:
        return 0.0
    return float((mean_active / tracking_error) * np.sqrt(periods_per_year))

def calculate_historical_var(returns: np.ndarray, confidence_level: float = 0.95) -> float:
    """
    Calculate Value at Risk using Historical Simulation.
    Note: Returns negative of the percentile to represent loss as a positive value.
    """
    if len(returns) == 0:
        return 0.0
    alpha = 1.0 - confidence_level
    # Using empirical distribution of returns over the lookback window.
    # No distributional assumptions are made, protecting against fat-tails natively.
    return float(-np.percentile(returns, alpha * 100))

def calculate_parametric_var(returns: np.ndarray, confidence_level: float = 0.95) -> float:
    """
    Calculate Value at Risk using Parametric method (Variance-Covariance).
    WARNING: Assumes log-normal distribution of returns. May underestimate tail risk
    under non-Gaussian regimes (e.g. kurtosis spikes).
    """
    if len(returns) < 2:
        return 0.0
    mu = np.mean(returns)
    sigma = np.std(returns, ddof=1)
    # Get critical value from standard normal PPF
    z = stats.norm.ppf(1.0 - confidence_level)
    return float(-(mu + z * sigma))

def calculate_monte_carlo_var(returns: np.ndarray, confidence_level: float = 0.95, simulations: int = 10000) -> float:
    """
    Calculate Value at Risk using Monte Carlo Simulation.
    Generates simulated return paths assuming standard Brownian motion.
    TODO: Add support for Student-t copula modeling to capture empirical fat tails better.
    """
    if len(returns) < 2:
        return 0.0
    mu = np.mean(returns)
    sigma = np.std(returns, ddof=1)
    # Generate randomized normal draws for return path projections
    sim_returns = np.random.normal(mu, sigma, size=simulations)
    alpha = 1.0 - confidence_level
    return float(-np.percentile(sim_returns, alpha * 100))

def calculate_expected_shortfall(returns: np.ndarray, confidence_level: float = 0.95) -> float:
    """Calculate Expected Shortfall (Conditional VaR)."""
    if len(returns) == 0:
        return 0.0
    hist_var = calculate_historical_var(returns, confidence_level)
    tail_returns = returns[returns <= -hist_var]
    if len(tail_returns) == 0:
        return float(hist_var)
    return float(-np.mean(tail_returns))

def run_sharpe_significance_test(returns: np.ndarray, risk_free_rate: float = 0.02, periods_per_year: float = 252.0) -> Dict[str, Any]:
    """
    Perform t-test on Sharpe Ratio significance.
    Returns t-stat, p-value, confidence intervals, and significance category.
    """
    N = len(returns)
    sr = calculate_sharpe_ratio(returns, risk_free_rate, periods_per_year)
    
    if N < 5:
        return {
            "sharpe_ratio": sr,
            "t_statistic": 0.0,
            "p_value": 1.0,
            "significance": "weak",
            "confidence_interval_low": 0.0,
            "confidence_interval_high": 0.0
        }
        
    # Standard Error of Sharpe Ratio (Lo, 2002)
    # SE = sqrt((1 + 0.5 * SR^2) / N) (adjusted to standard daily SR then annualized)
    daily_sr = sr / np.sqrt(periods_per_year)
    se_daily = np.sqrt((1.0 + 0.5 * daily_sr**2) / N)
    se_annual = se_daily * np.sqrt(periods_per_year)
    
    t_stat = sr / se_annual if se_annual != 0 else 0.0
    
    # Degrees of freedom = N - 1
    p_value = float(2.0 * (1.0 - stats.t.cdf(abs(t_stat), df=N-1)))
    
    # Confidence intervals
    margin = stats.t.ppf(0.975, df=N-1) * se_annual
    ci_low = float(sr - margin)
    ci_high = float(sr + margin)
    
    if p_value < 0.05:
        significance = "significant"
    elif p_value < 0.10:
        significance = "moderate"
    else:
        significance = "weak"
        
    return {
        "sharpe_ratio": float(sr),
        "t_statistic": float(t_stat),
        "p_value": float(p_value),
        "significance": significance,
        "confidence_interval_low": ci_low,
        "confidence_interval_high": ci_high
    }

def analyze_drawdowns(returns: np.ndarray, dates: List[date]) -> Dict[str, Any]:
    """
    Calculate maximum drawdown, drawdown curves, and identify worst 10 drawdowns.
    """
    if len(returns) == 0:
        return {"max_drawdown": 0.0, "worst_drawdowns": [], "drawdown_series": []}
    
    prices = np.cumprod(1.0 + returns)
    peaks = np.maximum.accumulate(prices)
    drawdowns = (prices - peaks) / peaks
    
    drawdown_series = []
    for i in range(len(prices)):
        drawdown_series.append({
            "date": dates[i].isoformat(),
            "price": float(prices[i]),
            "drawdown": float(drawdowns[i])
        })
        
    max_dd = float(np.min(drawdowns))
    
    # Identify individual drawdowns
    worst_drawdowns = []
    in_drawdown = False
    dd_start_idx = 0
    dd_peak_idx = 0
    
    for i in range(1, len(drawdowns)):
        if not in_drawdown and drawdowns[i] < 0:
            in_drawdown = True
            dd_start_idx = i - 1
            dd_peak_idx = i
        elif in_drawdown:
            if drawdowns[i] < drawdowns[dd_peak_idx]:
                dd_peak_idx = i
            
            if drawdowns[i] == 0 or i == len(drawdowns) - 1:
                # Recovered or end of series
                in_drawdown = False
                depth = float(drawdowns[dd_peak_idx])
                
                # Check that it's a real drawdown
                if depth < -0.001:
                    start_date = dates[dd_start_idx]
                    peak_date = dates[dd_peak_idx]
                    recovery_date = dates[i]
                    
                    duration_days = (recovery_date - start_date).days
                    peak_to_trough = (peak_date - start_date).days
                    trough_to_recovery = (recovery_date - peak_date).days
                    
                    worst_drawdowns.append({
                        "start_date": start_date.isoformat(),
                        "peak_date": peak_date.isoformat(),
                        "recovery_date": recovery_date.isoformat() if drawdowns[i] == 0 else "Active",
                        "depth": depth,
                        "duration_days": duration_days,
                        "trough_days": peak_to_trough,
                        "recovery_days": trough_to_recovery if drawdowns[i] == 0 else 0
                    })
                    
    # Sort worst drawdowns by depth
    worst_drawdowns.sort(key=lambda x: x["depth"])
    worst_10 = worst_drawdowns[:10]
    
    return {
        "max_drawdown": max_dd,
        "worst_drawdowns": worst_10,
        "drawdown_series": drawdown_series
    }

def analyze_regimes(returns: np.ndarray, dates: List[date], periods_per_year: float = 252.0) -> Dict[str, Any]:
    """
    Classify returns into market regimes based on price MA crosses (Bull/Bear) 
    and rolling volatility (High/Low Volatility).
    """
    if len(returns) < 50:
        # Not enough data for meaningful regime analysis
        return {
            "bull_mean": float(np.mean(returns)) if len(returns) > 0 else 0.0,
            "bear_mean": 0.0,
            "high_vol_mean": float(np.mean(returns)) if len(returns) > 0 else 0.0,
            "low_vol_mean": 0.0,
            "regime_series": []
        }
        
    prices = np.cumprod(1.0 + returns)
    df = pd.DataFrame({"return": returns, "price": prices}, index=dates)
    
    # Define simple moving averages
    df["MA_Fast"] = df["price"].rolling(window=min(20, len(returns)//3)).mean()
    df["MA_Slow"] = df["price"].rolling(window=min(50, len(returns)//2)).mean()
    df["Rolling_Vol"] = df["return"].rolling(window=20).std() * np.sqrt(periods_per_year)
    historical_vol = df["return"].std() * np.sqrt(periods_per_year)
    
    # Classify Bull/Bear
    df["Trend"] = np.where(df["MA_Fast"] >= df["MA_Slow"], "Bull", "Bear")
    
    # Classify Volatility
    df["Vol_Regime"] = np.where(df["Rolling_Vol"] > historical_vol, "High Vol", "Low Vol")
    
    # Compute averages by regime
    bull_mask = df["Trend"] == "Bull"
    bear_mask = df["Trend"] == "Bear"
    high_vol_mask = df["Vol_Regime"] == "High Vol"
    low_vol_mask = df["Vol_Regime"] == "Low Vol"
    
    bull_mean = float(df.loc[bull_mask, "return"].mean() * periods_per_year) if bull_mask.any() else 0.0
    bear_mean = float(df.loc[bear_mask, "return"].mean() * periods_per_year) if bear_mask.any() else 0.0
    high_vol_mean = float(df.loc[high_vol_mask, "return"].mean() * periods_per_year) if high_vol_mask.any() else 0.0
    low_vol_mean = float(df.loc[low_vol_mask, "return"].mean() * periods_per_year) if low_vol_mask.any() else 0.0
    
    regime_series = []
    for idx, row in df.iterrows():
        regime_series.append({
            "date": idx.isoformat(),
            "trend": row["Trend"],
            "volatility": row["Vol_Regime"],
            "return": float(row["return"])
        })
        
    return {
        "bull_mean": bull_mean,
        "bear_mean": bear_mean,
        "high_vol_mean": high_vol_mean,
        "low_vol_mean": low_vol_mean,
        "regime_series": regime_series
    }

def run_stress_test_scenario(scenario_name: str, assets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Run shock-based stress scenarios:
    - 2008 Financial Crisis
    - COVID Crash
    - Inflation shock
    - Interest rate spike
    """
    # Define shock matrices (asset_class mapping)
    # Shocks represent percentages (e.g. -0.30 means -30% drop)
    scenarios = {
        "Lehman 2008": {
            "description": "2008 Lehman collapse style liquidity lock and deep equity crash.",
            "Equity": -0.38,
            "Fixed Income": 0.08,
            "Commodities": -0.25,
            "Crypto": -0.50,
            "Cash": 0.0,
            "vol_multiplier": 2.2
        },
        "COVID-19 Crash": {
            "description": "March 2020 pandemic lockdown flash crash and massive volatility spike.",
            "Equity": -0.28,
            "Fixed Income": -0.02,
            "Commodities": -0.15,
            "Crypto": -0.35,
            "Cash": 0.0,
            "vol_multiplier": 2.5
        },
        "Inflation Shock": {
            "description": "Supply-chain driven stagflation, hurting equities and driving commodity runups.",
            "Equity": -0.18,
            "Fixed Income": -0.12,
            "Commodities": 0.45,
            "Crypto": -0.10,
            "Cash": -0.05,
            "vol_multiplier": 1.4
        },
        "Interest Rate Spike": {
            "description": "Rapid central bank tightening crashing long-duration bonds and tech stock valuations.",
            "Equity": -0.15,
            "Fixed Income": -0.22,
            "Commodities": -0.05,
            "Crypto": -0.30,
            "Cash": 0.05,
            "vol_multiplier": 1.6
        }
    }
    
    # Get active scenario or default to Lehman
    scen = scenarios.get(scenario_name, scenarios["Lehman 2008"])
    
    asset_results = []
    overall_pnl = 0.0
    pre_shock_var = 0.032  # Typical active daily VaR
    post_shock_var = pre_shock_var * scen["vol_multiplier"]
    
    total_val = sum(a["value"] for a in assets)
    if total_val == 0:
        total_val = 1.0 # Avoid division by zero
        
    for asset in assets:
        ac = asset.get("asset_class", "Equity")
        val = asset["value"]
        weight = val / total_val
        
        # Determine shock percentage for this asset class
        shock = scen.get(ac, -0.15)
        post_val = val * (1.0 + shock)
        pnl = post_val - val
        overall_pnl += pnl
        
        asset_results.append({
            "asset_name": asset["name"],
            "shock_applied": shock,
            "pre_shock_value": val,
            "post_shock_value": post_val
        })
        
    # Check if breached (say if PnL drops more than 15% of portfolio value)
    breached = abs(overall_pnl) > (total_val * 0.15)
    
    return {
        "scenario": scenario_name,
        "description": scen["description"],
        "overall_pnl_shock": overall_pnl,
        "pre_shock_var": pre_shock_var,
        "post_shock_var": post_shock_var,
        "breached": breached,
        "asset_breakdown": asset_results
    }
