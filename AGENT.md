# AGENT.md — Muqeem (مُقيِّم) — Enterprise Financial Engine
> **Version:** 2.0 — Full rewrite. API-first. Enterprise B2B. Zero-Data Retention.
> **This file is the single source of truth for all AI coding agents (Claude Code, OpenAI Codex).**
> Previous v1 (B2C PWA) is fully deprecated. Do not reference it.

---

## 0. How to Read This File

Every section is prefixed with a tag so agents can jump to the right context:
- `[ARCH]` — Architecture & folder structure
- `[STACK]` — Technology choices and pinned versions
- `[DOMAIN]` — Financial models and formulas (DO NOT change without approval)
- `[SECURITY]` — Zero-Data Retention, auth, compliance rules
- `[TASK]` — Concrete implementation tasks ordered by phase
- `[API]` — Endpoint contracts, request/response schemas
- `[RULE]` — Hard rules the agent must never violate
- `[TEST]` — Testing requirements per module
- `[BILLING]` — Pricing tiers, rate limiting, metering

---

## 1. [ARCH] Project Architecture

### 1.1 System Overview

```
Muqeem is an API-first Financial Computation Engine.
It receives numbers → computes → returns results → stores NOTHING sensitive.

External Integrators (ERP, Core Banking, Consulting Platforms)
        │
        ▼
  [Nginx — TLS termination + proxy rate limiting]
        │
        ▼
  [FastAPI — Muqeem Engine v1]
   ├── Module: Credit Risk          (Altman Z, Sherwood)
   ├── Module: Feasibility & CapEx  (NPV, IRR, PI, Payback)
   ├── Module: Islamic Finance      (Murabaha, Musharakah)
   ├── Module: Cost Accounting      (CVP, Variance, Overhead)
   ├── Module: Financial Markets    (CAPM, Sharpe, Treynor)
   └── Module: Project Management   (PERT)
        │
        ├── [Redis — Rate limiting counters + API key cache]
        │
        └── [PostgreSQL — Tenants, API Keys (hashed), Usage Logs ONLY]
                         (NO client financial data ever written here)
```

### 1.2 Folder Structure

```
muqeem/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI entry point, middleware registration
│   │   ├── core/
│   │   │   ├── config.py               # pydantic-settings — all config from env vars
│   │   │   ├── security.py             # API key generation, SHA-256 hashing, validation
│   │   │   ├── rate_limiter.py         # Redis sliding window rate limiter
│   │   │   ├── audit_logger.py         # Logs request metadata ONLY — NEVER payload
│   │   │   └── exceptions.py           # Global exception handlers → safe error responses
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── router.py           # Aggregates all module routers
│   │   │       ├── auth.py             # API key issuance & tenant management
│   │   │       ├── credit_risk.py      # Altman Z-Score, Sherwood endpoints
│   │   │       ├── feasibility.py      # NPV, IRR, PI, Payback endpoints
│   │   │       ├── islamic.py          # Murabaha, Musharakah endpoints
│   │   │       ├── cost_accounting.py  # CVP, Variance, Overhead endpoints
│   │   │       ├── financial_markets.py# CAPM, Sharpe, Treynor endpoints
│   │   │       └── project_mgmt.py     # PERT endpoints
│   │   ├── engines/                    # PURE FUNCTIONS ONLY — no DB, no HTTP, no side effects
│   │   │   ├── credit_risk.py
│   │   │   ├── feasibility.py
│   │   │   ├── islamic_finance.py
│   │   │   ├── cost_accounting.py
│   │   │   ├── financial_markets.py
│   │   │   └── project_mgmt.py
│   │   ├── schemas/                    # Pydantic v2 request + response models per module
│   │   │   ├── credit_risk.py
│   │   │   ├── feasibility.py
│   │   │   ├── islamic.py
│   │   │   ├── cost_accounting.py
│   │   │   ├── financial_markets.py
│   │   │   └── project_mgmt.py
│   │   ├── models/                     # SQLAlchemy ORM — tenants & billing ONLY
│   │   │   ├── tenant.py               # Tenant (org), API keys (hashed), plan tier
│   │   │   └── usage_log.py            # Request metadata: tenant_id, module, timestamp, latency
│   │   ├── services/
│   │   │   ├── billing.py              # Metering, quota enforcement, overage tracking
│   │   │   └── tenant.py               # Tenant CRUD, API key lifecycle
│   │   └── db/
│   │       ├── session.py              # SQLAlchemy async session factory
│   │       └── migrations/             # Alembic migrations
│   ├── tests/
│   │   ├── test_engines/               # Pure unit tests — 100% coverage required
│   │   ├── test_api/                   # Integration tests — authenticated API calls
│   │   └── conftest.py
│   ├── pyproject.toml
│   ├── .env.example
│   └── Dockerfile
│
├── dashboard/                          # Next.js PWA — secondary product, built AFTER API stable
│   ├── app/
│   │   ├── (auth)/
│   │   ├── dashboard/                  # Usage stats, quota charts
│   │   ├── playground/                 # Live API playground per module
│   │   └── billing/                    # Plan management
│   ├── messages/
│   │   ├── ar.json                     # Arabic (PRIMARY)
│   │   └── en.json                     # English
│   └── Dockerfile
│
├── infra/
│   ├── docker-compose.yml              # Local: API + PostgreSQL + Redis
│   ├── docker-compose.prod.yml
│   └── nginx/
│       └── nginx.conf                  # TLS termination + rate limit backup
│
├── docs/
│   ├── postman/muqeem.json             # Postman collection — all endpoints
│   └── quickstart.md                   # "First API call in 5 minutes"
│
└── AGENT.md                            # ← This file
```

### 1.3 Critical Design Pattern

```
HTTP Request
  → Nginx (TLS + proxy rate limit)
  → FastAPI middleware: [Auth] → [Rate Limit] → [Quota Check]
  → Route handler
  → Service layer
  → Engine (pure function — math only)
  → Response schema (Pydantic)
  → Audit Logger (metadata only — NO payload)
  → HTTP Response
```

**The `engines/` layer is the core product.** Pure Python math. Zero I/O. Fully testable without any mocking.

---

## 2. [STACK] Technology Stack

### Backend (Primary Product)
| Concern | Choice | Version | Reason |
|---|---|---|---|
| Language | Python | 3.12+ | NumPy/SciPy ecosystem |
| Framework | FastAPI | 0.111+ | Async, OpenAPI auto-gen, Pydantic-native |
| Validation | Pydantic v2 | 2.x | Strict mode, zero-cost validation |
| ORM | SQLAlchemy async | 2.0+ | Async sessions for high throughput |
| Migrations | Alembic | latest | Schema versioning |
| Database | PostgreSQL | 16 | Tenants + billing metadata ONLY |
| Cache / Rate Limit | Redis | 7 | Sliding window counters, key cache |
| Math | NumPy + SciPy | latest | Numerical computation, Brent's method |
| Auth | API Keys (SHA-256) | — | B2B industry standard |
| Server | Uvicorn + Gunicorn | latest | Production ASGI |
| Testing | Pytest + httpx async | latest | Full async test support |
| Type Check | mypy (strict) | latest | Zero type errors enforced |
| Linting | Ruff | latest | Fast, comprehensive |

### Dashboard (Secondary — Built in Phase 5)
| Concern | Choice |
|---|---|
| Framework | Next.js 14 App Router PWA |
| Language | TypeScript 5+ |
| Styling | Tailwind CSS + shadcn/ui |
| i18n | next-intl (ar primary, en secondary) |
| Charts | Recharts |

### Infrastructure
| Concern | Choice |
|---|---|
| Container | Docker + Docker Compose |
| Reverse Proxy | Nginx (TLS 1.2+, HSTS) |
| Monitoring | Prometheus + Grafana |
| Secrets | Environment variables ONLY |

---

## 3. [SECURITY] Zero-Data Retention Policy

> [RULE] This is the most critical section. Every line of code must comply.

### Core Principle
**Muqeem processes numbers in memory. It never persists them.**

Client sends financial data → computed in RAM → result returned → input discarded at request end.
Nothing from the request body is ever written to PostgreSQL, Redis, or log files.

### What IS Stored (Allowed)
```
✅ Tenant UUID
✅ API Key hash (SHA-256 only — never plaintext)
✅ Request metadata: timestamp, module name, HTTP status, latency_ms
✅ Monthly usage count per tenant
✅ Plan tier and quota limits
```

### What is NEVER Stored (Hard Forbidden)
```
❌ Any financial figure from request payload (revenue, assets, cash flows, etc.)
❌ Any computed result (Z-scores, NPV values, IRR %, ratios)
❌ Company names or identifiers from request bodies
❌ Request body content in any log or cache entry
❌ API key plaintext anywhere after initial issuance
```

### Audit Log Schema (ONLY this — nothing more)
```python
# core/audit_logger.py
{
    "tenant_id": "uuid",
    "api_key_prefix": "mk_live_abc***",   # first 10 chars + mask
    "module": "credit_risk.altman_z_public",
    "http_status": 200,
    "latency_ms": 12,
    "timestamp": "2026-05-04T10:30:00Z",  # ISO-8601 UTC
    "request_id": "uuid"                   # for tracing — not tied to payload
}
# Nothing else. Ever.
```

### API Key Lifecycle
- Format: `mk_live_<32 cryptographically random chars>` or `mk_sandbox_<32 chars>`
- Storage: `SHA-256(key)` in PostgreSQL — plaintext shown ONCE at creation, never stored
- Validation path: Redis cache (TTL 300s) → PostgreSQL fallback
- Transport: `Authorization: Bearer mk_live_...` header ONLY — never in URL or query params

### Compliance Targets
- Saudi Data Sovereignty: deployable entirely within KSA, no data transits abroad
- ISO 27001: access metadata audit trail only
- Zero PII in logs: no names, no company identifiers, no financial figures

---

## 4. [DOMAIN] Financial Engine Modules

> [RULE] These formulas are the core product. Do not simplify, approximate, or alter without explicit written approval. Every function must cite its source formula in a docstring.

---

### Module 1: Credit Risk (`engines/credit_risk.py`)

#### 1A. Altman Z-Score — Public Companies (Altman, 1968)
```python
def altman_z_public(
    working_capital: float,
    total_assets: float,
    retained_earnings: float,
    ebit: float,
    market_cap_equity: float,
    total_liabilities: float,
    revenue: float,
) -> dict:
    """
    Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
    X1 = Working Capital / Total Assets
    X2 = Retained Earnings / Total Assets
    X3 = EBIT / Total Assets
    X4 = Market Cap Equity / Total Liabilities
    X5 = Revenue / Total Assets

    Zones: Safe (Z > 2.99) | Grey (1.81–2.99) | Distress (Z < 1.81)
    Source: Altman, E.I. (1968). Financial Ratios, Discriminant Analysis.
    """
    x1 = working_capital / total_assets
    x2 = retained_earnings / total_assets
    x3 = ebit / total_assets
    x4 = market_cap_equity / total_liabilities
    x5 = revenue / total_assets
    z  = 1.2*x1 + 1.4*x2 + 3.3*x3 + 0.6*x4 + 1.0*x5
    return {
        "z_score": round(z, 4),
        "x1": round(x1, 4), "x2": round(x2, 4),
        "x3": round(x3, 4), "x4": round(x4, 4), "x5": round(x5, 4),
        "zone": "safe" if z > 2.99 else ("grey" if z >= 1.81 else "distress"),
    }
```

#### 1B. Altman Z'-Score — Private Companies (Altman, 1983)
```python
def altman_z_private(
    working_capital: float,
    total_assets: float,
    retained_earnings: float,
    ebit: float,
    book_value_equity: float,      # Book value used instead of market cap
    total_liabilities: float,
    revenue: float,
) -> dict:
    """
    Z' = 0.717*X1 + 0.847*X2 + 3.107*X3 + 0.420*X4 + 0.998*X5
    Zones: Safe (Z' > 2.9) | Grey (1.23–2.9) | Distress (Z' < 1.23)
    Source: Altman, E.I. (1983). Corporate Financial Distress.
    """
    x1 = working_capital / total_assets
    x2 = retained_earnings / total_assets
    x3 = ebit / total_assets
    x4 = book_value_equity / total_liabilities
    x5 = revenue / total_assets
    z  = 0.717*x1 + 0.847*x2 + 3.107*x3 + 0.420*x4 + 0.998*x5
    return {
        "z_prime_score": round(z, 4),
        "x1": round(x1,4), "x2": round(x2,4),
        "x3": round(x3,4), "x4": round(x4,4), "x5": round(x5,4),
        "zone": "safe" if z > 2.9 else ("grey" if z >= 1.23 else "distress"),
    }
```

#### 1C. Sherwood / DuPont Extended
```python
def sherwood_score(
    net_profit_margin: float,
    asset_turnover: float,
    equity_multiplier: float,
    current_ratio: float,
) -> dict:
    """
    ROE = Net Profit Margin × Asset Turnover × Equity Multiplier (DuPont)
    Creditworthiness signal from ROE decomposition + liquidity check.
    """
    roe = net_profit_margin * asset_turnover * equity_multiplier
    return {
        "roe": round(roe, 4),
        "net_profit_margin": net_profit_margin,
        "asset_turnover": asset_turnover,
        "equity_multiplier": equity_multiplier,
        "current_ratio": current_ratio,
        "liquidity_signal": "adequate" if current_ratio >= 1.5 else "low",
    }
```

---

### Module 2: Feasibility & CapEx (`engines/feasibility.py`)

```python
def npv(rate: float, cash_flows: list[float]) -> float:
    """NPV = Σ CF_t / (1+r)^t. CF[0] is typically negative (initial outlay)."""
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(cash_flows))

def irr(cash_flows: list[float]) -> float:
    """IRR via Brent's method (SciPy). Raises ValueError if no solution."""
    from scipy.optimize import brentq
    f = lambda r: sum(cf / (1 + r) ** t for t, cf in enumerate(cash_flows))
    return brentq(f, -0.999, 10.0)

def profitability_index(npv_value: float, initial_investment: float) -> float:
    """PI = (NPV + |Initial Investment|) / |Initial Investment|. PI > 1 = viable."""
    return (npv_value + abs(initial_investment)) / abs(initial_investment)

def payback_period(cash_flows: list[float]) -> float:
    """Exact payback in periods. cash_flows[0] = negative outlay. Returns inf if unrecovered."""
    cumulative, outlay = 0.0, abs(cash_flows[0])
    for i, cf in enumerate(cash_flows[1:], 1):
        cumulative += cf
        if cumulative >= outlay:
            return i - (cumulative - outlay) / cf
    return float('inf')

def discounted_payback(rate: float, cash_flows: list[float]) -> float:
    """Payback using discounted cash flows."""
    cumulative, outlay = 0.0, abs(cash_flows[0])
    for i, cf in enumerate(cash_flows[1:], 1):
        pv = cf / (1 + rate) ** i
        cumulative += pv
        if cumulative >= outlay:
            return i - (cumulative - outlay) / pv
    return float('inf')
```

---

### Module 3: Islamic Finance (`engines/islamic_finance.py`)

```python
def murabaha_schedule(
    asset_cost: float,
    profit_rate: float,        # e.g. 0.05 for 5% — declared upfront, Sharia-compliant
    n_periods: int,
    period_type: str = "monthly",
) -> dict:
    """
    Murabaha: cost-plus sale. Total price declared at inception.
    Total Selling Price = Asset Cost × (1 + profit_rate)
    Installment = Total Selling Price / n_periods
    Note: No interest — profit is fixed and declared, not accruing.
    """
    total_price = asset_cost * (1 + profit_rate)
    installment = total_price / n_periods
    schedule, balance = [], total_price
    for period in range(1, n_periods + 1):
        balance -= installment
        schedule.append({
            "period": period,
            "installment": round(installment, 2),
            "remaining_balance": round(max(balance, 0), 2),
        })
    return {
        "asset_cost": asset_cost,
        "profit_rate_pct": profit_rate * 100,
        "total_selling_price": round(total_price, 2),
        "total_profit": round(total_price - asset_cost, 2),
        "installment_amount": round(installment, 2),
        "n_periods": n_periods,
        "period_type": period_type,
        "schedule": schedule,
    }

def diminishing_musharakah(
    property_value: float,
    client_share_pct: float,
    rental_yield_annual: float,
    n_periods: int,            # months
) -> dict:
    """
    Diminishing Musharakah: client buys out bank's share progressively.
    Monthly payment = rent on bank's share + unit purchase payment.
    """
    bank_share = 1 - client_share_pct
    bank_value = property_value * bank_share
    unit_price = bank_value / n_periods
    monthly_rate = rental_yield_annual / 12
    schedule, current_bank_share = [], bank_share
    for period in range(1, n_periods + 1):
        rent = property_value * current_bank_share * monthly_rate
        total = unit_price + rent
        current_bank_share -= unit_price / property_value
        schedule.append({
            "period": period,
            "unit_purchase": round(unit_price, 2),
            "rent_payment": round(rent, 2),
            "total_payment": round(total, 2),
            "bank_share_pct": round(max(current_bank_share * 100, 0), 4),
        })
    return {"property_value": property_value, "schedule": schedule}
```

---

### Module 4: Cost & Managerial Accounting (`engines/cost_accounting.py`)

```python
# CVP Analysis
def break_even_units(fixed_costs: float, price: float, variable_cost: float) -> float:
    """BEP = Fixed Costs / (Price - Variable Cost). Raises if CM ≤ 0."""
    cm = price - variable_cost
    if cm <= 0: raise ValueError("Contribution margin must be positive")
    return fixed_costs / cm

def break_even_revenue(fixed_costs: float, cm_ratio: float) -> float:
    """BEP (revenue) = Fixed Costs / CM Ratio."""
    if cm_ratio <= 0: raise ValueError("CM ratio must be positive")
    return fixed_costs / cm_ratio

def margin_of_safety(actual_sales: float, bep_sales: float) -> dict:
    mos = actual_sales - bep_sales
    return {"mos": mos, "mos_pct": (mos / actual_sales * 100) if actual_sales else 0}

def degree_of_operating_leverage(contribution_margin: float, operating_income: float) -> float:
    """DOL = Contribution Margin / Operating Income."""
    if operating_income == 0: raise ValueError("Operating income cannot be zero")
    return contribution_margin / operating_income

# Standard Costing Variance Analysis
def material_price_variance(actual_qty: float, actual_price: float, std_price: float) -> float:
    """MPV = (Std Price - Actual Price) × Actual Qty. Positive = Favorable."""
    return (std_price - actual_price) * actual_qty

def material_quantity_variance(std_price: float, actual_qty: float, std_qty: float) -> float:
    """MQV = (Std Qty - Actual Qty) × Std Price. Positive = Favorable."""
    return (std_qty - actual_qty) * std_price

def labor_rate_variance(actual_hours: float, actual_rate: float, std_rate: float) -> float:
    """LRV = (Std Rate - Actual Rate) × Actual Hours."""
    return (std_rate - actual_rate) * actual_hours

def labor_efficiency_variance(std_rate: float, actual_hours: float, std_hours: float) -> float:
    """LEV = (Std Hours - Actual Hours) × Std Rate."""
    return (std_hours - actual_hours) * std_rate

# Overhead Rates
def predetermined_overhead_rate(budgeted_overhead: float, budgeted_activity: float) -> float:
    """POHR = Budgeted Overhead / Budgeted Activity Level."""
    if budgeted_activity == 0: raise ValueError("Budgeted activity cannot be zero")
    return budgeted_overhead / budgeted_activity

def overhead_variance(actual_overhead: float, applied_overhead: float) -> dict:
    variance = applied_overhead - actual_overhead
    return {"variance": variance, "status": "over_applied" if variance > 0 else "under_applied"}
```

---

### Module 5: Financial Markets (`engines/financial_markets.py`)

```python
def capm(risk_free_rate: float, beta: float, market_return: float) -> float:
    """E(R) = Rf + β × (Rm - Rf). Source: Sharpe (1964), Lintner (1965)."""
    return risk_free_rate + beta * (market_return - risk_free_rate)

def sharpe_ratio(portfolio_return: float, risk_free_rate: float, std_dev: float) -> float:
    """Sharpe = (Rp - Rf) / σp. Source: Sharpe (1966)."""
    if std_dev == 0: raise ValueError("Standard deviation cannot be zero")
    return (portfolio_return - risk_free_rate) / std_dev

def treynor_ratio(portfolio_return: float, risk_free_rate: float, beta: float) -> float:
    """Treynor = (Rp - Rf) / β. Uses systematic risk. Source: Treynor (1965)."""
    if beta == 0: raise ValueError("Beta cannot be zero")
    return (portfolio_return - risk_free_rate) / beta

def jensen_alpha(portfolio_return: float, risk_free_rate: float, beta: float, market_return: float) -> float:
    """α = Rp - [Rf + β(Rm - Rf)]. Positive = outperformance vs CAPM."""
    return portfolio_return - capm(risk_free_rate, beta, market_return)

def beta_coefficient(covariance_asset_market: float, variance_market: float) -> float:
    """β = Cov(Ra, Rm) / Var(Rm)."""
    if variance_market == 0: raise ValueError("Market variance cannot be zero")
    return covariance_asset_market / variance_market
```

---

### Module 6: Project Management — PERT (`engines/project_mgmt.py`)

```python
def pert_expected_time(optimistic: float, most_likely: float, pessimistic: float) -> float:
    """te = (O + 4M + P) / 6. Source: Malcolm et al. (1959)."""
    return (optimistic + 4 * most_likely + pessimistic) / 6

def pert_variance(optimistic: float, pessimistic: float) -> float:
    """σ² = ((P - O) / 6)²"""
    return ((pessimistic - optimistic) / 6) ** 2

def pert_std_dev(optimistic: float, pessimistic: float) -> float:
    """σ = (P - O) / 6"""
    return (pessimistic - optimistic) / 6

def project_completion_probability(
    target_time: float,
    critical_path_time: float,
    critical_path_variance: float,
) -> dict:
    """P(T ≤ target) using normal distribution. Z = (target - Te) / σ_project."""
    from scipy.stats import norm
    import math
    sigma = math.sqrt(critical_path_variance)
    if sigma == 0:
        return {"z_score": float('inf'), "probability": 1.0, "probability_pct": 100.0}
    z = (target_time - critical_path_time) / sigma
    prob = float(norm.cdf(z))
    return {"z_score": round(z, 4), "probability": round(prob, 4), "probability_pct": round(prob * 100, 2)}
```

---

## 5. [BILLING] Pricing Tiers & Rate Limiting

### Tier Definitions
| Tier | Key Prefix | Monthly Quota | Rate Limit | SLA |
|---|---|---|---|---|
| Sandbox | `mk_sandbox_` | 500 calls | 10 req/min | None |
| Professional | `mk_live_` | 5,000 calls | 60 req/min | 99.5% |
| Enterprise | `mk_ent_` | Custom | Custom | 99.9% dedicated |

### Rate Limiter (Redis Sliding Window)
```python
# core/rate_limiter.py
# Key: f"rate:{api_key_prefix}:{window_minute}"
# INCR key → EXPIRE 60s → if count > limit: HTTP 429
```

### Quota Enforcement
```python
# On each authenticated request:
# 1. Redis GET f"quota:{tenant_id}:{year_month}" → compare to tier limit
# 2. If over limit → HTTP 429 with header: X-Quota-Reset: <timestamp>
# 3. On success → Redis INCR quota counter (flush to PostgreSQL hourly)
```

### Overage (Professional tier only)
- Base 5,000 calls included in MRR
- Overage billed per 1,000 additional calls
- Tracked in `usage_log`, invoiced monthly

---

## 6. [API] Endpoint Contracts

### Base URL
```
https://api.muqeem.sa/v1/
```

### Authentication
```http
Authorization: Bearer mk_live_<key>
Content-Type: application/json
X-Request-ID: <client-uuid>   # optional, returned in response for tracing
```

### Standard Success Envelope
```json
{
  "data": { ... },
  "meta": {
    "module": "credit_risk.altman_z_public",
    "computed_in_ms": 3,
    "request_id": "uuid",
    "api_version": "v1"
  }
}
```

### Standard Error Envelope
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "total_assets must be a positive non-zero float",
    "field": "total_assets",
    "request_id": "uuid",
    "docs": "https://docs.muqeem.sa/errors/VALIDATION_ERROR"
  }
}
```

### HTTP Status Codes Used
| Code | Meaning |
|---|---|
| 200 | Success |
| 400 | Validation error (bad input) |
| 401 | Missing or invalid API key |
| 422 | Schema error (Pydantic) |
| 429 | Rate limit or quota exceeded |
| 500 | Internal computation error (never exposes details) |

---

### 6.1 Credit Risk Endpoints

#### `POST /v1/credit-risk/altman-z-public`
```json
// Request
{
  "working_capital": 500000,
  "total_assets": 2000000,
  "retained_earnings": 300000,
  "ebit": 250000,
  "market_cap_equity": 1500000,
  "total_liabilities": 800000,
  "revenue": 3000000
}
// Response data
{
  "z_score": 3.1420,
  "zone": "safe",
  "x1": 0.2500, "x2": 0.1500, "x3": 0.1250, "x4": 1.8750, "x5": 1.5000,
  "interpretation": "Company is in the Safe Zone. Default probability is low."
}
```

#### `POST /v1/credit-risk/altman-z-private`
#### `POST /v1/credit-risk/sherwood`

---

### 6.2 Feasibility Endpoints

#### `POST /v1/feasibility/npv`
```json
// Request
{ "discount_rate": 0.10, "cash_flows": [-500000, 150000, 200000, 250000, 300000] }
// Response data
{ "npv": 189342.12, "verdict": "viable", "profitability_index": 1.3787 }
```

#### `POST /v1/feasibility/irr`
#### `POST /v1/feasibility/payback`
#### `POST /v1/feasibility/full` — NPV + IRR + PI + Payback + Discounted Payback in one call

---

### 6.3 Islamic Finance Endpoints

#### `POST /v1/islamic/murabaha`
```json
// Request
{ "asset_cost": 1000000, "profit_rate": 0.05, "n_periods": 36, "period_type": "monthly" }
// Response data: summary + full schedule array
```
#### `POST /v1/islamic/diminishing-musharakah`

---

### 6.4 Cost Accounting Endpoints

#### `POST /v1/cost-accounting/break-even`
#### `POST /v1/cost-accounting/variance/material`
#### `POST /v1/cost-accounting/variance/labor`
#### `POST /v1/cost-accounting/overhead-rate`
#### `POST /v1/cost-accounting/full-cvp` — BEP + MOS + DOL in one call

---

### 6.5 Financial Markets Endpoints

#### `POST /v1/financial-markets/capm`
#### `POST /v1/financial-markets/sharpe`
#### `POST /v1/financial-markets/treynor`
#### `POST /v1/financial-markets/portfolio` — CAPM + Sharpe + Treynor + Alpha in one call

---

### 6.6 Project Management Endpoints

#### `POST /v1/project-management/pert`
```json
// Request
{
  "activities": [
    { "id": "A", "optimistic": 2, "most_likely": 4, "pessimistic": 8 },
    { "id": "B", "optimistic": 1, "most_likely": 3, "pessimistic": 5 }
  ],
  "target_completion_time": 15
}
// Response: expected times, variances, project completion probability
```

---

### 6.7 Auth & Admin Endpoints

#### `POST /v1/auth/api-keys` — Issue new key (authenticated: admin token)
#### `DELETE /v1/auth/api-keys/{prefix}` — Revoke key
#### `GET /v1/auth/usage` — Current quota usage for calling tenant
#### `POST /v1/auth/sandbox` — Self-serve Sandbox key (no auth, rate-limited by IP)
#### `POST /v1/demo/altman-z` — Public demo endpoint (no key, hardcoded example data)

---

## 7. [TASK] Implementation Tasks by Phase

Complete tasks in strict order. Phase N+1 does not start until Phase N is merged and all tests pass.

---

### Phase 1 — Engine Core (Weeks 1–3)
> Goal: All 6 engine modules fully implemented with 100% test coverage. No API yet.

- [ ] **T1.1** Scaffold `backend/` with `pyproject.toml` — deps: fastapi, sqlalchemy[asyncio], asyncpg, alembic, redis, pydantic-settings, numpy, scipy, pytest, httpx, ruff, mypy
- [ ] **T1.2** Implement `engines/credit_risk.py` — `altman_z_public`, `altman_z_private`, `sherwood_score` (§4 Module 1)
- [ ] **T1.3** Implement `engines/feasibility.py` — `npv`, `irr`, `profitability_index`, `payback_period`, `discounted_payback` (§4 Module 2)
- [ ] **T1.4** Implement `engines/islamic_finance.py` — `murabaha_schedule`, `diminishing_musharakah` (§4 Module 3)
- [ ] **T1.5** Implement `engines/cost_accounting.py` — all CVP, variance, and overhead functions (§4 Module 4)
- [ ] **T1.6** Implement `engines/financial_markets.py` — `capm`, `sharpe_ratio`, `treynor_ratio`, `jensen_alpha`, `beta_coefficient` (§4 Module 5)
- [ ] **T1.7** Implement `engines/project_mgmt.py` — `pert_expected_time`, `pert_variance`, `project_completion_probability` (§4 Module 6)
- [ ] **T1.8** Write unit tests for ALL engines in `tests/test_engines/` — 100% line coverage, verify against textbook known values
- [ ] **T1.9** Configure mypy strict mode + ruff — all engines must pass with zero errors/warnings

---

### Phase 2 — API Layer (Weeks 4–6)
> Goal: All endpoints authenticated, rate-limited, zero-data-retention enforced.

- [ ] **T2.1** `core/config.py` — pydantic-settings, all config from `.env`
- [ ] **T2.2** PostgreSQL + Alembic — create `tenant` and `usage_log` tables ONLY (no financial data tables)
- [ ] **T2.3** API key issuance: `POST /v1/auth/api-keys` — generates `mk_live_<32>`, stores SHA-256 only
- [ ] **T2.4** Auth middleware — validates key via Redis → DB fallback, loads tenant tier
- [ ] **T2.5** `core/rate_limiter.py` — Redis sliding window per tier (§5)
- [ ] **T2.6** Quota middleware — enforces monthly call limits, returns 429 with `X-Quota-Reset` header
- [ ] **T2.7** `core/audit_logger.py` — logs metadata ONLY per §3 schema. Automated test confirms no payload data in logs.
- [ ] **T2.8** Implement all Pydantic schemas in `schemas/` for all 6 modules
- [ ] **T2.9** Implement Credit Risk endpoints (§6.1)
- [ ] **T2.10** Implement Feasibility endpoints (§6.2)
- [ ] **T2.11** Implement Islamic Finance endpoints (§6.3)
- [ ] **T2.12** Implement Cost Accounting endpoints (§6.4)
- [ ] **T2.13** Implement Financial Markets endpoints (§6.5)
- [ ] **T2.14** Implement Project Management endpoints (§6.6)
- [ ] **T2.15** Standard success/error response envelopes on all routes (§6)
- [ ] **T2.16** Sandbox self-serve endpoint: `POST /v1/auth/sandbox` — no auth, 1 key/IP/day
- [ ] **T2.17** Public demo endpoint: `POST /v1/demo/altman-z` — no key, hardcoded data, real computation
- [ ] **T2.18** OpenAPI spec auto-generated — validate all endpoints documented with examples
- [ ] **T2.19** API integration tests in `tests/test_api/` — success + 401 + 429 for every endpoint

---

### Phase 3 — Hardening & Compliance (Week 7)
> Goal: Pass simulated security audit. Production-ready.

- [ ] **T3.1** Request size limit: reject payloads > 50KB
- [ ] **T3.2** Input sanitization middleware: reject NaN, Inf, non-finite floats on all endpoints
- [ ] **T3.3** Zero-data retention automated test: after every POST, assert `usage_log` has zero financial fields, Redis has zero payload data
- [ ] **T3.4** Prometheus `/metrics` endpoint: latency histograms per module, error rates, quota usage per tier
- [ ] **T3.5** Nginx TLS config: TLS 1.2+ only, HSTS header, proxy rate limiting as backup layer
- [ ] **T3.6** `X-API-Version: v1` header on all responses
- [ ] **T3.7** Graceful error handling for all engine mathematical edge cases (see §9 test examples)
- [ ] **T3.8** `docs/postman/muqeem.json` — complete Postman collection for all endpoints
- [ ] **T3.9** `docs/quickstart.md` — "Get your Sandbox key and run your first Z-Score in under 5 minutes"

---

### Phase 4 — Go-To-Market (Week 8)
> Goal: Tier-2 consulting firms can self-onboard and test.

- [ ] **T4.1** Sandbox key auto-provisioning tested end-to-end
- [ ] **T4.2** Demo endpoint tested with live sales scenario (Altman Z on example company)
- [ ] **T4.3** Load test with `locust`: 100 concurrent users, p95 latency < 50ms per engine endpoint
- [ ] **T4.4** API key upgrade path: Sandbox → Professional (manual for now, webhook later)

---

### Phase 5 — Dashboard (After Phase 3 Complete)
> Build the Next.js dashboard ONLY after API is stable and hardened.

- [ ] **T5.1** Next.js 14 PWA init — Tailwind, shadcn/ui, next-intl (ar primary, en secondary)
- [ ] **T5.2** Auth: API key or email/password → session
- [ ] **T5.3** Dashboard: usage charts (calls/day, calls/month, quota gauge)
- [ ] **T5.4** API key management: create, revoke, view per-key usage
- [ ] **T5.5** Playground: interactive module forms → calls real API → displays JSON response
- [ ] **T5.6** Billing page: plan badge, overage alerts, upgrade CTA
- [ ] **T5.7** Arabic/English toggle (RTL/LTR)

---

## 8. [RULE] Hard Rules for Agents

1. **Zero-data retention is absolute.** No request payload data — financial figures, ratios, cash flows, company names, or computed results — is ever written to PostgreSQL, Redis, or any log. This is a critical security failure if violated.
2. **Never store raw API keys.** SHA-256 hash only. Plaintext shown once at creation.
3. **Never log request or response bodies.** Audit logger records metadata only (§3).
4. **Engines are pure functions.** No DB calls, no HTTP, no file I/O inside any `engines/` file. Zero exceptions.
5. **Routes call services only. Services call engines + DB.** Never call engine functions directly from route handlers.
6. **Engine outputs: 4 decimal places. API responses: 2 decimal places.**
7. **mypy strict mode must pass with zero errors.** No `# type: ignore` without explicit justification comment.
8. **Error responses never expose internals.** No stack traces, SQL errors, or variable names in API error messages.
9. **Dashboard is secondary.** Never block or delay API work for dashboard work. API is the product.
10. **Saudi data sovereignty.** System must be deployable entirely within KSA. No data transits abroad without explicit enterprise client consent.
11. **`/v1/` routes are permanent contracts.** Never introduce breaking changes to v1. New breaking changes go to `/v2/`.
12. **Input rejection is strict.** NaN, Inf, zero denominators, negative values where mathematically invalid — all must return HTTP 400 with clear message, never cause a 500.

---

## 9. [TEST] Testing Requirements

### Engine Tests (`tests/test_engines/`) — 100% line coverage required

Each function must have:
- Textbook known-value test (verify output matches manual calculation)
- Edge case: zero division, empty lists, negative inputs, extreme values
- Parametrized test with 5+ input combinations

```python
# Minimum examples:

def test_altman_z_public_safe():
    r = altman_z_public(500000, 2000000, 300000, 250000, 1500000, 800000, 3000000)
    assert r["zone"] == "safe"
    assert r["z_score"] > 2.99

def test_altman_z_public_distress():
    r = altman_z_public(-200000, 1000000, -100000, 50000, 200000, 900000, 500000)
    assert r["zone"] == "distress"

def test_altman_z_zero_assets_raises():
    with pytest.raises(ZeroDivisionError):
        altman_z_public(100, 0, 100, 100, 100, 100, 100)

def test_npv_known_value():
    # rate=10%, CFs=[-1000, 300, 400, 500] → NPV ≈ -74.34 (textbook)
    assert abs(npv(0.10, [-1000, 300, 400, 500]) - (-74.34)) < 0.5

def test_irr_known_value():
    # CFs=[-1000, 500, 500, 500] → IRR ≈ 23.4%
    assert abs(irr([-1000, 500, 500, 500]) - 0.234) < 0.001

def test_capm_known_value():
    # Rf=0.03, β=1.2, Rm=0.10 → E(R) = 0.03 + 1.2*(0.10-0.03) = 0.114
    assert abs(capm(0.03, 1.2, 0.10) - 0.114) < 0.0001

def test_pert_expected_time():
    assert pert_expected_time(2, 4, 12) == pytest.approx(4.667, rel=1e-3)
```

### API Integration Tests (`tests/test_api/`)
- Every endpoint: authenticated success + unauthenticated 401 + malformed input 400
- Rate limit test: exceed tier limit → expect 429 with `X-Quota-Reset` header
- Zero-data retention test: POST any endpoint → query `usage_log` → assert no financial fields present

### Performance Tests (Locust)
- Target: p95 < 50ms for all engine endpoints at 100 concurrent users
- All engine computations must complete < 10ms (pure math, no I/O)

---

## 10. Environment Setup

```bash
# 1. Clone
git clone <repo> && cd muqeem/backend

# 2. Python env
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 3. Config
cp .env.example .env
# Fill in: DATABASE_URL, REDIS_URL, SECRET_KEY

# 4. Services
docker compose up -d postgres redis

# 5. Migrations
alembic upgrade head

# 6. Run API
uvicorn app.main:app --reload --port 8000
# Docs: http://localhost:8000/docs

# 7. Tests
pytest --cov=app/engines --cov-report=term-missing
pytest tests/test_api/test_zero_retention.py -v   # Critical: must always pass
```

### Required `.env` Variables
```bash
DATABASE_URL=postgresql+asyncpg://muqeem:password@localhost:5432/muqeem
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=<64-char random hex>
ENVIRONMENT=development
LOG_LEVEL=INFO
MAX_PAYLOAD_SIZE_KB=50
SANDBOX_DAILY_KEY_LIMIT_PER_IP=1
```

---

## 11. Git Workflow

- Branch: `feat/T1.2-altman-z-engine`, `fix/T2.7-audit-logger-payload-leak`
- Every PR references task ID from §7
- Commits: `feat(credit-risk): implement Altman Z public model [T1.2]`
- CI must pass: mypy + ruff + pytest before merge
- No direct push to `main`

---

## 12. Out of Scope for v1

- B2C consumer features (idea discovery, startup advice)
- PDF report generation (API returns JSON; clients render their own reports)
- Real-time market data feeds or live pricing
- Native mobile apps
- AI/LLM integration
- Multi-currency (billing in SAR; engine inputs are currency-agnostic floats)
- GraphQL (REST only)
- Webhooks (Phase 2 roadmap)

---

*Last updated: May 2026*
*Muqeem v2.0 — Enterprise API-first Financial Computation Engine*
*Supersedes: v1.0 B2C PWA (fully deprecated)*
