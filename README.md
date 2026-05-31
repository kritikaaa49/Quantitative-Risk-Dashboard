# Apex Risk Terminal 📈

An institutional-grade, high-fidelity **Quantitative Risk Intelligence Dashboard** built for real-time portfolio risk monitoring, stress-testing, and strategy comparison. Designed with a premium "Bloomberg Terminal meets modern fintech SaaS" glassmorphic UI, featuring dynamic SVG charts, real-time WebSocket tick simulations, and advanced financial math engines.

---

## 🚀 Key Platform Features

1. **Terminal Home:** Live updating tickers, Total NAV tracking, dynamic daily P&L flashes, and advanced real-time Value at Risk (VaR) / Expected Shortfall (ES) metrics.
2. **Interactive SVG Visualizations:**
   - **Correlation Network Topology:** Pure SVG physics-style network representation mapping strategy correlations (thick red represents positive risk, dotted green represents negative offsets).
   - **Asset Class Treemap:** Responsive nested allocations colored by class (Equity, Commodities, Crypto, Fixed Income).
   - **Volatility Contribution Waterfall:** Visual breakdown of positive risk drivers and negative diversification offsets.
3. **Strategy Compare:**
   - Multi-strategy ratio alignments (Sharpe, Sortino, Calmar, Alpha, Beta, CAGR, Volatility).
   - **Sharpe Significance t-Test:** Implements Student's t-distributions using Lo (2002) standard errors to display color-tagged statistical confidence (Significant [Green], Moderate [Yellow], Weak [Red]).
   - CSV strategy return timeseries uploads.
   - 30-Day Rolling Sharpe charts and Trend/Volatility Regime-segmented yield bar graphs.
4. **Stress Testing Engine:** Simulated shock matrix playground representing major historical events (Lehman 2008, COVID-19 Crash, Inflation Shocks, Rate Tightening) to project pre/post VaR shifts, asset-level breakdowns, and alert limits.
5. **Drawdown Decomposition:** Area charts tracking underwater curves alongside tables identifying start dates, troughs, recovery timelines, and active durations for the worst 10 historical events.
6. **Alert Center:** Severity-tagged warning/critical toast notifications with resolve handlers.

---

## 📐 Quantitative Ratios & Formulas

### Value at Risk (VaR)
At a confidence level $\alpha$ (e.g. 95%), given daily returns $R$:
- **Historical VaR:** 
  $$\text{VaR}_{\alpha}^{\text{Hist}} = -\text{Percentile}(R, 100(1-\alpha))$$
- **Parametric VaR:** Given mean $\mu$ and standard deviation $\sigma$ under standard normal distribution assumptions:
  $$\text{VaR}_{\alpha}^{\text{Param}} = -(\mu + Z_{1-\alpha} \sigma)$$
- **Monte Carlo VaR:** Generates 10,000 simulated geometric Brownian paths and extracts the percentile boundaries.

### Sharpe Significance t-Test
To test if strategy Sharpe ratio ($SR$) is statistically different from zero over $N$ days (Lo 2002):
$$t = \frac{SR}{\sqrt{(1 + 0.5 \times SR^2) / N}}$$
The $p$-value is derived using Student's t-distributions with $N-1$ degrees of freedom.

---

## 📂 Project Structure

```
project-one/
├── docker-compose.yml         # Container orchestrator
├── README.md                  # System manual
├── backend/
│   ├── Dockerfile             # Python backend recipe
│   ├── requirements.txt       # Scientific dependencies
│   ├── .env                   # Local settings
│   └── app/
│       ├── main.py            # App lifecycle & WebSocket gateways
│       ├── core/              # DB connections & security keys
│       ├── models/            # SQLAlchemy database schemas
│       ├── schemas/           # Pydantic validation frames
│       ├── api/               # API endpoints
│       └── services/          # Quant engines, WebSocket feeds, seeders
└── frontend/
    ├── Dockerfile             # Multi-stage production Nginx recipe
    ├── package.json           # Frontend dependencies
    ├── tailwind.config.js     # Glassmorphic obsidian styling themes
    ├── nginx.conf             # Production reverse proxy rules
    └── src/
        ├── index.css          # Real-time green/red blink animation rules
        ├── main.tsx           # Dom entry mount
        ├── App.tsx            # SPA shell & client-side Sandbox fallback
        └── components/        # Layout panels, KPIs, advanced SVG charts
```

---

## ⚡ Setup & Installation

### Option A: Standard Orchestration (Recommended)
Launch the complete platform with PostgreSQL, Redis, Uvicorn, and Nginx reverse proxies pre-wired:
```bash
docker-compose up --build
```
Once healthy, navigate to:
- **Frontend Dashboard:** [http://localhost](http://localhost)
- **FastAPI Core Docs (Swagger):** [http://localhost/api/docs](http://localhost/api/docs)

### Option B: Local Developer Boot (Standalone SQLite Fallback)
If you do not have Docker running, you can boot the platform locally. The backend will automatically detect that PostgreSQL is missing and gracefully fall back to a local SQLite database (`risk_dashboard.db`), auto-seeding a year of strategy returns on startup!

#### 1. Start Backend FastAPI Server:
```bash
cd backend
python -m venv venv
# On Windows
.\venv\Scripts\activate
# On macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

#### 2. Start Frontend React Server:
```bash
cd ../frontend
npm install
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) in your browser.

*Note: Clicking **"Launch SaaS Sandbox Mode"** on the login screen boots fully animated client-side mock loops. Useful for immediate, offline, zero-dependency testing!*

---

## 📝 Quant Engineering Diary & Architectural Trade-offs (by Kritika)

Throughout the development of the **Apex Risk Terminal**, several deep engineering challenges and architectural trade-offs were made to ensure institutional stability and clean quantitative execution. Below is a summary of the key design decisions:

### 1. Resilient Dynamic Database Failover Strategy
* **Hurdle:** Standard local docker-compose environments require active PostgreSQL configurations. During local testing/review sessions, reviewers often boot FastAPI standalone without running Docker, resulting in fatal connection crashes on startup.
* **Trade-off Decision:** Implemented a robust dynamic database interceptor inside the app lifecycle. Instead of allowing connection exceptions to crash Uvicorn, the handler catches the error, logs a warning, switches the global SQLAlchemy engine to SQLite, and dynamically seeds/configures the local schema (`risk_dashboard.db`). This ensures 100% startup success in offline/standalone environments.

### 2. SQLAlchemy 2.0 Strong Execution Typing
* **Hurdle:** Legacy database configurations passed raw SQL strings directly to SQLAlchemy's `.execute()` (e.g. executing PRAGMA settings on SQLite). In SQLAlchemy 2.0, this throws an `ObjectNotExecutableError` as raw strings are deprecated.
* **Trade-off Decision:** Rewrote the database configuration driver block to explicitly wrap all raw statement strings (like `"PRAGMA foreign_keys=ON"`) using SQLAlchemy's pre-compiled `text()` builder. This guarantees 100% compatibility with strict SQLAlchemy 2.0 typings.

### 3. Asynchronous Task Synchronization (FastAPI Lifespan)
* **Hurdle:** Managing multiple live WebSocket client connections and running asynchronous background market simulations without blocking the main event loop or leaking threads.
* **Trade-off Decision:** Adopted Starlette's modern `asynccontextmanager` `@app.lifespan` design. Background simulation routines (`market_feed_simulator`) are registered as active coroutines inside the FastAPI event loop on startup and safely cancelled/gathered on shutdown. This prevents "zombie tasks" and guarantees clean garbage collection.

### 4. Passlib & Bcrypt Version Downgrade
* **Hurdle:** The standard `passlib[bcrypt]` configuration depends on newer `bcrypt` libraries (`bcrypt>=4.0.0`) which raise a fatal `ValueError` for inputs longer than 72 bytes. This caused the auth router to crash when doing initial password verification checks.
* **Trade-off Decision:** Pinned the `bcrypt` dependency explicitly to `bcrypt==3.2.2` in `requirements.txt` to align with `passlib`'s internal wrap-bug detection routines and secure the authentication gateway without writing fragile custom hash wrappers.

### 5. Sharpe significance t-Test (Lo 2002)
* **Hurdle:** Standard financial dashboards simply report Sharpe ratios, which do not inform analysts whether the outperformance is statistically significant or merely the result of luck over a small sample window.
* **Trade-off Decision:** Integrated Andrew Lo's (2002) standard errors under Student's t-distributions. By computing explicit p-values, we dynamically categorize strategies into statistical groups (Significant, Moderate, Weak), presenting institutional users with robust confidence bounds.

---

## 🧪 Testing the Application

To ensure institutional stability, the platform supports both backend API validation and frontend component verification.

### 🐍 Backend Testing (FastAPI)

We recommend using **pytest** and **pytest-asyncio** to execute asynchronous integration tests and verify endpoint structures.

#### 1. Setup Test Environment:
Activate the virtual environment and install the scientific testing package suite:
```bash
cd backend
.\venv\Scripts\activate
pip install pytest pytest-asyncio httpx
```

#### 2. Run Test Suite:
Execute all backend tests by running:
```bash
pytest -v
```

#### 3. Writing Custom Endpoint Tests:
Create a file `backend/tests/test_api.py` and write asynchronous tests using `httpx.AsyncClient`:
```python
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"
```

#### 4. Verifying DB Fallback Behavior:
You can verify the database fallback behavior by simulating PostgreSQL connection failures. Simply run your backend with `DATABASE_URL` pointing to an unreachable host, and observe the logs confirming dynamic SQLite database generation and seeding.

---

### ⚛️ Frontend Testing (React & Vite)

Testing Vite-based React components is optimized using **Vitest** and **React Testing Library**.

#### 1. Setup Test Environment:
Navigate to the frontend directory and install testing libraries:
```bash
cd frontend
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom
```

#### 2. Configure Vitest:
Add a `"test"` script to `package.json`:
```json
"scripts": {
  ...
  "test": "vitest"
}
```

Configure `vite.config.ts` to include a test environment:
```typescript
/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
  },
});
```

#### 3. Run Test Suite:
```bash
npm run test
```

---

### 📡 WebSocket & Sandbox Testing (Manual)

1. **SaaS Sandbox Mode:** Clicking **"Launch SaaS Sandbox Mode"** on the login screen runs fully animated client-side mock loops. Useful for immediate, offline UI checks and component behavior validation.
2. **WebSocket Live Feed:** You can test the real-time simulation connection by opening your browser's Developer Tools Console, navigating to the Network tab, opening the `ws` connection, and verifying active incoming JSON messages from the `/ws` feed.

---

## 🚢 Future Production Deployment

To transition the **Apex Risk Terminal** from local development to an enterprise-grade cloud environment, we recommend the following deployment architecture:

```mermaid
graph TD
    Client[Client Browser] -->|HTTPS / WSS| ALB[AWS Application Load Balancer / SSL Termination]
    ALB -->|Port 80| FE[Frontend Nginx Container]
    ALB -->|Port 8000| BE[Backend FastAPI ECS Service]
    BE -->|Async Write/Read| DB[(AWS RDS PostgreSQL)]
    BE -->|Pub/Sub & Session Cache| Redis[(AWS ElastiCache for Redis)]
```

### 1. Production Architecture Overview
- **DNS & Routing:** Route 53 pointing to an **AWS Application Load Balancer (ALB)** with an attached SSL Certificate (managed via ACM) to terminate HTTPS/WSS connections.
- **Frontend Layer:** React SPA static bundle served via a multi-stage **Nginx** container deployed to **AWS ECS (Fargate)** or **GCP Cloud Run**.
- **Backend Service Layer:** FastAPI instances running inside Docker containers on ECS Fargate, scaling horizontally based on CPU/Memory load.

### 2. Managed Database & Cache Setup
- **PostgreSQL:** Provision a multi-AZ **AWS RDS PostgreSQL** instance to replace the SQLite fallback. Set `DATABASE_URL` in the production environment settings.
- **Redis Cache:** Setup **AWS ElastiCache for Redis** for high-throughput state caching and WebSocket pub/sub message synchronization across multiple backend container instances.

### 3. Continuous Integration & Continuous Deployment (CI/CD)
Configure **GitHub Actions** workflows to automate testing, building, and deployment:
1. **Lint & Test:** Run python and vitest test suites automatically on every pull request.
2. **Containerize:** Build multi-platform Docker images and push them to **Amazon ECR** or **Google Artifact Registry** upon merges to `main`.
3. **Rolling Deploy:** Trigger a zero-downtime rolling update on ECS Fargate / Cloud Run to pull the new container images and perform health checks before routing production traffic.

