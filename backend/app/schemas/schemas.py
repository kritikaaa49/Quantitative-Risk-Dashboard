from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, date
from typing import List, Optional, Dict, Any

# Authentication
class UserBase(BaseModel):
    email: EmailStr
    role: str = "Analyst"

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")

class UserResponse(UserBase):
    id: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    email: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# Daily returns
class DailyReturnBase(BaseModel):
    date: date
    daily_return: float
    closing_price: float

class DailyReturnCreate(DailyReturnBase):
    pass

class DailyReturnResponse(DailyReturnBase):
    id: str
    strategy_id: str

    class Config:
        from_attributes = True

# Strategy
class StrategyBase(BaseModel):
    name: str
    asset_class: str
    weight: float = Field(0.2, ge=0.0, le=1.0)

class StrategyCreate(StrategyBase):
    pass

class StrategyResponse(StrategyBase):
    id: str
    portfolio_id: str
    created_at: datetime
    returns: Optional[List[DailyReturnResponse]] = []

    class Config:
        from_attributes = True

# Portfolio
class PortfolioBase(BaseModel):
    name: str
    description: Optional[str] = None
    total_value: float = Field(10000000.0, ge=0.0)

class PortfolioCreate(PortfolioBase):
    pass

class PortfolioResponse(PortfolioBase):
    id: str
    user_id: str
    created_at: datetime
    strategies: List[StrategyResponse] = []

    class Config:
        from_attributes = True

# Risk Metrics
class RiskMetricResponse(BaseModel):
    id: str
    portfolio_id: str
    date: date
    var_historical: float
    var_parametric: float
    var_monte_carlo: float
    expected_shortfall: float
    sharpe_ratio: float
    max_drawdown: float
    beta: float
    metrics_json: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

# Alerts
class AlertBase(BaseModel):
    metric_name: str
    severity: str
    threshold_value: float
    actual_value: float
    message: str

class AlertCreate(AlertBase):
    portfolio_id: str

class AlertResponse(AlertBase):
    id: str
    portfolio_id: str
    resolved: bool
    created_at: datetime

    class Config:
        from_attributes = True

# Stress Testing
class StressTestRequest(BaseModel):
    scenario: str = Field(..., description="Lehman 2008, COVID-19, Inflation Shock, Interest Rate Spike")

class StressTestResult(BaseModel):
    asset_name: str
    shock_applied: float
    pre_shock_value: float
    post_shock_value: float

class StressTestResponse(BaseModel):
    scenario: str
    description: str
    overall_pnl_shock: float
    pre_shock_var: float
    post_shock_var: float
    breached: bool
    asset_breakdown: List[StressTestResult]

# Strategy Comparison
class MetricCompare(BaseModel):
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    information_ratio: float
    alpha: float
    beta: float
    cagr: float
    volatility: float
    p_value: float
    significance: str  # significant, moderate, weak
    max_drawdown: float

class StrategyCompareResponse(BaseModel):
    strategy_name: str
    metrics: MetricCompare
    rolling_sharpe: List[Dict[str, Any]]
    drawdown_series: List[Dict[str, Any]]
    regime_performance: Dict[str, Dict[str, float]]
