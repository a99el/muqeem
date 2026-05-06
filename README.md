# Muqeem (مُقيِّم)
### Enterprise Financial Computation API

> Production-grade API-first financial engine for Saudi consulting 
> firms and financial institutions. Zero-Data Retention architecture.

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)](https://fastapi.tiangolo.com)
[![Tests](https://img.shields.io/badge/Tests-147%20Passing-brightgreen)]()
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## Live API
Public deployment pending. Local docs are available at:
http://localhost:8000/api/v1/docs

## Try Without a Key
```bash
curl -X POST http://localhost:8000/api/v1/auth/sandbox \
  -H "Content-Type: application/json"
```

---

## Financial Modules

| Module | Base URL | Models Implemented |
|---|---|---|
| Credit Risk | `/v1/credit-risk/` | Altman Z-Score (Public + Private), Sherwood/DuPont |
| Feasibility & CapEx | `/v1/feasibility/` | NPV, IRR, Profitability Index, Payback Period |
| Islamic Finance | `/v1/islamic/` | Murabaha Schedule, Diminishing Musharakah |
| Cost Accounting | `/v1/cost-accounting/` | CVP, Variance Analysis, Overhead Rates |
| Financial Markets | `/v1/financial-markets/` | CAPM, Sharpe Ratio, Treynor Ratio, Jensen Alpha |
| Project Management | `/v1/project-management/` | PERT Expected Time, Variance, Completion Probability |

---

## Architecture
Client Request
→ Nginx (TLS 1.2+, HSTS, 50KB payload limit)
→ FastAPI (auth middleware → rate limiter → quota check)
→ Engine Layer (pure Python math — NumPy, SciPy)
→ Response
Storage:
PostgreSQL → tenant records and usage metadata ONLY
Redis      → rate limiting counters and API key cache
Zero-Data Retention:
Financial inputs are processed in memory only.
Nothing from the request payload is ever written
to any database, log, or cache entry.

## API Tiers

| Tier | Monthly Quota | Rate Limit | Price |
|---|---|---|---|
| Sandbox | 500 calls | 10 req/min | Free |
| Professional | 5,000 calls | 60 req/min | 99 SAR/mo |
| Enterprise | Custom | Custom | Custom SLA |

---

## Quick Start

### 1. Get a Sandbox Key
```bash
curl -X POST https://api.muqeem.sa/v1/auth/sandbox
# Returns: { "api_key": "mk_sandbox_..." }
```

### 2. Run Your First Computation
```bash
curl -X POST https://api.muqeem.sa/v1/credit-risk/altman-z-public \
  -H "Authorization: Bearer mk_sandbox_YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "working_capital": 500000,
    "total_assets": 2000000,
    "retained_earnings": 300000,
    "ebit": 250000,
    "market_cap_equity": 1500000,
    "total_liabilities": 800000,
    "revenue": 3000000
  }'
```

### 3. Response
```json
{
  "data": {
    "z_score": 3.1420,
    "zone": "safe",
    "x1": 0.2500,
    "x2": 0.1500,
    "x3": 0.1250,
    "x4": 1.8750,
    "x5": 1.5000
  },
  "meta": {
    "module": "credit_risk.altman_z_public",
    "computed_in_ms": 3,
    "api_version": "v1"
  }
}
```

---

## Run Locally

```bash
# 1. Clone
git clone https://github.com/a99el/muqeem.git
cd muqeem

# 2. Start services
docker compose -f infra/docker-compose.yml up -d

# 3. Backend setup
cd backend
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env         # then edit .env with your values

# 4. Database
alembic upgrade head

# 5. Run
uvicorn app.main:app --reload --port 8000
# Docs: http://localhost:8000/api/v1/docs

# 6. Test
python -m pytest -v
python -m ruff check app tests
```

---

## Tech Stack
| Layer | Technology |
|---|---|
| API Framework | FastAPI 0.111 + Python 3.12 |
| Validation | Pydantic v2 (strict mode) |
| Database | PostgreSQL 16 (metadata only) |
| Cache | Redis 7 (rate limiting) |
| Math | NumPy + SciPy |
| Auth | SHA-256 hashed API keys |
| Proxy | Nginx (TLS 1.2+) |
| Container | Docker + Docker Compose |

---

## Security
- Zero-Data Retention: financial figures never persisted
- API keys stored as SHA-256 hashes only
- Audit logs contain metadata only (no payload data)
- TLS 1.2+ enforced, HSTS enabled
- 50KB payload size limit
- Saudi data sovereignty compliant

---

## License
MIT — see [LICENSE](LICENSE)

---

*Built to the standards of tier-one financial institutions.*
