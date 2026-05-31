import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Float, ForeignKey, Date, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="Analyst")  # Admin, RiskManager, Analyst
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    portfolios = relationship("Portfolio", back_populates="owner", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

class Portfolio(Base):
    __tablename__ = "portfolios"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(String(1000), nullable=True)
    total_value = Column(Float, default=10000000.0)  # Default 10M USD
    created_at = Column(DateTime, default=datetime.utcnow)
    
    owner = relationship("User", back_populates="portfolios")
    strategies = relationship("Strategy", back_populates="portfolio", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="portfolio", cascade="all, delete-orphan")
    risk_metrics = relationship("RiskMetric", back_populates="portfolio", cascade="all, delete-orphan")

class Strategy(Base):
    __tablename__ = "strategies"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    portfolio_id = Column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    asset_class = Column(String(100), nullable=False)
    weight = Column(Float, default=0.2)  # Portfolio allocation weight (0.0 to 1.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    portfolio = relationship("Portfolio", back_populates="strategies")
    returns = relationship("DailyReturn", back_populates="strategy", cascade="all, delete-orphan")

class DailyReturn(Base):
    __tablename__ = "returns"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    strategy_id = Column(String(36), ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    daily_return = Column(Float, nullable=False)
    closing_price = Column(Float, nullable=False)
    
    strategy = relationship("Strategy", back_populates="returns")

class RiskMetric(Base):
    __tablename__ = "risk_metrics"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    portfolio_id = Column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, default=datetime.utcnow().date, index=True)
    var_historical = Column(Float, nullable=False)
    var_parametric = Column(Float, nullable=False)
    var_monte_carlo = Column(Float, nullable=False)
    expected_shortfall = Column(Float, nullable=False)
    sharpe_ratio = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    beta = Column(Float, nullable=False)
    metrics_json = Column(JSON, nullable=True)  # Store rolling indicators, ratios etc.
    
    portfolio = relationship("Portfolio", back_populates="risk_metrics")

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    portfolio_id = Column(String(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    metric_name = Column(String(100), nullable=False)
    severity = Column(String(50), default="INFO")  # CRITICAL, WARNING, INFO
    threshold_value = Column(Float, nullable=False)
    actual_value = Column(Float, nullable=False)
    message = Column(String(1000), nullable=False)
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    portfolio = relationship("Portfolio", back_populates="alerts")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(255), nullable=False)
    ip_address = Column(String(45), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="audit_logs")
