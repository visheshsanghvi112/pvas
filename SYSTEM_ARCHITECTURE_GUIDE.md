# PVASF Institutional Equity Market Surveillance Platform

## Complete System Architecture, Algorithmic Specification, Data Warehouse & Engineering Reference Guide

**Document Classification:** Technical Architecture & Operations Reference  
**Codebase Version:** Backend FastAPI `2.5.0` | Frontend `pvasf-surveillance-dashboard` `0.1.0` (`v12.0.0` Documentation Release)  
**Target Environment:** Mac/Linux Local Development & Enterprise RDBMS / Teradata Vantage MPP Migration Ready  
**Workspace Root:** `/Users/vishesh/Downloads/UI_PVASF copy`  
**Audit Method:** Full line-by-line inspection across every executable `.py`, `.ts`, `.tsx`, `.mjs`, `.sql`, and `.json` file plus live read-only SQLite catalog inspection

---

## Table of Contents

1. [Executive Summary & Regulatory Scope](#1-executive-summary--regulatory-scope)
   - [1.1 Surveillance Scope & Architectural Boundaries](#11-surveillance-scope--architectural-boundaries)
   - [1.2 Live Physical Warehouse & Engine Baseline Snapshot](#12-live-physical-warehouse--engine-baseline-snapshot)
   - [1.3 Zero-Mock Data Policy & Dormant Feed Accounting](#13-zero-mock-data-policy--dormant-feed-accounting)
2. [Top-Level System Architecture & Runtime Data Flow](#2-top-level-system-architecture--runtime-data-flow)
   - [2.1 Modular Relational Domain Architecture & Dialect Portability](#21-modular-relational-domain-architecture--dialect-portability)
   - [2.2 Network Topology, Ports & Security Headers](#22-network-topology-ports--security-headers)
   - [2.3 Market Calendar Contract vs. Session Storage](#23-market-calendar-contract-vs-session-storage)
   - [2.4 Pre-Consolidated Pricing, In-Memory LRU Cache & Background Pre-Warming](#24-pre-consolidated-pricing-in-memory-lru-cache--background-pre-warming)
3. [Complete File-by-File Codebase Inventory](#3-complete-file-by-file-codebase-inventory)
   - [3.1 Root Workspace & Build Configuration Files](#31-root-workspace--build-configuration-files)
   - [3.2 Ingestion, Packaging & Verification Scripts (`scripts/`) and Tests (`tests/`)](#32-ingestion-packaging--verification-scripts-scripts-and-tests-tests)
   - [3.3 Next.js App Router Pages (`app/`)](#33-nextjs-app-router-pages-app)
   - [3.4 Investigation & Dashboard Components (`components/`)](#34-investigation--dashboard-components-components)
   - [3.5 Frontend Client State, API Proxy & Metric Dictionary (`lib/`)](#35-frontend-client-state-api-proxy--metric-dictionary-lib)
   - [3.6 FastAPI Backend Tiers (`backend/`)](#36-fastapi-backend-tiers-backend)
4. [ETL Ingestion Pipelines & Zero-Dummy Data Hygiene](#4-etl-ingestion-pipelines--zero-dummy-data-hygiene)
   - [4.1 Universal Market EOD & Baseline Ingestion (`scripts/ingest_market_eod.py`)](#41-universal-market-eod--baseline-ingestion-scriptsingest_market_eodpy)
   - [4.2 Participant Execution & PAN Classification (`scripts/ingest_client_data.py`)](#42-participant-execution--pan-classification-scriptsingest_client_datapy)
   - [4.3 Bilateral Matched Trade Pairs (`scripts/ingest_pan_pairs.py`)](#43-bilateral-matched-trade-pairs-scriptsingest_pan_pairspy)
   - [4.4 Exchange Sample & Production Packaging (`scripts/generate_sample_data_package.py`)](#44-exchange-sample--production-packaging-scriptsgenerate_sample_data_packagepy)
5. [Core PVASF Surveillance Engine & Scoring Model](#5-core-pvasf-surveillance-engine--scoring-model)
   - [5.1 Exact Mathematical Formulations & 5-Parameter Thresholds](#51-exact-mathematical-formulations--5-parameter-thresholds)
   - [5.2 Dilution Normalization, Empirical Circuit Bands & Gaussian/MAD Outliers](#52-dilution-normalization-empirical-circuit-bands--gaussianmad-outliers)
   - [5.3 Composite Score, Dynamic Risk Tiering & Active Calibration (`model_config.json`)](#53-composite-score-dynamic-risk-tiering--active-calibration-model_configjson)
   - [5.4 Three-Tier Configuration Recovery & Standalone CLI Pipeline](#54-three-tier-configuration-recovery--standalone-cli-pipeline)
6. [Participant Forensics, Graph Loops, Client 360° & Trade Matches](#6-participant-forensics-graph-loops-client-360--trade-matches)
   - [6.1 Six-Pillar Participant Conduct Forensics (`analyze_participants` & `get_scrip_participants`)](#61-six-pillar-participant-conduct-forensics-analyze_participants--get_scrip_participants)
   - [6.2 Client 360° Identity & Depository Resolution (`ClientService`)](#62-client-360-identity--depository-resolution-clientservice)
   - [6.3 Bilateral Trade Match Analytics (`TradeMatchesRepository`)](#63-bilateral-trade-match-analytics-tradematchesrepository)
7. [Complete 15-Table Relational Schema & Live Warehouse Data Dictionary](#7-complete-15-table-relational-schema--live-warehouse-data-dictionary)
   - [7.1 Master 15-Table Inventory & Verified Warehouse Metrics](#71-master-15-table-inventory--verified-warehouse-metrics)
   - [7.2 Column-by-Column Physical Schema Specifications (All 15 Tables, 158 Columns)](#72-column-by-column-physical-schema-specifications-all-15-tables-158-columns)
   - [7.3 SQLite Catalog Index Inventory (23 Custom Indexes)](#73-sqlite-catalog-index-inventory-23-custom-indexes)
   - [7.4 Analytical Surveillance SQL Views (3 Views)](#74-analytical-surveillance-sql-views-3-views)
8. [End-to-End Data Lineage & Physical Storage Footprint](#8-end-to-end-data-lineage--physical-storage-footprint)
9. [Frontend UI Architecture, Visualizations & Dual Dossier Exports](#9-frontend-ui-architecture-visualizations--dual-dossier-exports)
   - [9.1 Styling, Print Engine & Typography Contract](#91-styling-print-engine--typography-contract)
   - [9.2 Application Shell & Page Route Workflows](#92-application-shell--page-route-workflows)
   - [9.3 Dashboard & Investigation Visualization Specifications](#93-dashboard--investigation-visualization-specifications)
   - [9.4 Dual Institutional Dossier Exports (5-Sheet Excel Workbook & 5-Page Print PDF)](#94-dual-institutional-dossier-exports-5-sheet-excel-workbook--5-page-print-pdf)
   - [9.5 Clean-Slate SSO UI Refactor & Legacy Component Boundaries](#95-clean-slate-sso-ui-refactor--legacy-component-boundaries)
10. [Complete 26-Endpoint API Service Reference Matrix](#10-complete-26-endpoint-api-service-reference-matrix)
11. [Authentication, Clean-Slate SSO, RBAC & Security Controls](#11-authentication-clean-slate-sso-rbac--security-controls)
12. [Verification Suite Inventory, Known Divergences & Teradata Offload Blueprint](#12-verification-suite-inventory-known-divergences--teradata-offload-blueprint)
    - [12.1 Automated Pytest, Parity, Node E2E & Static Verification Suites](#121-automated-pytest-parity-node-e2e--static-verification-suites)
    - [12.2 Code-Verified Cross-Layer Divergences & Technical Debt](#122-code-verified-cross-layer-divergences--technical-debt)
    - [12.3 Teradata Vantage MPP & Ingestion Pre-Computation Alignment Blueprint](#123-teradata-vantage-mpp--ingestion-pre-computation-alignment-blueprint)

---

## 1. Executive Summary & Regulatory Scope

The **Price-Volume Alert Surveillance Framework (PVASF)** is a full-stack equity market abuse detection, triage, and forensic investigation workbench inspired by SEBI / exchange surveillance workflows. It pairs an **in-process vectorized analytics engine** ([`pv_alert_surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py)) and a **FastAPI REST backend** ([`backend/main.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/main.py)) backed by a **15-table relational warehouse** ([`backend/db/surveillance.db`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/surveillance.db)) with a **Next.js 15 App Router workspace** ([`app/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx)).

### 1.1 Surveillance Scope & Architectural Boundaries

1. **Multi-Metric EOD Statistical Triage (`window_days = 15`, `lookback_days = 180`)**:
   Every listed scrip with at least `window_days + 5` (`20`) trading sessions is scored across five statistical dimensions — **Price Rise %**, **15D Mean Return Z-Score**, **15D Mean Volume Z-Score**, **Upper Circuit Persistence (>= 90% of daily band)**, and **Strict 180-Day High Breakouts** — mapped to discrete `{0, 1, 3, 5}` point tiers and weighted into a `0.00–100.00` composite score.
2. **Pre-Consolidated Exchange Feed Design**:
   Upstream exchange feeds (`result_part1.xlsx`, `result_part2.xlsx`) deliver consolidated daily market records directly into `daily_market_eod`. Although API routes and query helpers still accept `exchange` (`"ALL" | "NSE" | "BSE"`), the runtime engine scores the consolidated OHLCV feed uniformly and sets `venue_trigger = None`.
3. **Six-Pillar Participant & Counterparty Forensics**:
   For scrips with loaded trade logs (`participant_daily_trades`) and bilateral matches (`counterparty_trade_pairs`), the backend executes real-time window slicing (`as_of_date` and `window_days`) to rank Gross Positive/Negative LTP contributors, compute net LTP & scrip price-movement shares, compute market volume share using gross two-legged turnover (`2 * total_exchange_vol`), extract top bilateral counterparty pairs, compute **Trade Reversal Ratios (RTR)**, detect directed circular trading cycles of length **3 to 5** (`A -> B -> C -> A`), and compute closed-trade realized P&L (`min(Buy, Sell) * (AvgSell - AvgBuy)`).
4. **Dual Regulatory Dossier Generation**:
   Generates a dynamically formulated **5-sheet `.xlsx` workbook** ([`backend/services/excel_exporter.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py)) streamed from FastAPI and a **5-page vector-accurate A4 Print PDF dossier** ([`components/investigation/surveillance-dossier-pdf.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx)) inside the browser.

### 1.2 Live Physical Warehouse & Engine Baseline Snapshot

Live inspection of [`backend/db/surveillance.db`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/surveillance.db) (`151M`, SQLite WAL mode, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`) and direct execution of `EODSurveillanceService` yielded the exact baseline below:

- **Warehouse Scale:** **792,646 physical rows** across **15 tables (158 total columns)**, **23 custom indexes**, and **3 analytical SQL views**.
- **Market EOD Universe (`daily_market_eod`):** **333,974 rows**, **2,191 distinct symbols**, **179 trading sessions** from `2025-02-11` through `2025-11-03`.
- **Latest Observation Session (`2025-11-03`, `window_days = 15`, equal `20.0%` weights, `threshold = 60.0`):**
  - **2,148 scrips evaluated** (scrips with `>= 20` sessions up to `2025-11-03`).
  - **Risk Distribution:** **20 High Risk** (`score >= 60.0`), **66 Medium Risk** (`36.0 <= score < 60.0`), **2,062 Low Risk** (`score < 36.0`).
  - **All 20 Watchlist Shortlisted Scrips (`2025-11-03`, matching all 20 rows in `surveillance_alert_cases`):**
    `BINANIIND (76.0)`, `HYBRIDFIN (76.0)`, `INFOMEDIA (76.0)`, `LOTUSEYE (72.0)`, `SKMEGGPROD (72.0)`, `STALLION (72.0)`, `GUJRAFFIA (68.0)`, `KAUSHALYA (68.0)`, `RELIABLE (68.0)`, `TAKE (68.0)`, `BHAGYANGR (64.0)`, `ORTINGLOBE (64.0)`, `TDPOWERSYS (64.0)`, `ATLANTAA (60.0)`, `IZMO (60.0)`, `MASKINVEST (60.0)`, `NACLIND (60.0)`, `OCCL (60.0)`, `SOMATEX (60.0)`, `VIJIFIN (60.0)`.
  - **Spot-Verified Reference Calculations (`2025-11-03`):**
    - `BINANIIND`: `score=76.0`, `price_rise_pct=81.25`, `price_z=3.11`, `volume_z=3.24`, `band_hit_days=8`, `new_high_days=5`, `43` sessions.
    - `SKMEGGPROD`: `score=72.0`, `price_rise_pct=127.08`, `price_z=7.45`, `volume_z=3.75`, `band_hit_days=1`, `new_high_days=10`, `84` sessions; `1,770` participant trade rows, `10` RTR reversal pairs, `10` circular loops, `5` top counterparty pairs, `5` closed-trade profit makers.
    - `GUJRAFFIA`: `score=68.0`, `price_rise_pct=84.6`, `price_z=5.7`, `volume_z=5.25`, `band_hit_days=5`, `new_high_days=5`, `74` sessions; `1,235` participant trade rows, `10` reversal pairs, `10` circular loops, `5` counterparty pairs, `5` profit makers.
    - `TDPOWERSYS`: `score=64.0`, `price_rise_pct=140.61`, `price_z=3.25`, `volume_z=4.14`, `band_hit_days=0`, `new_high_days=5`, `179` sessions; `55,893` participant trade rows (`2025-10-14`..`2025-11-03`), `0` pairs/reversals/loops (no bilateral pair feed loaded for `TDPOWERSYS`), `5` profit makers.
    - `OCCL`: `score=60.0`, `price_rise_pct=69.02`, `price_z=4.69`, `volume_z=11.21`, `band_hit_days=4`, `new_high_days=5`, `80` sessions (`0` participant trade rows); on earlier session `2025-06-11`: `price_rise_pct=69.02 (1)`, `price_z=4.69 (5)`, `volume_z=11.21 (5)`, `band_hit_days=4 (1)`, `new_high_days=5 (3)`, `final_score=60.0` (verified in [`tests/test_surveillance_e2e.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/test_surveillance_e2e.py)).

### 1.3 Zero-Mock Data Policy & Dormant Feed Accounting

Every synthetic fixture, fabricated demat account, placeholder city (`MUMBAI`), fabricated trade execution count (`qty // 250`), dummy ticker (`ALPHATECH`, `NOVAENERGY`, `ORBITCEM`, `ZENITHBIO`, blue-chip placeholders), and fallback dummy participant generator has been stripped from ingestion pipelines and runtime services. Five relational tables intentionally hold **0 rows** until corresponding exchange/depository feeds arrive, and columns absent in raw feeds (`delivery_quantity` `0 / 333,974`, `buy_trade_count = 0`, `sell_trade_count = 0`, `algo_execution_flag = 0`) remain `NULL`/`0` rather than being synthesized:

| Empty / Partial Entity                            | Current Live State           | Upstream Exchange / Depository Feed Required                        |
| :------------------------------------------------ | :--------------------------- | :------------------------------------------------------------------ |
| `client_demat_accounts`                           | `0 rows`                     | NSDL / CDSL Depository Beneficiary Owner (BO) account & POA master  |
| `shareholding_summary`                            | `0 rows`                     | Exchange Quarterly Shareholding Pattern filing (XLS/XBRL)           |
| `large_shareholders_registry`                     | `0 rows`                     | Exchange >= 1% Public & Promoter Shareholder Registry               |
| `corporate_events_feed`                           | `0 rows`                     | Exchange Corporate Announcements & Capital Actions feed             |
| `price_dilution_factors`                          | `0 rows`                     | Corporate Action Price Dilution / Split / Bonus multiplier schedule |
| `broker_daily_summary`                            | `0 rows`                     | Exchange Trading Member Daily Volume & Wash Summary                 |
| `daily_market_eod.delivery_quantity`              | `NULL` (`0 / 333,974`)       | Exchange Daily Delivery / Deliverable Volume column (`DELIV_QTY`)   |
| `participant_daily_trades.{buy,sell}_trade_count` | `0` across all `58,898` rows | Granular participant order/trade count feed                         |

---

## 2. Top-Level System Architecture & Runtime Data Flow

```
  [ EXCHANGE FEEDS (.xlsx/.csv/.parquet) ]         [ CLIENT / BROWSER (Next.js 15 :3000) ]
    - result_part1.xlsx, result_part2.xlsx           - Dashboard (/), Investigation (/analysis/[sym])
    - client_data.xlsx                               - History (/history), Settings (/settings)
    - PAN_PAIR_GUJRAFFIA.xlsx, PAN_PAIR_SKMEGGPROD   - app/analyse/[symbol] -> redirect -> /analysis/[sym]
                     │                                                │
                     ▼                                                ▼  (/api/* Next.js rewrite)
  [ OFFLINE ETL PIPELINES (scripts/*.py) ]         [ MIDDLEWARE + SECURITY HEADERS (middleware.ts) ]
    - ingest_market_eod.py     (-> EOD + baselines)                   │
    - ingest_client_data.py    (-> KYC + trades)                      ▼
    - ingest_pan_pairs.py      (-> bilateral pairs)  [ FASTAPI GATEWAY (backend/main.py :8005) ]
                     │                               - CORSMiddleware + add_security_headers
                     └───────────────┬───────────────- Routers: surveillance, trade_matches, clients, auth
                                     ▼                                │
                    [ SQLALCHEMY ORM + SQLITE DB ]                    ▼
                    - backend/db/surveillance.db     [ DOMAIN SERVICES (backend/services/*) ]
                    - 15 tables, 23 indexes, 3 views - EODSurveillanceService (in-memory current_df,
                    - model_config.json (weights)      current_trades_df, current_pairs_df, OrderedDict<=64)
                                                     - ExcelDossierExporter (5-sheet .xlsx)
                                                     - AuthService, ClientService, TradeMatchesService
                                                                      │
                                                                      ▼
                                                     [ CORE ENGINE (pv_alert_surveillance.py) ]
                                                     - SurveillanceEngine (vectorized Pandas/NumPy)
                                                     - 5 PVASF parameters + DFS circular loops (3-5 hops)
```

### 2.1 Modular Relational Domain Architecture & Dialect Portability

- **Strictly Layered Backend Boundaries:** HTTP routes (`backend/routers/`) handle FastAPI query validation, RBAC (`Depends`), response headers (`X-Total-Count`, `Content-Disposition`), and file size/extension guards -> Services (`backend/services/`) execute statistical calculations, window filtering, caching, and workbook formatting -> Repositories (`backend/repositories/`) encapsulate SQLAlchemy queries -> Database engine (`backend/db/database.py`) binds declarative models (`backend/db/models.py`).
- **8 Functional Warehouse Modules:** Module 1 (`client_identity_master`, `client_demat_accounts`), Module 2 (`daily_market_eod`, `market_baseline_stats`), Module 3 (`participant_daily_trades`), Module 4 (`counterparty_trade_pairs`), Module 5 (`shareholding_summary`, `large_shareholders_registry`), Module 6 (`corporate_events_feed`, `price_dilution_factors`), Module 7 (`trading_session_calendar`, `broker_daily_summary`), Module 8 (`surveillance_alert_cases`, `portal_user_accounts`, `compliance_audit_logs`).
- **`DATABASE_URL` Switching:** [`backend/db/database.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/database.py) reads `DATABASE_URL` (default `sqlite:///./backend/db/surveillance.db`, enabling `check_same_thread=False` and `PRAGMA foreign_keys=ON` on connect for SQLite, plus `pool_pre_ping=True`). Switching to PostgreSQL or Teradata Vantage requires updating `DATABASE_URL` and applying [`backend/db/schema.sql`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql) with zero FastAPI route or React UI changes.

### 2.2 Network Topology, Ports & Security Headers

| Service Layer                          | Default Bind / Port                                                                    | Proxy / Access Path                                                                                                                                                      | Header & Transport Controls                                                                                                                                                                                                                                                                                                                                                                                                                    |
| :------------------------------------- | :------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Next.js 15 Frontend**                | `localhost:3000` (`next dev` / `next start`)                                           | [`next.config.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/next.config.mjs) rewrites `/api/:path*` -> `http://127.0.0.1:${BACKEND_PORT \|\| "8005"}/api/:path*` | [`middleware.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/middleware.ts) injects `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Cross-Origin-Opener-Policy: same-origin`, `X-DNS-Prefetch-Control: on`, `X-XSS-Protection: 1; mode=block`. `next.config.mjs` mirrors 5 of those headers (`/:path*`). |
| **FastAPI Backend**                    | `0.0.0.0:8005` (`BACKEND_PORT` / `PORT` fallback in `backend/main.py`)                 | Direct HTTP or proxied via Next.js `/api/*`                                                                                                                              | `CORSMiddleware` allows `localhost/127.0.0.1` on ports `3000`, `8000`, `8005`, exposes `Content-Disposition`, allows `GET/POST/PUT/DELETE/OPTIONS`; `add_security_headers` HTTP middleware adds `nosniff`, `DENY`, `XSS-Protection`, `Referrer-Policy`.                                                                                                                                                                                        |
| **Frontend Client API (`lib/api.ts`)** | Relative paths in browser, `NEXT_PUBLIC_API_URL \|\| http://127.0.0.1:8005` during SSR | [`lib/api.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts) (`getBaseHost()`)                                                                             | Sends `Authorization: Bearer <token>` only if `localStorage["pvasf_auth_token"]` is present and valid; `ensureAuthToken()` returns stored non-expired token or `null` (Clean-Slate SSO passthrough).                                                                                                                                                                                                                                           |

### 2.3 Market Calendar Contract vs. Session Storage

- [`backend/services/market_calendar_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/market_calendar_service.py) exposes `MarketCalendarService` backed by [`backend/data/market_calendar.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/data/market_calendar.json), which currently contains **only calendar year `"2026"`** (`8` exchange holidays and `1` special weekend Muhurat session on `2026-11-07` `18:15–19:15`). Weekend detection checks `weekday() >= 5` first (allowing `special_sessions` overrides), then checks `holidays`, else returns `OPEN`.
- Separately, `EODSurveillanceService.get_available_trading_dates()` queries `SELECT DISTINCT trade_date FROM daily_market_eod ORDER BY trade_date DESC` directly (or falls back to `self.current_df["Date"]` after in-memory CSV upload). The `trading_session_calendar` table (`179` rows synced 1:1 with `daily_market_eod`) is NOT currently queried by `MarketCalendarService` or the `/dates` router.

### 2.4 Pre-Consolidated Pricing, In-Memory LRU Cache & Background Pre-Warming

When [`backend/services/surveillance_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py) initializes `EODSurveillanceService` (instantiated as module singleton `service = EODSurveillanceService()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py)):

1. Loads **weights & threshold** via `_load_persisted_config()`.
2. Loads all **`daily_market_eod`** rows ordered `(symbol ASC, trade_date ASC)` into `self.current_df`, builds `self._ticker_set`, and calls `_assign_empirical_band()` to populate `"Band" = (UpperCircuitLimit - PrevClose) / PrevClose` wherever `PrevClose > 0` and `UpperCircuitLimit > 0`.
3. Loads all **`participant_daily_trades`** rows into `self.current_trades_df` and all **`counterparty_trade_pairs`** rows into `self.current_pairs_df`.
4. Initializes `self._summary_cache: OrderedDict[str, List[Dict[str, Any]]] = OrderedDict()` capped at **`64` LRU entries** (keyed by `"{CACHE_VERSION}_{resolved_date}_{eff_window}_{exchange}_{threshold}_{sorted_weights}"`, where `CACHE_VERSION = "v2"`). Legacy disk summary JSON caching (`CACHE_DIR = backend/data/.cache_summaries`) was removed on write/read; `_invalidate_caches()` clears `self._summary_cache` and removes any lingering stale `.json` files in `CACHE_DIR`.
5. Spawns a **background daemon thread** executing `_prewarm_recent_dates()`, which iterates `get_available_trading_dates()[:10]` and calls `get_scrips_summary(as_of_date=d)` so dashboard date switching hits RAM immediately once warm-up finishes.

---

## 3. Complete File-by-File Codebase Inventory

Every active source, config, script, and test file in the repository was verified with exact line counts:

### 3.1 Root Workspace & Build Configuration Files

| File                                                                                                   | Lines  | Purpose & Key Configuration                                                                                                                                                                                                                                                                  |
| :----------------------------------------------------------------------------------------------------- | :----: | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`pv_alert_surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py) | `1225` | Standalone PVASF scoring engine (`SurveillanceEngine`, `SurveillanceConfig`, `MarketMetricsResult`, `ParticipantAuditResult`, `ScripSurveillanceReport`, `normalize_columns`, CSV `run_pipeline`, CLI `main`)                                                                                |
| [`package.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/package.json)                         |  `42`  | `next@^15.0.0`, `react@^19.0.0`, `recharts@^2.15.0`, `@mui/material@^9.3.1`, `@mui/x-charts@^9.11.1`, `lucide-react@^0.468.0`, `tailwindcss@^3.4.17`, `typescript@^5.7.2`; scripts `dev` (`concurrently` backend + Next), `backend`, `build`, `start`, `lint`, `test` (`pytest`), `test:e2e` |
| [`next.config.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/next.config.mjs)                   |  `36`  | Rewrites `/api/:path*` -> `127.0.0.1:${BACKEND_PORT \|\| 8005}/api/:path*`, `outputFileTracingRoot`, HTTP security headers                                                                                                                                                                   |
| [`middleware.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/middleware.ts)                       |  `26`  | Next.js edge/middleware security header enforcement excluding `_next/static`, `_next/image`, `favicon.ico`                                                                                                                                                                                   |
| [`tsconfig.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tsconfig.json)                       |  `21`  | Strict TypeScript (`strict: true`, `@/*` path alias to `./*`)                                                                                                                                                                                                                                |
| [`tailwind.config.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tailwind.config.ts)             |  `34`  | `darkMode: ["class"]`, HSL CSS theme variables (`border`, `card`, `primary`, etc.), `tailwindcss-animate`                                                                                                                                                                                    |
| [`postcss.config.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/postcss.config.mjs)             |  `—`   | Tailwind PostCSS configuration                                                                                                                                                                                                                                                               |
| [`.eslintrc.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/.eslintrc.json)                     |  `3`   | Extends `next/core-web-vitals`                                                                                                                                                                                                                                                               |
| [`pytest.ini`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pytest.ini)                             |  `3`   | `pythonpath = .`, `testpaths = tests`                                                                                                                                                                                                                                                        |
| [`.env.example`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/.env.example)                         |  `29`  | Env template (`NODE_ENV`, `DATABASE_URL`, `NEXT_PUBLIC_API_URL`; see §12.2 for line 14 formatting typo & stale port `8000` comment)                                                                                                                                                          |
| [`backend/requirements.txt`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/requirements.txt) |  `11`  | `fastapi>=0.100.0`, `uvicorn[standard]>=0.22.0`, `pydantic>=2.0.0`, `python-multipart>=0.0.6`, `pandas>=2.0.0`, `numpy>=1.24.0`, `openpyxl>=3.1.0`, `sqlalchemy>=2.0.0`, `aiosqlite>=0.19.0`, `httpx>=0.24.0`, `pytest>=7.0.0`                                                               |
| Root `requirements.txt` & `surveillance_schema.sql`                                                    |  `—`   | Root dependency manifest & byte-identical copy of `backend/db/schema.sql` (`diff` verified)                                                                                                                                                                                                  |

### 3.2 Ingestion, Packaging & Verification Scripts (`scripts/`) and Tests (`tests/`)

| File                                                                                                                                 | Lines | Purpose                                                                                                                                                                                                                                                               |
| :----------------------------------------------------------------------------------------------------------------------------------- | :---: | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`scripts/ingest_market_eod.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py)                       | `455` | Multi-format EOD ETL (`.xlsx/.xls/.csv/.parquet/.feather`), `COLUMN_ALIASES`, `.droplevel(0)` 180D rolling baseline writer, atomic upserts, `trading_session_calendar` sync                                                                                           |
| [`scripts/ingest_client_data.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py)                     | `300` | Participant trade ETL (`client_data.xlsx`), PAN 4th-char classification, `PROP` pool IDs, zero-fake-demat enforcement, batch upsert                                                                                                                                   |
| [`scripts/ingest_pan_pairs.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_pan_pairs.py)                         | `196` | Bilateral matched pair ETL (`PAN_PAIR_GUJRAFFIA.xlsx`, `PAN_PAIR_SKMEGGPROD.xlsx`), `DUMMY_SCRIPS` purge, Logic 1 & Logic 2 storage                                                                                                                                   |
| [`scripts/generate_sample_data_package.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/generate_sample_data_package.py) | `327` | Exports **13** SQLite domain tables (excluding `portal_user_accounts`, `compliance_audit_logs`) to `PVASF_Production_Full_Data.xlsx`, `PVASF_Sample_Data_Package/PVASF_Sample_Data_Package.xlsx`, `PVASF_Sample_Data_Package.zip`, and 13 CSVs (`sample_data_feeds/`) |
| [`scripts/cross_verify_data_parity.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/cross_verify_data_parity.py)         | `232` | Compares raw SQLite calculations vs live FastAPI `/api/v1/surveillance/*` payloads                                                                                                                                                                                    |
| [`scripts/verify_e2e.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/verify_e2e.mjs)                                   | `195` | Multi-role E2E verifier (Admin/Analyst/Viewer auth, RBAC 403 checks, weight update/audit/restore, SSR checks)                                                                                                                                                         |
| [`scripts/test_frontend_routes.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/test_frontend_routes.mjs)               | `196` | HTTP route smoke verifier for `/`, `/history`, `/settings`, `/analysis/*`, `/analyse/*` redirect                                                                                                                                                                      |
| [`scripts/test_frontend_api.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/test_frontend_api.mjs)                     | `120` | Verifies 14 live API contracts through the Next.js proxy                                                                                                                                                                                                              |
| [`tests/conftest.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/conftest.py)                                             | `46`  | Online `sqlite3.backup` isolation to temp DB + `PVASF_STRICT_AUTH=true` + session cleanup                                                                                                                                                                             |
| [`tests/test_surveillance_e2e.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/test_surveillance_e2e.py)                   | `517` | 22 pytest integration tests across 6 test classes (DB, ORM, Math, Leak Guard, API/RBAC, Security)                                                                                                                                                                     |
| [`tests/test_core_logic_fixes.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/test_core_logic_fixes.py)                   | `568` | 17 pytest unit/regression tests covering edge cases, Excel exporter, shareholding, participants, and filters                                                                                                                                                          |

### 3.3 Next.js App Router Pages (`app/`)

| File                                                                                                                   | Lines | Purpose                                                                                                                               |
| :--------------------------------------------------------------------------------------------------------------------- | :---: | :------------------------------------------------------------------------------------------------------------------------------------ |
| [`app/layout.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/layout.tsx)                                     | `21`  | Root HTML/Body shell wrapping `<UserProvider>` and `<AppShell>`                                                                       |
| [`app/globals.css`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/globals.css)                                   |  `—`  | Tailwind directives, semantic light/dark CSS tokens, `@media print` A4 page rules (`275mm` container, `hide-on-print`)                |
| [`app/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx)                                         | `289` | Primary Triage Watchlist Dashboard (`Suspense`-wrapped), URL query sync (`windowDays`, strips stale `exchange`), risk KPI filter tabs |
| [`app/analysis/[symbol]/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/analysis/%5Bsymbol%5D/page.tsx) |  `6`  | Async dynamic route rendering `<InvestigationWorkspace symbol={symbol} />`                                                            |
| [`app/analyse/[symbol]/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/analyse/%5Bsymbol%5D/page.tsx)   |  `6`  | UK spelling compatibility route performing permanent SSR `redirect('/analysis/${symbol}')`                                            |
| [`app/history/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/history/page.tsx)                         | `289` | Immutable Regulatory Audit Trail viewer with action/user/date filtering and client-side CSV export                                    |
| [`app/settings/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/settings/page.tsx)                       | `431` | Model Configuration calibration UI (`SETTING_TABS = ["Model Configuration"]`, sliders, Auto-Balance, Scoring Matrix)                  |
| [`app/error.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/error.tsx)                                       | `64`  | Global error boundary (`Try Again` reset + link to `/`)                                                                               |
| [`app/not-found.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/not-found.tsx)                               | `48`  | Custom 404 recovery page (`Return to Watchlist Dashboard`)                                                                            |

### 3.4 Investigation & Dashboard Components (`components/`)

| File                                                                                                                                                                 |    Lines    | Purpose                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| :------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------: | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`components/layout/app-shell.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/layout/app-shell.tsx)                                                 |    `530`    | Persistent top navigation (`Watchlist`, `System History`, `Model Settings`), `⌘K`/`Ctrl+K` quick ticker search modal, 5-min background alert bell poll, officer badge                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| [`components/dashboard/alerts-table.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx)                                     |    `926`    | Interactive triage table with Risk tier cards, 2-tier toolbar (search, A-Z range chips, 5 anomaly trigger toggles, CSV export), sticky sortable headers, pagination                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| [`components/investigation/investigation-workspace.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx)       |    `697`    | 5-tab deep-dive workspace (`overview`, `shareholders`, `announcements`, `actions`, `participants`), concurrent data load, `Baseline Depth` & `Feed Gap` diagnostics, Fullscreen Chart Modal, Expand Workspace (`ESC`), Excel & PDF export triggers                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| [`components/investigation/charts.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx)                                         |   `1577`    | `CombinedMarketChart` (Recharts `ComposedChart`), `ParameterRadarChart` (`@mui/x-charts/RadarChart`), `SurveillanceStatisticalDeck`, `AnomalyEventMatrixChart`, `ChartGuideButton`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| [`components/investigation/surveillance-dossier-pdf.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx)     |   `1240`    | Interactive print-preview modal rendering 5 sequential A4 pages (`50%–150%` zoom, vector SVG radar, `@media print` triggers `window.print()`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| [`components/investigation/client-360-drawer.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/client-360-drawer.tsx)                   |    `112`    | Slide-over KYC & Demat drawer (available for PAN drilldown; see §9.3/§12.2 regarding workspace wiring)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| [`components/investigation/fullscreen-chart-modal.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/fullscreen-chart-modal.tsx)         |    `77`     | Full-viewport overlay hosting enlarged `CombinedMarketChart` with `ESC` dismiss                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| [`components/investigation/tabs/shared.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shared.tsx)                               |    `131`    | Shared UI primitives (`formatINR` `Cr/L` badges, `ForensicTableWrapper`, `AuditCard`) & tab exports ([`tabs/index.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/index.ts), `6` lines)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| [`components/investigation/tabs/overview-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/overview-tab.tsx)                   |    `138`    | `OverviewTab`: hosts `CombinedMarketChart`, `ParameterRadarChart`, `SurveillanceStatisticalDeck`, `AnomalyEventMatrixChart`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| [`components/investigation/tabs/shareholders-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shareholders-tab.tsx)           |    `509`    | `ShareholdersTab`: quarterly float & promoter/public evolution, client-side share reconstruction, >=1% shareholder registry with PAN badges & pledge highlights                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| [`components/investigation/tabs/announcements-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/announcements-tab.tsx)         |    `90`     | `AnnouncementsTab`: corporate announcements correlated within surveillance window                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| [`components/investigation/tabs/corporate-actions-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/corporate-actions-tab.tsx) |    `94`     | `CorporateActionsTab`: Bonus/Split/Dividend/Rights ledger with dilution multiplier badges                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| [`components/investigation/tabs/participants-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/participants-tab.tsx)           |    `593`    | `ParticipantsTab`: Row 1 Pos/Neg LTP push tables (`Scrip Mvmt %` footer), Row 2 Volume Dominance & Bilateral Counterparty Pairs (`p1 ⇄ p2`), Row 3 Profit Makers (`Cr/L`), Row 4 Reverse/Wash (RTR) & Circular Trade Loops                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `components/ui/*` (`8` files)                                                                                                                                        | `760` total | [`trading-date-picker.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/trading-date-picker.tsx) (`328`), [`info-tooltip.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/info-tooltip.tsx) (`192`), [`metric-help.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/metric-help.tsx) (`71`), [`toast.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/toast.tsx) (`57`), [`badge.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/badge.tsx) (`38`), [`card.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/card.tsx) (`35`), [`button.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/button.tsx) (`26`), [`input.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/ui/input.tsx) (`14`) |

### 3.5 Frontend Client State, API Proxy & Metric Dictionary (`lib/`)

| File                                                                                           | Lines | Purpose                                                                                                                                                                                                                                             |
| :--------------------------------------------------------------------------------------------- | :---: | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`lib/api.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts)                     | `660` | TypeScript DTOs (`ScripSummary`, `ScripDetail`, `ParticipantAudit`, `ClientDetail`, `TradeRow`), URL helper, Clean-Slate JWT storage & cookie sync, authenticated fetch wrappers (`fetchWatchlist`, `fetchScripDetail`, `downloadScripExcel`, etc.) |
| [`lib/user-context.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/user-context.tsx) | `327` | React Context `UserProvider` managing SSO passthrough (`defaultActiveUser` `Admin` when unauthenticated), token validation, audit-log refresh, and role helper APIs                                                                                 |
| [`lib/metric-help.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/metric-help.ts)     | `40`  | Plain-English explanatory text dictionary consumed by `MetricHelpPopover` / tooltips                                                                                                                                                                |
| [`lib/utils.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/utils.ts)                 |  `6`  | `cn()` utility (`clsx` + `tailwind-merge`)                                                                                                                                                                                                          |

### 3.6 FastAPI Backend Tiers (`backend/`)

| File                                                                                                                                           |    Lines    | Purpose                                                                                                                                                                                                               |
| :--------------------------------------------------------------------------------------------------------------------------------------------- | :---------: | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`backend/main.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/main.py)                                                           |    `108`    | FastAPI v2.5.0 entry, lifespan DB init + portal user bootstrap, CORS (`3000/8000/8005`), HTTP security headers, mounts 4 routers, Uvicorn `:8005`                                                                     |
| [`backend/security.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/security.py)                                                   |    `222`    | PBKDF2-HMAC-SHA256 (`100,000` rounds, 16-byte salt), 24h HMAC-SHA256 tokens, prod secret guard, `PVASF_STRICT_AUTH` toggle vs `DEFAULT_USER` Admin passthrough, `require_admin`/`require_analyst`/`require_viewer`    |
| [`backend/db/__init__.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/__init__.py)                                             |    `24`     | Package export of DB session & ORM entities                                                                                                                                                                           |
| [`backend/db/database.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/database.py)                                             |    `78`     | `DATABASE_URL` engine, SQLite `PRAGMA foreign_keys=ON` listener, `SessionLocal`, `get_db()`, `init_db()`                                                                                                              |
| [`backend/db/models.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/models.py)                                                 |    `347`    | SQLAlchemy 2.0 Declarative ORM definitions across all 15 physical tables                                                                                                                                              |
| [`backend/db/schema.sql`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql)                                               |    `466`    | Authoritative 15-table ANSI/SQLite DDL, constraints, indexes, and 3 analytical SQL views                                                                                                                              |
| [`backend/db/seed.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/seed.py)                                                     |    `164`    | Idempotent table + view creation and 4 portal officer accounts (`seed_database()`); zero fake market/KYC records                                                                                                      |
| [`backend/db/model_config.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/model_config.json)                                 |    `11`     | Active persisted Equal-Weight configuration (`20.0%` x 5, `threshold = 60.0`)                                                                                                                                         |
| [`backend/data/market_calendar.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/data/market_calendar.json)                       |    `55`     | 2026 Exchange holiday schedule (8 holidays + Diwali Muhurat `2026-11-07`)                                                                                                                                             |
| [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py)                           |    `306`    | 12 surveillance routes (`/health`, `/dates`, `/watchlist`, `/scrips`, `/scrip/{id}`, `/participants`, `/shareholding-breakdown`, `/corporate-actions`, `/export-excel`, `/weights` GET/POST, `/upload-eod`)           |
| [`backend/routers/auth.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/auth.py)                                           |    `222`    | 7 auth/RBAC/audit routes + `LoginRateLimiter(max_attempts=25, window_seconds=60, lockout_seconds=30)`                                                                                                                 |
| [`backend/routers/trade_matches.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/trade_matches.py)                         |    `158`    | 6 logical trade-match routes (7 decorators including `""` alias) with router-level `get_current_user` dependency                                                                                                      |
| [`backend/routers/clients.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/clients.py)                                     |    `61`     | `/api/v1/clients/pan/{pan}` Client 360° lookup with automatic `LOOKUP_CLIENT_PAN` audit logging                                                                                                                       |
| [`backend/repositories/client_identity_repo.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/client_identity_repo.py) |    `25`     | `ClientIdentityRepository` PAN & search queries                                                                                                                                                                       |
| [`backend/repositories/client_demat_repo.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/client_demat_repo.py)       |    `26`     | `ClientDematRepository` beneficiary demat queries                                                                                                                                                                     |
| [`backend/repositories/trade_matches_repo.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py)     |    `267`    | `TradeMatchesRepository` (`_pan_token` SHA-256 deterministic 12-digit integer hashing over `counterparty_trade_pairs`)                                                                                                |
| [`backend/schemas/`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/schemas/__init__.py) (`4` files)                                  | `357` total | Pydantic schemas: `common.py` (`123`), `trade_matches.py` (`125`), `clients.py` (`51`), `__init__.py` (`58`)                                                                                                          |
| [`backend/services/surveillance_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py)         |   `1310`    | Main orchestration layer: DB loading, LRU cache, date resolution, dilution lookups, watchlist & detail computation, shareholder metrics, participant forensics, shareholding breakdown, corporate actions, CSV upload |
| [`backend/services/excel_exporter.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py)                     |   `1418`    | `ExcelDossierExporter` building 5-worksheet `.xlsx` compliance dossier with Excel formulas (`=SUM`, `=AVERAGE`, `=D*(E*20)`)                                                                                          |
| [`backend/services/auth_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/auth_service.py)                         |    `226`    | Authentication, audit logging, user creation, role update, and toggle with last-active-Admin lockout protection                                                                                                       |
| [`backend/services/trade_matches_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/trade_matches_service.py)       |    `102`    | Paginated trade match, wash summary, algo breakdown, and participant query wrapper                                                                                                                                    |
| [`backend/services/market_calendar_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/market_calendar_service.py)   |    `67`     | Static 2026 JSON holiday & weekend trading status lookup                                                                                                                                                              |
| [`backend/services/client_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/client_service.py)                     |    `66`     | Client 360° profile assembler joining KYC, demat accounts, and active `ParticipantDailyTrade.trading_member_id`                                                                                                       |

---

## 4. ETL Ingestion Pipelines & Zero-Dummy Data Hygiene

### 4.1 Universal Market EOD & Baseline Ingestion ([`scripts/ingest_market_eod.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py))

Processes `.xlsx`, `.xls`, `.csv`, `.parquet`, and `.feather` exchange feeds (CLI positional paths, directories, or defaults `result_part1.xlsx` + `result_part2.xlsx`, plus `--wipe`/`--fresh` and `--db` options):

1. **Flexible Column Aliasing (`COLUMN_ALIASES`)**: Case-insensitive resolution mapping raw exchange headers (e.g., `SCRIP_SYMBOL` / `TICKER` -> `symbol`, `TOTTRDQTY` -> `total_traded_quantity`, `TOTTRDVAL` -> `total_traded_value`, `DELIV_QTY` -> `delivery_quantity`, `UPPER_BAND` -> `upper_circuit_limit`) into canonical schema columns.
2. **OHLC & Nullable Field Hygiene**: Coerces missing OHLC values to `close_price`, computes fallback `total_traded_value = qty * close`, keeps missing `delivery_quantity` as `NULL` (so live `daily_market_eod.delivery_quantity` remains `NULL` for `333,974 / 333,974` rows), deduplicates on `(symbol, trade_date)` keeping `"last"`.
3. **Rolling Baseline Computation (`calculate_baselines`)**: Sorts strictly by `["symbol", "trade_date"]` and computes `.droplevel(0)` aligned columns for **`market_baseline_stats`**:
   - `base_price_180d = close_price.shift(180).fillna(first_close)`
   - `baseline_volume_mean` = rolling `180`-row mean (`min_periods=1`) of `total_traded_quantity` _(raw daily volume — note difference vs runtime 15D rolling mean Z-score baseline described in §12.2 & §12.3)_
   - `baseline_volume_std` = rolling `180`-row std (`min_periods=2`, `fillna(0.0)`) of `total_traded_quantity`
   - `return_mean_180d` = rolling `180`-row mean (`min_periods=1`) of `daily_return`
   - `return_std_180d` = rolling `180`-row std (`min_periods=2`, `fillna(0.02)`) of `daily_return`
   - `peak_high_180d` = rolling `180`-row max (`min_periods=1`) of `day_high_price`
     _(Note on incremental ingestion: because `calculate_baselines()` operates only on the newly loaded input DataFrame without querying prior SQLite sessions, incremental small-batch uploads compute truncated rolling windows unless combined with trailing `180+` history.)_
4. **Atomic SQLite Write & Calendar Sync**: Creates unique index `uk_market_baseline_stats_sym_date`, performs idempotent `ON CONFLICT(symbol, trade_date) DO UPDATE` upserts into `daily_market_eod` and `market_baseline_stats`, inserts distinct ingested dates into `trading_session_calendar` (`is_trading_day = 1`), and runs `ANALYZE;`.

### 4.2 Participant Execution & PAN Classification ([`scripts/ingest_client_data.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py))

Loads `client_data.xlsx` into `client_identity_master` (`58,897` rows) and `participant_daily_trades` (`58,898` rows across `TDPOWERSYS`, `SKMEGGPROD`, `GUJRAFFIA`):

1. **Deterministic Proprietary Omnibus PANs**: Rows missing `client_pan` receive deterministic `"PROP" + tm_id.zfill(5) + "P"` and `"PROPRIETARY TRADING POOL - TM {tm_id}"`.
2. **PAN 4th-Character Tax Classification (`classify_entity`)**: Maps character index `3` of uppercase PAN: `P -> INDIVIDUAL`, `C -> CORPORATE`, `H -> HUF`, `F -> PARTNERSHIP_LLP`, `T -> TRUST`, `A -> AOP`, `B -> BOI`, `G -> GOVERNMENT`, `J -> ARTIFICIAL_JURIDICAL`, `L -> LOCAL_AUTHORITY`; overrides to `PROPRIETARY` when `cat == "0"` or PAN starts with `"PROP"`.
3. **Zero Fabricated Demographics or Trade Counts**:
   - Registers KYC rows into `client_identity_master` with `residential_city = NULL`, `registration_date = min(trade_date)`, `risk_profile_grade = 'STANDARD'`.
   - Explicitly executes `DELETE FROM client_demat_accounts;` keeping depository accounts empty until NSDL/CDSL feeds are connected.
   - Computes `same_broker_wash_quantity = minimum(Buy, Sell)` when both `Buy > 0` and `Sell > 0`, and sets `buy_trade_count = 0`, `sell_trade_count = 0` unless genuine exchange counts exist in the feed.

### 4.3 Bilateral Matched Trade Pairs ([`scripts/ingest_pan_pairs.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_pan_pairs.py))

Loads `PAN_PAIR_GUJRAFFIA.xlsx` (`2,713` rows spanning `2025-10-14`..`2025-10-21`) and `PAN_PAIR_SKMEGGPROD.xlsx` (`3,987` rows for `2025-11-03`) totaling **6,700 genuine bilateral pairs**:

1. **Schema Check & Synthetic Purge**: Verifies/adds `pairwise_ltp_push_value_logic_2`, purges `DUMMY_SCRIPS` (`ALPHATECH`, `NOVAENERGY`, `ORBITCEM`, `ZENITHBIO`, plus 11 blue-chip tickers) and clears prior target rows for `GUJRAFFIA` and `SKMEGGPROD`.
2. **Dual-Logic Preservation, Zero Active Scoring Noise**: Stores both Logic 1 (`pairwise_ltp_push_value`) and Logic 2 (`pairwise_ltp_push_value_logic_2`) columns, registers missing buyer/seller PANs into `client_identity_master`, flags `is_same_broker_wash = (buyer_tm_id == seller_tm_id)` (`179` rows in `SKMEGGPROD`, `55` rows in `GUJRAFFIA`), and sets `algo_execution_flag = 0`. Runtime participant forensics intentionally ignores pairwise LTP push columns to avoid thin-liquidity statistical noise.

### 4.4 Exchange Sample & Production Packaging ([`scripts/generate_sample_data_package.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/generate_sample_data_package.py))

Exports **13 domain tables** (intentionally excluding internal auth/audit tables `portal_user_accounts` and `compliance_audit_logs`) into:

- Individual CSVs inside `PVASF_Sample_Data_Package/sample_data_feeds/*.csv`
- `PVASF_Sample_Data_Package/PVASF_Sample_Data_Package.xlsx` (bounded sample rows), `~/Downloads/PVASF_Sample_Data.xlsx`, and `PVASF_Sample_Data_Package.zip` (`1.3M`)
- `PVASF_Production_Full_Data.xlsx` (`984K`, full dump across populated tables)

---

## 5. Core PVASF Surveillance Engine & Scoring Model

All statistical scoring lives in [`SurveillanceEngine`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L243) within [`pv_alert_surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py) (`1,225` lines). Every evaluated scrip must satisfy `len(df) >= min_required` where `min_required = recent_days + 5` (default `20` sessions), and uses `effective_lookback = min(lookback_days, max(5, len(df) - recent - 1))`.

### 5.1 Exact Mathematical Formulations & 5-Parameter Thresholds

$$\text{Composite Risk Score} = \text{round}\!\left(\sum_{i=1}^{5} \frac{w_i \times \text{Score}_i}{5.0},\; 2\right), \quad \text{Score}_i \in \{0, 1, 3, 5\}, \quad \sum_{i=1}^{5} w_i = 100.0$$

|   #   | Parameter Key      | Exact Engine Formula (`SurveillanceEngine.calculate_core_metrics`)                                                                                                                                                                                                              | Active Weight $w_i$ | Tier Scoring Boundaries ($\text{Score}_i$)                                                              |
| :---: | :----------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :-----------------: | :------------------------------------------------------------------------------------------------------ |
| **1** | `price_rise`       | $\displaystyle \text{PriceRise\%} = \frac{\max_{t \in [T-R+1, T]}(\text{High}_t) - P_{\text{base}}}{\max(10^{-4},\; P_{\text{base}})} \times 100$ <br/> where $P_{\text{base}} = \text{Close}_{\max(0,\, N - (180+1))} \times \text{dilution\_multiplier}$                      |       `20.0%`       | `< 15%` -> `0`<br/>`15% <= pct <= 75%` -> `1`<br/>`75% < pct <= 150%` -> `3`<br/>`pct > 150%` -> `5`    |
| **2** | `price_z`          | Let $X_t = \frac{1}{R}\sum_{j=t-R+1}^{t} \left(\frac{\text{Close}_j - \text{Close}_{j-1}}{\text{Close}_{j-1}} \times 100\right)$<br/>$\displaystyle Z_P = \frac{X_{\text{latest}} - \mu(X_{\text{bg}})}{\sigma(X_{\text{bg}})}$, $\quad \text{bg} = [-(L_{\text{eff}}+1) : -1]$ |       `20.0%`       | `< 1.645` -> `0`<br/>`>= 1.645` -> `1` (95th)<br/>`>= 2.33` -> `3` (99th)<br/>`>= 3.09` -> `5` (99.9th) |
| **3** | `volume_z`         | Let $V_t = \frac{1}{R}\sum_{j=t-R+1}^{t} \text{Volume}_j$<br/>$\displaystyle Z_V = \frac{V_{\text{latest}} - \mu(V_{\text{bg}})}{\sigma(V_{\text{bg}})}$, $\quad \text{bg} = [-(L_{\text{eff}}+1) : -1]$                                                                        |       `20.0%`       | `< 1.645` -> `0`<br/>`>= 1.645` -> `1` (95th)<br/>`>= 2.33` -> `3` (99th)<br/>`>= 3.09` -> `5` (99.9th) |
| **4** | `band_persistence` | $\displaystyle \text{BandHitDays} = \sum_{t=T-R+1}^{T} \mathbb{I}\!\left(\frac{\text{High}_t - \text{Close}_{t-1}}{\text{Close}_{t-1}} \ge 0.90 \times \text{Band}_t\right)$                                                                                                    |       `20.0%`       | `0–2 days` -> `0`<br/>`3–5 days` -> `1`<br/>`6–9 days` -> `3`<br/>`>= 10 days` -> `5`                   |
| **5** | `new_high`         | $\displaystyle \text{NewHighDays} = \sum_{t=T-R+1}^{T} \mathbb{I}\!\left(\text{High}_t > \max_{k=t-L_{\text{eff}}}^{t-1} \text{High}_k\right)$, `min_periods = min(15, L_eff)`                                                                                                  |       `20.0%`       | `0 days` -> `0`<br/>`1–4 days` -> `1`<br/>`5–9 days` -> `3`<br/>`>= 10 days` -> `5`                     |

_Note:_ $R = \text{recent\_days}$ (`15` default), $L = \text{lookback\_days}$ (`180` default), $L_{\text{eff}} = \min(180, \max(5, N - R - 1))$, and `zscore_stats()` returns `0.0` if `sigma < 1e-6` or fewer than `2` background observations exist.

### 5.2 Dilution Normalization, Empirical Circuit Bands & Gaussian/MAD Outliers

1. **Corporate Action Dilution Adjustment (`_get_dilution_multiplier`)**:
   Queries `price_dilution_factors` (`split_multiplier`, default `1.0`) scoped to `valid_from_date <= cutoff` and `valid_thru_date >= cutoff`. Adjusted base price equals `max(close_t180 * dilution_multiplier, 1e-4)` (if `close_t180 == 0`, fallback `1e-4`). Note that `get_scrips_summary()` / `get_scrip_detail()`'s UI headline `summary.price_change_pct` compares `latest_close` vs `close_{t-180} * dilution_multiplier`, whereas Metric 1 (`price_rise_pct`) compares **`last15_high`** (`High` max in window) vs adjusted `close_{t-180}`.
2. **Daily Empirical Circuit Bands vs. 99th-Quantile Fallback (`compute_daily_event_flags`)**:
   - First inspects whether empirical `"Band"` column (populated by `EODSurveillanceService._assign_empirical_band()` as `(UpperCircuitLimit - PrevClose) / PrevClose`) or raw `(UpperCircuitLimit, PrevClose)` pairs have at least `recent` valid rows (`>= 15`).
   - Any individual `NaN` rows within `daily_bands` are filled with the fallback quantile tier derived from the 99th percentile (`q=0.99`) of historical intraday high returns `(High_t - Close_{t-1}) / Close_{t-1}`: `<= 0.03 -> 2%`, `<= 0.075 -> 5%`, `<= 0.15 -> 10%`, else `20%`.
   - `resolved_band` equals the most recent non-null band value (`last_valid_band.iloc[-1]`).
3. **Dual Parametric + Robust Outlier Diagnostics**:
   Alongside standard Gaussian Z-scores and exact threshold prices/volumes ($\mu + \{1.645, 2.33, 3.09\} \times \sigma$), `calculate_core_metrics()` calculates the Median-Absolute-Deviation Modified Z-Score:
   $$\text{Mod } Z = 0.6745 \times \frac{X_{\text{latest}} - \text{Median}(X_{\text{bg}})}{\text{Median}\!\left(|X_{\text{bg}} - \text{Median}(X_{\text{bg}})|\right)} \quad (\text{or } 0.0 \text{ if } \text{MAD} < 10^{-6})$$

### 5.3 Composite Score, Dynamic Risk Tiering & Active Calibration ([`backend/db/model_config.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/model_config.json))

- Active configuration persisted in [`backend/db/model_config.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/model_config.json):
  - `weights`: `{"price_rise": 20.0, "price_z": 20.0, "volume_z": 20.0, "band_persistence": 20.0, "new_high": 20.0}`
  - `threshold`: `60.0` (updated `2026-11-03T10:29:02.829834+00:00`)
- Dynamic Risk & Status assignment in [`_risk_and_status()`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L478-L485):
  - `med_thresh = max(10.0, round(threshold * 0.6))` (`= 36.0` when `threshold = 60.0`)
  - `score >= threshold` (`>= 60.0`) -> `risk = "High"`, `status = "Open"`, `watchlist = True`
  - `med_thresh <= score < threshold` (`36.0–59.99`) -> `risk = "Medium"`, `status = "Under review"`, `watchlist = False`
  - `score < med_thresh` (`< 36.0`) -> `risk = "Low"`, `status = "Normal"`, `watchlist = False`

### 5.4 Three-Tier Configuration Recovery & Standalone CLI Pipeline

- **Configuration Boot Recovery (`_load_persisted_config`):**
  1. **Tier 1 (Disk JSON):** Reads `backend/db/model_config.json`.
  2. **Tier 2 (Immutable Audit Recovery):** If missing/corrupt, queries latest `SysAuditLog` with `action == "UPDATE_MODEL_WEIGHTS"` (`compliance_audit_logs`), parses `thresholds? (val)` via regex and `model weights ({...})` via `ast.literal_eval`, then re-writes `model_config.json`.
  3. **Tier 3 (Code Defaults):** Falls back to `SurveillanceConfig()` (`20.0%` equal weights, `threshold = 60.0`).
- **Standalone CLI Runner (`pv_alert_surveillance.py:run_pipeline` & `main()`):** Supports headless execution against CSV files (`--prices`, `--bands`, `--shareholding`, `--announcements`, `--trades`, `--threshold`, `--export`), printing ASCII score dashboards (`print_dashboard`) without FastAPI or SQLite.

---

## 6. Participant Forensics, Graph Loops, Client 360° & Trade Matches

### 6.1 Six-Pillar Participant Conduct Forensics ([`analyze_participants`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L553) & [`get_scrip_participants`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L891))

Unlike summary scoring (cached across all scrips per observation date), participant forensics execute **dynamically on demand** when an analyst opens `/analysis/[symbol]` or requests an Excel export:

- **Observation Date & Trading-Session Window Slicing (`get_scrip_participants`)**:
  - Filters `daily_market_eod` for the ticker up to `as_of_date`, extracts the chronological list of `DateStr` sessions, and takes `recent_dates = eod_dates[-eff_window:]` (default trailing **15 active trading sessions** of the scrip).
  - Filters `self.current_trades_df` and `self.current_pairs_df` strictly where `symbol == ticker` AND `DateStr.isin(recent_dates)` (if trade/pair data has no overlapping dates with the latest 15 market sessions, the forensic tables accurately show empty arrays rather than leaking stale sessions).
  - Total window market volume `total_exch_vol = sum(Volume)` over `recent_dates`; net 15-day scrip price movement $\Delta P_{\text{window}} = \text{Close}_{\text{end}} - \text{Close}_{\text{start}}$ (`df_recent["Close"].iloc[-1] - df_prev_before_window` or earliest close).

Six sub-analyses are returned inside `ParticipantAuditResult`:

1. **Positive / Negative / Net LTP Contribution (Columns `pos_ltp_contributors[:5]`, `neg_ltp_contributors[:5]`, `ltp_contributors[:5]`):**
   - Aggregates `PosContVal = sum(gross_positive_ltp_value)` and `NegContVal = sum(gross_negative_ltp_value)` per `PAN` (`NetLTP = Pos - Neg`).
   - **Participant LTP Share % (`contribution`):** `PosContVal / max(1e-6, sum(PosContVal)) * 100` (and likewise `NegContVal / max(1e-6, sum(NegContVal)) * 100`).
   - **Scrip Movement Contribution % (`scrip_movement_contribution_pct`):** Computed in `get_scrip_participants()` when `price_movement_window > 0.05` as `abs_ltp_impact / price_movement_window * 100` (`abs(pos_impact)` for buyers, `-abs(neg_impact)` for sellers).
2. **Volume Dominance (`volume_share[:5]`):**
   $$\text{Volume Share \%}_i = \frac{\text{BuyVolume}_i + \text{SellVolume}_i}{\max(1.0,\; 2 \times \sum_{\text{window}} \text{Total Exchange Volume})} \times 100$$
   Denominator multiplies total exchange volume by `2` to represent total market buy + sell execution legs.
3. **Bilateral Counterparty Concentration (`counterparty_pairs[:5]`):**
   Collapses directed pairs `(BuyerPAN -> SellerPAN)` into undirected keys `tuple(sorted((BuyerPAN, SellerPAN)))`, excludes self-trades `Buyer == Seller` for bilateral pairing, sums `MatchedVolume`, and divides by total exchange window volume (`SharePercent = matched_vol / total_exch_vol * 100`). Legal names (`name1`, `name2`) resolve dynamically from `client_identity_master` / trade rows.
4. **Synchronized Trade Reversal Ratio (`reversal_pairs[:10]`):**
   Evaluates all distinct pairs where both directional flows exist ($V_{A \to B} > 0 \land V_{B \to A} > 0$):
   $$\text{RTR} = \left[\frac{2 \times \min(V_{A \to B},\, V_{B \to A})}{V_{A \to B} + V_{B \to A}}\right] \times 100$$
   Sorted descending by `min(V_A_to_B, V_B_to_A)` then `ReversalRatio` so material multi-thousand-share rings rank above 1-share coincidences.
5. **Circular Trading Loop Detection (`circular_loops[:10]`):**
   Builds directed adjacency graph `adj` over the **top `300` highest-volume directed edges**, runs bounded DFS (`find_cycles` up to **`max_steps = 500`** per start node, capped globally at **`max_loops_target = 25`**, cycle length **`3 <= len <= 5`**), canonically deduplicates loops by minimum-node rotation, computes bottleneck `RotatedVolume = min(edge_vols)` and `EfficiencyPercent = round(RotatedVolume / max(1.0, GrossVolume) * 100.0, 1)`, and ranks top `10` descending by `(RotatedVolume, -Length)`.
6. **Realized P&L Top Beneficiaries (`profit_makers[:5]`):**
   Strictly enforces closed round-trip activity ($\text{BuyVolume} > 0 \land \text{SellVolume} > 0$):
   $$\text{MatchedVol} = \min(\text{BuyVol}, \text{SellVol}), \quad \text{Realized PnL} = \text{MatchedVol} \times \left(\frac{\text{SellValue}}{\text{SellVol}} - \frac{\text{BuyValue}}{\text{BuyVol}}\right)$$
   Pure accumulators (`SellVolume == 0`) are excluded; only `Realized PnL > 0` participants qualify.

### 6.2 Client 360° Identity & Depository Resolution ([`ClientService`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/client_service.py))

`ClientService.get_client_by_pan(pan)` queries:

1. [`ClientIdentityRepository`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/client_identity_repo.py) (`client_identity_master`) -> legal name, PAN, entity category, `residential_city`, `risk_profile_grade`. Returns 404 signal `{"error": ...}` if missing.
2. [`ClientDematRepository`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/client_demat_repo.py) (`client_demat_accounts`) -> depository accounts (`dp_id`, `client_id`, `"Active"` / `"Active (POA)"`).
3. [`ParticipantDailyTrade.trading_member_id`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/models.py) -> resolves the broker `tm_id` dynamically (or `"—"` if none).

### 6.3 Bilateral Trade Match Analytics ([`TradeMatchesRepository`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py))

Maps the relational `counterparty_trade_pairs` + `daily_market_eod` tables to institutional `TradeMatchRecord` / `TradeMatchDetail` responses (`series="EQ"`, `sub_seg="NORMAL"`, deterministic 12-digit `_pan_token(pan)` SHA-256 hash tokens for `buyer_clnt_token` / `seller_clnt_token`, `wash_trade_flag = 1` when `is_same_broker_wash` is true, `algo_indc = algo_execution_flag`). Computes symbol daily stats, same-broker wash trade aggregations, algo vs manual breakdown, and participant-token lookups across `/api/v1/trades/*`.

---

## 7. Complete 15-Table Relational Schema & Live Warehouse Data Dictionary

### 7.1 Master 15-Table Inventory & Verified Warehouse Metrics

Live SQLite database: [`backend/db/surveillance.db`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/surveillance.db) (**792,646 rows** across **15 tables, 158 columns**, verified via `PRAGMA table_info`):

|  #  | Physical Table Name           | Module                   | Cols | Live Rows | Key Columns / Natural Constraints                                             | Population Status                                                                                                               |
| :-: | :---------------------------- | :----------------------- | :--: | :-------: | :---------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------ |
|  1  | `client_identity_master`      | 1. KYC & Demat           | `7`  | `58,897`  | PK `client_pan`                                                               | Populated (`INDIVIDUAL: 57,690`, `HUF: 651`, `CORPORATE: 301`, `PARTNERSHIP_LLP: 200`, `TRUST: 51`, `AOP: 3`, `PROPRIETARY: 1`) |
|  2  | `client_demat_accounts`       | 1. KYC & Demat           | `9`  |    `0`    | PK `account_id`, FK `client_pan`, UQ `beneficiary_acc_no`                     | Empty (purged awaiting NSDL/CDSL feed)                                                                                          |
|  3  | `daily_market_eod`            | 2. Market Prices         | `20` | `333,974` | PK `record_id`, UQ `(symbol, trade_date)`                                     | `2,191` symbols, `179` sessions (`2025-02-11`..`2025-11-03`); `delivery_quantity` `NULL`                                        |
|  4  | `market_baseline_stats`       | 2. Baseline Stats        | `9`  | `333,974` | PK `stat_id`, UQ `uk_market_baseline_stats_sym_date`                          | Pre-computed by ETL; **unused by runtime engine**                                                                               |
|  5  | `participant_daily_trades`    | 3. Participant Conduct   | `17` | `58,898`  | PK `trade_summary_id`, UQ `(symbol, trade_date, client_pan)`, FK `client_pan` | `TDPOWERSYS: 55,893`, `SKMEGGPROD: 1,770`, `GUJRAFFIA: 1,235`; `buy/sell_trade_count=0`                                         |
|  6  | `counterparty_trade_pairs`    | 4. Counterparty Network  | `16` |  `6,700`  | PK `pair_match_id`, FK `buyer_pan`, `seller_pan`                              | `SKMEGGPROD: 3,987 (179 wash)`, `GUJRAFFIA: 2,713 (55 wash)`; `algo=0`                                                          |
|  7  | `shareholding_summary`        | 5. Shareholder Stats     | `11` |    `0`    | PK `filing_id`, UQ `(symbol, quarter_code, category_type)`                    | Empty (awaiting quarterly filing feed)                                                                                          |
|  8  | `large_shareholders_registry` | 5. Large Holdings        | `9`  |    `0`    | PK `record_id`, FK `holder_pan`                                               | Empty (awaiting >=1% registry feed)                                                                                             |
|  9  | `corporate_events_feed`       | 6. Corporate Events      | `10` |    `0`    | PK `event_id`                                                                 | Empty (purged awaiting corporate announcements feed)                                                                            |
| 10  | `price_dilution_factors`      | 6. Corporate Adjustments | `5`  |    `0`    | PK `factor_id`                                                                | Empty (runtime defaults `split_multiplier = 1.0`)                                                                               |
| 11  | `trading_session_calendar`    | 7. Market Calendar       | `4`  |   `179`   | PK `calendar_date`                                                            | `2025-02-11`..`2025-11-03` (`179` open EOD sessions matching `daily_market_eod`)                                                |
| 12  | `broker_daily_summary`        | 7. Broker Totals         | `9`  |    `0`    | PK `broker_summary_id`, UQ `(trading_member_id, symbol, trade_date)`          | Empty (awaiting broker summary feed)                                                                                            |
| 13  | `surveillance_alert_cases`    | 8. Triage & Cases        | `14` |   `20`    | PK `case_reference_id`, UQ `(symbol, observation_date)`                       | All `20` High-Risk alerts for `2025-11-03` (`assigned_officer = NULL`)                                                          |
| 14  | `portal_user_accounts`        | 8. Portal Auth           | `10` |    `4`    | PK `user_id`, UQ `username`, UQ `email`                                       | `vishesh_admin`, `arao_analyst`, `analyst_surv`, `guest_viewer`                                                                 |
| 15  | `compliance_audit_logs`       | 8. Audit Trail           | `8`  |    `0`    | PK `log_id`                                                                   | Empty (purged old dev/test audit rows; append-only at runtime)                                                                  |

_Note on SQL DDL vs. ORM Schema:_ [`backend/db/schema.sql`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql) and [`backend/db/models.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/models.py) define identical table structures and column counts (`158` columns total); SQLAlchemy renders `VARCHAR(12)`/`NUMERIC`/`DATETIME` in live SQLite where `schema.sql` writes `CHAR(12)`/`DECIMAL`/`TIMESTAMP`.

### 7.2 Column-by-Column Physical Schema Specifications (All 15 Tables, 158 Columns)

#### Module 1: Client KYC & Demat Account Registry

**Table 1.1: `client_identity_master` (`7` Columns | Live Rows: `58,897`)**

|  #  | Column               | SQL Type (ORM / `schema.sql`) | Nullable | Default / Constraint | Surveillance Purpose                                                                     |
| :-: | :------------------- | :---------------------------- | :------: | :------------------- | :--------------------------------------------------------------------------------------- |
|  1  | `client_pan`         | `VARCHAR(10)`                 |   `NO`   | `PRIMARY KEY`        | Tax Permanent Account Number / `PROP` pool token                                         |
|  2  | `client_legal_name`  | `VARCHAR(250)`                |   `NO`   | —                    | Registered legal entity / client name                                                    |
|  3  | `entity_type`        | `VARCHAR(30)`                 |   `NO`   | —                    | `INDIVIDUAL`, `CORPORATE`, `HUF`, `PARTNERSHIP_LLP`, `TRUST`, `AOP`, `PROPRIETARY`, etc. |
|  4  | `account_state`      | `VARCHAR(20)`                 |   `NO`   | `'ACTIVE'`           | Account status (`ACTIVE`, `SUSPENDED`, `DORMANT`, `CLOSED`)                              |
|  5  | `residential_city`   | `VARCHAR(100)`                |  `YES`   | `NULL`               | KYC city (`NULL` in current ETL to avoid fake city defaults)                             |
|  6  | `registration_date`  | `DATE`                        |   `NO`   | —                    | Earliest observed trade/KYC registration date                                            |
|  7  | `risk_profile_grade` | `VARCHAR(10)`                 |  `YES`   | `'STANDARD'`         | Client risk classification (`LOW`, `STANDARD`, `WATCHLIST`, `HIGH_RISK`)                 |

**Table 1.2: `client_demat_accounts` (`9` Columns | Live Rows: `0`)**

|  #  | Column                | SQL Type      | Nullable | Default / Constraint                       | Surveillance Purpose                                 |
| :-: | :-------------------- | :------------ | :------: | :----------------------------------------- | :--------------------------------------------------- |
|  1  | `account_id`          | `INTEGER`     |   `NO`   | `PRIMARY KEY`                              | Surrogate auto-increment account key                 |
|  2  | `client_pan`          | `VARCHAR(10)` |   `NO`   | `FK -> client_identity_master(client_pan)` | Beneficiary holder PAN                               |
|  3  | `depository_id`       | `VARCHAR(16)` |   `NO`   | —                                          | NSDL / CDSL Depository Participant registration code |
|  4  | `beneficiary_acc_no`  | `VARCHAR(20)` |   `NO`   | `UNIQUE`                                   | Depository BO client ID                              |
|  5  | `account_open_date`   | `DATE`        |   `NO`   | —                                          | Demat activation date                                |
|  6  | `joint_holder_pan_2`  | `VARCHAR(10)` |  `YES`   | —                                          | Connected second joint holder PAN                    |
|  7  | `joint_holder_pan_3`  | `VARCHAR(10)` |  `YES`   | —                                          | Connected third joint holder PAN                     |
|  8  | `is_poa_active`       | `BOOLEAN`     |   `NO`   | `FALSE`                                    | Broker Power of Attorney flag                        |
|  9  | `bank_account_masked` | `VARCHAR(20)` |  `YES`   | —                                          | Masked settlement bank account                       |

#### Module 2: Scrip Master & Daily Market Prices

**Table 2.1: `daily_market_eod` (`20` Columns | Live Rows: `333,974`)**

|  #  | Column                  | SQL Type                   | Nullable | Default / Constraint          | Surveillance Purpose                                          |
| :-: | :---------------------- | :------------------------- | :------: | :---------------------------- | :------------------------------------------------------------ |
|  1  | `record_id`             | `INTEGER`                  |   `NO`   | `PRIMARY KEY`                 | Surrogate primary key                                         |
|  2  | `symbol`                | `VARCHAR(20)`              |   `NO`   | `UNIQUE (symbol, trade_date)` | Exchange security ticker                                      |
|  3  | `trade_date`            | `DATE`                     |   `NO`   | `UNIQUE (symbol, trade_date)` | Trading session date (`YYYY-MM-DD`)                           |
|  4  | `isin`                  | `VARCHAR(12)` / `CHAR(12)` |   `NO`   | —                             | 12-character ISIN identifier                                  |
|  5  | `company_name`          | `VARCHAR(200)`             |   `NO`   | `''`                          | Listed corporate entity name                                  |
|  6  | `open_price`            | `NUMERIC(15, 2)`           |   `NO`   | —                             | Session opening price                                         |
|  7  | `day_high_price`        | `NUMERIC(15, 2)`           |   `NO`   | —                             | Intraday high (used in Price Rise %, Band Hit, 180D New High) |
|  8  | `day_low_price`         | `NUMERIC(15, 2)`           |   `NO`   | —                             | Intraday low                                                  |
|  9  | `close_price`           | `NUMERIC(15, 2)`           |   `NO`   | —                             | Closing price (used in Price Z-score & T-180 base)            |
| 10  | `total_traded_quantity` | `BIGINT`                   |   `NO`   | —                             | Exchange daily volume (used in Volume Z-score & Share %)      |
| 11  | `total_traded_value`    | `NUMERIC(20, 2)`           |   `NO`   | —                             | Total traded value (INR)                                      |
| 12  | `upper_circuit_limit`   | `NUMERIC(15, 2)`           |   `NO`   | —                             | Exchange daily upper price band ceiling                       |
| 13  | `lower_circuit_limit`   | `NUMERIC(15, 2)`           |  `YES`   | —                             | Exchange daily lower price band floor                         |
| 14  | `delivery_quantity`     | `BIGINT`                   |  `YES`   | —                             | Deliverable volume (`NULL` in current DB feed)                |
| 15  | `prev_close_price`      | `NUMERIC(15, 2)`           |  `YES`   | —                             | Prior close used for empirical daily band calculation         |
| 16  | `week_52_high_price`    | `NUMERIC(15, 2)`           |  `YES`   | —                             | Rolling 52-week high reference                                |
| 17  | `week_52_low_price`     | `NUMERIC(15, 2)`           |  `YES`   | —                             | Rolling 52-week low reference                                 |
| 18  | `base_price_180d`       | `NUMERIC(15, 2)`           |  `YES`   | —                             | Pre-computed 180-session base close                           |
| 19  | `baseline_volume_mean`  | `NUMERIC(18, 2)`           |  `YES`   | —                             | Pre-computed 180-session volume mean                          |
| 20  | `baseline_volume_std`   | `NUMERIC(18, 2)`           |  `YES`   | —                             | Pre-computed 180-session volume std dev                       |

**Table 2.2: `market_baseline_stats` (`9` Columns | Live Rows: `333,974`)**

|  #  | Column                 | SQL Type         | Nullable | Default / Constraint                     | Surveillance Purpose                                               |
| :-: | :--------------------- | :--------------- | :------: | :--------------------------------------- | :----------------------------------------------------------------- |
|  1  | `stat_id`              | `INTEGER`        |   `NO`   | `PRIMARY KEY`                            | Surrogate primary key                                              |
|  2  | `symbol`               | `VARCHAR(20)`    |   `NO`   | `FK -> daily_market_eod`, `UNIQUE` index | Ticker symbol                                                      |
|  3  | `trade_date`           | `DATE`           |   `NO`   | `FK -> daily_market_eod`, `UNIQUE` index | Session date                                                       |
|  4  | `base_price_180d`      | `NUMERIC(15, 2)` |   `NO`   | —                                        | T-180 close price from ETL                                         |
|  5  | `baseline_volume_mean` | `NUMERIC(18, 2)` |   `NO`   | —                                        | 180-day daily volume mean (populated by ETL; unused by runtime)    |
|  6  | `baseline_volume_std`  | `NUMERIC(18, 2)` |   `NO`   | —                                        | 180-day daily volume std dev (populated by ETL; unused by runtime) |
|  7  | `return_mean_180d`     | `NUMERIC(12, 6)` |  `YES`   | `0.0`                                    | 180-day daily return mean                                          |
|  8  | `return_std_180d`      | `NUMERIC(12, 6)` |  `YES`   | `0.02`                                   | 180-day daily return std dev                                       |
|  9  | `peak_high_180d`       | `NUMERIC(15, 2)` |  `YES`   | —                                        | Rolling 180-session peak high price                                |

#### Module 3: Participant Daily Trades

**Table 3.1: `participant_daily_trades` (`17` Columns | Live Rows: `58,898`)**

|  #  | Column                      | SQL Type         | Nullable | Default / Constraint                       | Surveillance Purpose                                           |
| :-: | :-------------------------- | :--------------- | :------: | :----------------------------------------- | :------------------------------------------------------------- |
|  1  | `trade_summary_id`          | `INTEGER`        |   `NO`   | `PRIMARY KEY`                              | Surrogate primary key                                          |
|  2  | `symbol`                    | `VARCHAR(20)`    |   `NO`   | `UNIQUE (symbol, trade_date, client_pan)`  | Traded ticker                                                  |
|  3  | `trade_date`                | `DATE`           |   `NO`   | `UNIQUE (symbol, trade_date, client_pan)`  | Execution date                                                 |
|  4  | `client_pan`                | `VARCHAR(10)`    |   `NO`   | `FK -> client_identity_master(client_pan)` | Executing client PAN or `PROP` pool                            |
|  5  | `client_legal_name`         | `VARCHAR(250)`   |  `YES`   | —                                          | Client legal name                                              |
|  6  | `trading_member_id`         | `VARCHAR(20)`    |  `YES`   | —                                          | Broker TM code (used in Client 360 lookup)                     |
|  7  | `buy_quantity`              | `BIGINT`         |   `NO`   | `0`                                        | Total shares bought                                            |
|  8  | `sell_quantity`             | `BIGINT`         |   `NO`   | `0`                                        | Total shares sold                                              |
|  9  | `buy_turnover_value`        | `NUMERIC(20, 2)` |   `NO`   | `0.00`                                     | Gross buy value (INR)                                          |
| 10  | `sell_turnover_value`       | `NUMERIC(20, 2)` |   `NO`   | `0.00`                                     | Gross sell value (INR)                                         |
| 11  | `gross_positive_ltp_value`  | `NUMERIC(20, 2)` |   `NO`   | `0.00`                                     | Cumulative positive ask-lifting price impact                   |
| 12  | `gross_negative_ltp_value`  | `NUMERIC(20, 2)` |   `NO`   | `0.00`                                     | Cumulative negative bid-hitting price pull                     |
| 13  | `same_broker_wash_quantity` | `BIGINT`         |  `YES`   | `0`                                        | `min(buy, sell)` when participant traded both sides            |
| 14  | `buy_trade_count`           | `BIGINT`         |  `YES`   | `0`                                        | Buy execution count (`0` until exchange count feed delivered)  |
| 15  | `sell_trade_count`          | `BIGINT`         |  `YES`   | `0`                                        | Sell execution count (`0` until exchange count feed delivered) |
| 16  | `aggressor_buy_quantity`    | `BIGINT`         |  `YES`   | `0`                                        | Aggressive taker buy volume                                    |
| 17  | `client_category`           | `VARCHAR(30)`    |  `YES`   | `'INDIVIDUAL'`                             | Raw / normalized exchange participant class                    |

#### Module 4: Counterparty Concentration & Matched Pairs

**Table 4.1: `counterparty_trade_pairs` (`16` Columns | Live Rows: `6,700`)**

|  #  | Column                            | SQL Type         | Nullable | Default / Constraint                       | Surveillance Purpose                                                                  |
| :-: | :-------------------------------- | :--------------- | :------: | :----------------------------------------- | :------------------------------------------------------------------------------------ |
|  1  | `pair_match_id`                   | `INTEGER`        |   `NO`   | `PRIMARY KEY`                              | Surrogate primary key                                                                 |
|  2  | `symbol`                          | `VARCHAR(20)`    |   `NO`   | —                                          | Traded security ticker                                                                |
|  3  | `trade_date`                      | `DATE`           |   `NO`   | —                                          | Execution date                                                                        |
|  4  | `buyer_pan`                       | `VARCHAR(10)`    |   `NO`   | `FK -> client_identity_master(client_pan)` | Buyer client PAN                                                                      |
|  5  | `buyer_legal_name`                | `VARCHAR(250)`   |  `YES`   | —                                          | Buyer legal entity name                                                               |
|  6  | `seller_pan`                      | `VARCHAR(10)`    |   `NO`   | `FK -> client_identity_master(client_pan)` | Seller client PAN                                                                     |
|  7  | `seller_legal_name`               | `VARCHAR(250)`   |  `YES`   | —                                          | Seller legal entity name                                                              |
|  8  | `buyer_tm_id`                     | `VARCHAR(20)`    |  `YES`   | —                                          | Buying broker TM ID                                                                   |
|  9  | `seller_tm_id`                    | `VARCHAR(20)`    |  `YES`   | —                                          | Selling broker TM ID                                                                  |
| 10  | `matched_quantity`                | `BIGINT`         |   `NO`   | —                                          | Shares matched directly `Buyer <- Seller`                                             |
| 11  | `matched_turnover_value`          | `NUMERIC(20, 2)` |   `NO`   | —                                          | Matched notional value (INR)                                                          |
| 12  | `pairwise_ltp_push_value`         | `NUMERIC(15, 2)` |  `YES`   | `0.00`                                     | Logic 1 pairwise LTP differential (stored for provenance, ignored at runtime)         |
| 13  | `reverse_matched_quantity`        | `BIGINT`         |  `YES`   | `0`                                        | Reverse leg volume field                                                              |
| 14  | `is_same_broker_wash`             | `BOOLEAN`        |   `NO`   | `FALSE`                                    | `1` when `buyer_tm_id == seller_tm_id`                                                |
| 15  | `algo_execution_flag`             | `SMALLINT`       |  `YES`   | `0`                                        | `0=Manual`, `1=Algo/HFT`, `2=DMA`                                                     |
| 16  | `pairwise_ltp_push_value_logic_2` | `NUMERIC(15, 2)` |  `YES`   | `0.00`                                     | Logic 2 depth-sweep LTP value (migrated in `ingest_pan_pairs.py`, ignored at runtime) |

#### Module 5: Shareholder Statistics & Large Holdings

**Table 5.1: `shareholding_summary` (`11` Columns | Live Rows: `0`)**

|  #  | Column                        | SQL Type        | Nullable | Default / Constraint                                         |
| :-: | :---------------------------- | :-------------- | :------: | :----------------------------------------------------------- |
|  1  | `filing_id`                   | `INTEGER`       |   `NO`   | `PRIMARY KEY`                                                |
|  2  | `symbol`                      | `VARCHAR(20)`   |   `NO`   | `UNIQUE (symbol, quarter_code, category_type)`               |
|  3  | `quarter_code`                | `VARCHAR(10)`   |   `NO`   | Quarter tag (e.g., `Q425`)                                   |
|  4  | `filing_date`                 | `DATE`          |   `NO`   | Statutory filing date                                        |
|  5  | `category_type`               | `VARCHAR(40)`   |   `NO`   | `PROMOTER_GROUP`, `TOP_1_PCT_PUBLIC`, `GENERAL_PUBLIC_FLOAT` |
|  6  | `total_shares_count`          | `BIGINT`        |   `NO`   | Aggregate category shares                                    |
|  7  | `holding_percentage`          | `NUMERIC(6, 2)` |   `NO`   | Shareholding percentage                                      |
|  8  | `pledged_shares_percentage`   | `NUMERIC(6, 2)` |  `YES`   | `0.00`                                                       |
|  9  | `locked_in_shares_percentage` | `NUMERIC(6, 2)` |  `YES`   | `0.00`                                                       |
| 10  | `unique_holding_pans`         | `INTEGER`       |  `YES`   | Unique PAN holder count                                      |
| 11  | `avg_daily_trading_pans`      | `INTEGER`       |  `YES`   | `0`                                                          |

**Table 5.2: `large_shareholders_registry` (`9` Columns | Live Rows: `0`)**

|  #  | Column                 | SQL Type        | Nullable | Default / Constraint                                                      |
| :-: | :--------------------- | :-------------- | :------: | :------------------------------------------------------------------------ |
|  1  | `record_id`            | `INTEGER`       |   `NO`   | `PRIMARY KEY`                                                             |
|  2  | `symbol`               | `VARCHAR(20)`   |   `NO`   | Issuer symbol                                                             |
|  3  | `quarter_code`         | `VARCHAR(10)`   |   `NO`   | Quarter code                                                              |
|  4  | `holder_pan`           | `VARCHAR(10)`   |   `NO`   | `FK -> client_identity_master(client_pan)`                                |
|  5  | `holder_legal_name`    | `VARCHAR(250)`  |   `NO`   | Beneficial shareholder name                                               |
|  6  | `holder_category`      | `VARCHAR(30)`   |   `NO`   | `PROMOTER`, `INSTITUTIONAL_DII`, `INSTITUTIONAL_FPI`, `PUBLIC_INDIVIDUAL` |
|  7  | `shares_held`          | `BIGINT`        |   `NO`   | Total equity shares held                                                  |
|  8  | `holding_percentage`   | `NUMERIC(6, 2)` |   `NO`   | Ownership percentage (`>= 1.00%`; `>= 5.00%` flagged substantial)         |
|  9  | `pledged_shares_count` | `BIGINT`        |  `YES`   | `0`                                                                       |

#### Module 6: Corporate Announcements & Price Adjustments

**Table 6.1: `corporate_events_feed` (`10` Columns | Live Rows: `0`)**

|  #  | Column                 | SQL Type                   | Nullable | Default / Constraint                                                                                                                       |
| :-: | :--------------------- | :------------------------- | :------: | :----------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | `event_id`             | `INTEGER`                  |   `NO`   | `PRIMARY KEY`                                                                                                                              |
|  2  | `symbol`               | `VARCHAR(20)`              |   `NO`   | Issuer symbol                                                                                                                              |
|  3  | `isin`                 | `VARCHAR(12)` / `CHAR(12)` |   `NO`   | Security ISIN                                                                                                                              |
|  4  | `action_category`      | `VARCHAR(40)`              |   `NO`   | Capital actions: `BONUS`, `SPLIT`, `DIVIDEND`, `RIGHTS`, `BUYBACK`, `CAPITAL_REDUCTION` (or disclosure categories such as `BOARD_MEETING`) |
|  5  | `announcement_purpose` | `VARCHAR(500)`             |   `NO`   | Headline / regulatory purpose text                                                                                                         |
|  6  | `announcement_date`    | `DATE`                     |   `NO`   | Disclosure date                                                                                                                            |
|  7  | `ex_date`              | `DATE`                     |  `YES`   | Ex-benefit session date                                                                                                                    |
|  8  | `record_date`          | `DATE`                     |  `YES`   | Eligibility record date                                                                                                                    |
|  9  | `ratio_or_value`       | `VARCHAR(50)`              |  `YES`   | Ratio (`1:1`) or cash value                                                                                                                |
| 10  | `dilution_factor`      | `NUMERIC(8, 6)`            |  `YES`   | `1.000000`                                                                                                                                 |

**Table 6.2: `price_dilution_factors` (`5` Columns | Live Rows: `0`)**

|  #  | Column             | SQL Type         | Nullable | Default / Constraint                                     |
| :-: | :----------------- | :--------------- | :------: | :------------------------------------------------------- |
|  1  | `factor_id`        | `INTEGER`        |   `NO`   | `PRIMARY KEY`                                            |
|  2  | `symbol`           | `VARCHAR(20)`    |   `NO`   | Target scrip ticker                                      |
|  3  | `split_multiplier` | `NUMERIC(10, 6)` |   `NO`   | Baseline price scaling factor applied to `close_{T-180}` |
|  4  | `valid_from_date`  | `DATE`           |   `NO`   | Inclusive start date                                     |
|  5  | `valid_thru_date`  | `DATE`           |   `NO`   | `'9999-12-31'` inclusive end date                        |

#### Module 7: Market Trading Calendar & Broker Totals

**Table 7.1: `trading_session_calendar` (`4` Columns | Live Rows: `179`)**

|  #  | Column               | SQL Type       | Nullable | Default / Constraint                                          |
| :-: | :------------------- | :------------- | :------: | :------------------------------------------------------------ |
|  1  | `calendar_date`      | `DATE`         |   `NO`   | `PRIMARY KEY`                                                 |
|  2  | `is_trading_day`     | `BOOLEAN`      |   `NO`   | `1` for open session (`179` rows matching `daily_market_eod`) |
|  3  | `holiday_name`       | `VARCHAR(100)` |  `YES`   | Exchange holiday label (`NULL` on open days)                  |
|  4  | `is_special_auction` | `BOOLEAN`      |   `NO`   | `FALSE`                                                       |

**Table 7.2: `broker_daily_summary` (`9` Columns | Live Rows: `0`)**

|  #  | Column                    | SQL Type         | Nullable | Default / Constraint                             |
| :-: | :------------------------ | :--------------- | :------: | :----------------------------------------------- |
|  1  | `broker_summary_id`       | `INTEGER`        |   `NO`   | `PRIMARY KEY`                                    |
|  2  | `trading_member_id`       | `VARCHAR(20)`    |   `NO`   | `UNIQUE (trading_member_id, symbol, trade_date)` |
|  3  | `trading_member_name`     | `VARCHAR(250)`   |   `NO`   | Broker corporate name                            |
|  4  | `symbol`                  | `VARCHAR(20)`    |   `NO`   | `UNIQUE (...)`                                   |
|  5  | `trade_date`              | `DATE`           |   `NO`   | `UNIQUE (...)`                                   |
|  6  | `total_buy_volume`        | `BIGINT`         |   `NO`   | `0`                                              |
|  7  | `total_sell_volume`       | `BIGINT`         |   `NO`   | `0`                                              |
|  8  | `same_broker_wash_volume` | `BIGINT`         |   `NO`   | `0`                                              |
|  9  | `total_turnover_value`    | `NUMERIC(20, 2)` |   `NO`   | `0.00`                                           |

#### Module 8: Alert Watchlist, RBAC Users & Immutable Audit Trail

**Table 8.1: `surveillance_alert_cases` (`14` Columns | Live Rows: `20`)**

|  #  | Column                  | SQL Type        | Nullable | Default / Constraint                                    |
| :-: | :---------------------- | :-------------- | :------: | :------------------------------------------------------ |
|  1  | `case_reference_id`     | `INTEGER`       |   `NO`   | `PRIMARY KEY`                                           |
|  2  | `symbol`                | `VARCHAR(20)`   |   `NO`   | `UNIQUE (symbol, observation_date)`                     |
|  3  | `observation_date`      | `DATE`          |   `NO`   | `UNIQUE (symbol, observation_date)`                     |
|  4  | `composite_risk_score`  | `NUMERIC(5, 2)` |   `NO`   | Alert score at generation time                          |
|  5  | `alert_severity_level`  | `VARCHAR(15)`   |   `NO`   | `HIGH`, `MEDIUM`, `LOW`                                 |
|  6  | `surveillance_status`   | `VARCHAR(20)`   |   `NO`   | `'ACTIVE'` / `'UNDER_INVESTIGATION'` / `'SAFE'` / etc.  |
|  7  | `metric_price_rise_pct` | `NUMERIC(8, 2)` |   `NO`   | Snapshot Price Rise %                                   |
|  8  | `metric_price_zscore`   | `NUMERIC(6, 2)` |   `NO`   | Snapshot Price Z-Score                                  |
|  9  | `metric_volume_zscore`  | `NUMERIC(6, 2)` |   `NO`   | Snapshot Volume Z-Score                                 |
| 10  | `metric_band_hit_days`  | `INTEGER`       |   `NO`   | Snapshot Upper Band Hit Days                            |
| 11  | `metric_new_high_days`  | `INTEGER`       |   `NO`   | Snapshot 180D New High Days                             |
| 12  | `assigned_officer`      | `VARCHAR(50)`   |  `YES`   | Assigned investigator (`NULL` across current `20` rows) |
| 13  | `investigation_notes`   | `TEXT`          |  `YES`   | Analyst notes                                           |
| 14  | `last_updated_time`     | `DATETIME`      |   `NO`   | `CURRENT_TIMESTAMP`                                     |

**Table 8.2: `portal_user_accounts` (`10` Columns | Live Rows: `4`)**

|  #  | Column              | SQL Type       | Nullable | Default / Constraint                      |
| :-: | :------------------ | :------------- | :------: | :---------------------------------------- |
|  1  | `user_id`           | `INTEGER`      |   `NO`   | `PRIMARY KEY`                             |
|  2  | `username`          | `VARCHAR(50)`  |   `NO`   | `UNIQUE`                                  |
|  3  | `email`             | `VARCHAR(100)` |   `NO`   | `UNIQUE`                                  |
|  4  | `full_name`         | `VARCHAR(100)` |   `NO`   | `''`                                      |
|  5  | `department`        | `VARCHAR(100)` |   `NO`   | `'Market Conduct'`                        |
|  6  | `password_hash`     | `VARCHAR(255)` |   `NO`   | PBKDF2-HMAC-SHA256 (`100,000` rounds)     |
|  7  | `assigned_role`     | `VARCHAR(20)`  |   `NO`   | `'Viewer'` (`Admin`, `Analyst`, `Viewer`) |
|  8  | `is_account_active` | `BOOLEAN`      |   `NO`   | `TRUE`                                    |
|  9  | `created_timestamp` | `DATETIME`     |   `NO`   | `CURRENT_TIMESTAMP`                       |
| 10  | `last_login_at`     | `DATETIME`     |  `YES`   | Last successful login timestamp           |

**Table 8.3: `compliance_audit_logs` (`8` Columns | Live Rows: `0`)**

|  #  | Column              | SQL Type       | Nullable | Default / Constraint                                                                                                                                 |
| :-: | :------------------ | :------------- | :------: | :--------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | `log_id`            | `INTEGER`      |   `NO`   | `PRIMARY KEY`                                                                                                                                        |
|  2  | `log_timestamp`     | `DATETIME`     |   `NO`   | `CURRENT_TIMESTAMP`                                                                                                                                  |
|  3  | `username`          | `VARCHAR(50)`  |   `NO`   | Acting officer username                                                                                                                              |
|  4  | `role`              | `VARCHAR(20)`  |   `NO`   | `'Analyst'` / active role                                                                                                                            |
|  5  | `action_code`       | `VARCHAR(100)` |   `NO`   | `LOGIN_SUCCESS`, `LOGIN_FAILED`, `UPDATE_MODEL_WEIGHTS`, `LOOKUP_CLIENT_PAN`, `CREATE_USER`, `UPDATE_USER_ROLE`, `TOGGLE_USER_STATUS`, `SYSTEM_INIT` |
|  6  | `target_entity`     | `VARCHAR(50)`  |  `YES`   | Target PAN, username, `"SYSTEM_SETTINGS"`, etc.                                                                                                      |
|  7  | `action_narrative`  | `TEXT`         |  `YES`   | Detailed payload narrative (also parsed by Tier-2 config recovery)                                                                                   |
|  8  | `client_ip_address` | `VARCHAR(45)`  |  `YES`   | Request origin IP                                                                                                                                    |

### 7.3 SQLite Catalog Index Inventory (23 Custom Indexes)

Verified directly in live `surveillance.db` (alongside SQLite autoindexes backing `UNIQUE` / `PRIMARY KEY` constraints; fresh DDL deploys from `schema.sql` also define equivalent `idx_*` names):

- `client_demat_accounts` (2): `ix_client_demat_accounts_client_pan`, `ix_client_demat_accounts_joint_holder_pan_2`
- `compliance_audit_logs` (3): `ix_compliance_audit_logs_action_code`, `ix_compliance_audit_logs_log_timestamp`, `ix_compliance_audit_logs_username`
- `corporate_events_feed` (1): `ix_corporate_events_feed_symbol`
- `counterparty_trade_pairs` (4): `ix_counterparty_trade_pairs_buyer_pan`, `ix_counterparty_trade_pairs_seller_pan`, `ix_counterparty_trade_pairs_symbol`, `ix_pairs_symbol_date`
- `daily_market_eod` (3): `ix_daily_market_eod_symbol`, `ix_daily_market_eod_trade_date`, `ix_eod_symbol_date`
- `large_shareholders_registry` (1): `ix_large_shareholders_registry_symbol`
- `market_baseline_stats` (3): `ix_baseline_symbol_date`, `ix_market_baseline_stats_symbol`, `uk_market_baseline_stats_sym_date` (`UNIQUE`)
- `participant_daily_trades` (3): `ix_part_symbol_date`, `ix_participant_daily_trades_client_pan`, `ix_participant_daily_trades_symbol`
- `portal_user_accounts` (1): `ix_portal_user_accounts_username`
- `price_dilution_factors` (1): `ix_price_dilution_factors_symbol`
- `shareholding_summary` (1): `ix_shareholding_summary_symbol`

### 7.4 Analytical Surveillance SQL Views (3 Views)

Verified directly in `sqlite_master`, [`backend/db/seed.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/seed.py), and [`backend/db/schema.sql`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql):

1. **`v_daily_surveillance_summary`:** Projects `symbol, trade_date, close_price, prev_close_price, ROUND(((close_price - COALESCE(prev_close_price, close_price)) / NULLIF(prev_close_price, 0)) * 100.0, 2) AS price_change_pct, total_traded_quantity, total_traded_value, upper_circuit_limit, lower_circuit_limit, CASE WHEN close_price >= upper_circuit_limit THEN 1 ELSE 0 END AS is_upper_circuit_hit, baseline_volume_mean, baseline_volume_std` from `daily_market_eod`. _(Note difference from Python engine: view tests `close_price >= upper_circuit_limit`, whereas `SurveillanceEngine` Metric 4 checks intraday `day_high_price >= 90%` of daily band.)_
2. **`v_participant_conduct_ranking`:** Projects participant buy/sell volumes, turnovers, `gross_positive_ltp_value`, `gross_negative_ltp_value`, `(gross_positive_ltp_value - gross_negative_ltp_value) AS net_ltp_impact`, `same_broker_wash_quantity`, and `client_category` from `participant_daily_trades`.
3. **`v_counterparty_concentration`:** Projects `symbol, trade_date, buyer_pan, buyer_legal_name, seller_pan, seller_legal_name, buyer_tm_id, seller_tm_id, matched_quantity, matched_turnover_value, pairwise_ltp_push_value, is_same_broker_wash, algo_execution_flag` from `counterparty_trade_pairs`.

---

## 8. End-to-End Data Lineage & Physical Storage Footprint

```
  [ RAW EXCHANGE FEEDS ON DISK ]
   ├── result_part1.xlsx (19M) + result_part2.xlsx (17M)  ──> ingest_market_eod.py
   │     ├──> daily_market_eod         (333,974 rows)  ──> Runtime SurveillanceEngine (in RAM)
   │     ├──> market_baseline_stats    (333,974 rows)  ──> ETL archive / export only
   │     └──> trading_session_calendar (179 rows)
   ├── client_data.xlsx (4.3M)                            ──> ingest_client_data.py
   │     ├──> participant_daily_trades (58,898 rows)   ──> Runtime Participant Forensics
   │     └──> client_identity_master   (58,897 rows)
   └── PAN_PAIR_GUJRAFFIA.xlsx (224K) + PAN_PAIR_SKMEGGPROD.xlsx (328K) ──> ingest_pan_pairs.py
         └──> counterparty_trade_pairs (6,700 rows)    ──> Runtime Pairs, RTR, DFS Loops & TradeMatches
```

**Verified Disk Artifacts in Workspace Root / `backend/db/`:**

| File / Artifact                                                                                                                                                                                               | Disk Footprint  | Role                                                                       |
| :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :-------------: | :------------------------------------------------------------------------- |
| [`backend/db/surveillance.db`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/surveillance.db)                                                                                                    |     `151M`      | Live primary relational SQLite warehouse (`WAL`)                           |
| `backend/db/surveillance.db.backup_prod` (+ `-shm`/`-wal`)                                                                                                                                                    | `2.1M` (`+32K`) | Legacy backup snapshot (`surveillance.db.backup_prod`)                     |
| [`result_part1.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/result_part1.xlsx) / [`result_part2.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/result_part2.xlsx)                           |  `19M` / `17M`  | Raw EOD exchange market feeds                                              |
| [`client_data.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/client_data.xlsx)                                                                                                                        |     `4.3M`      | Raw client-level daily execution feed                                      |
| [`PAN_PAIR_GUJRAFFIA.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PAN_PAIR_GUJRAFFIA.xlsx) / [`PAN_PAIR_SKMEGGPROD.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PAN_PAIR_SKMEGGPROD.xlsx) | `224K` / `328K` | Raw bilateral matched trade pair feeds                                     |
| [`PVASF_Production_Full_Data.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PVASF_Production_Full_Data.xlsx)                                                                                          |     `984K`      | Multi-sheet export workbook generated by `generate_sample_data_package.py` |
| [`PVASF_Sample_Data_Package.zip`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PVASF_Sample_Data_Package.zip)                                                                                              |     `1.3M`      | Packaged sample workbook + 13 CSV tables                                   |

---

## 9. Frontend UI Architecture, Visualizations & Dual Dossier Exports

### 9.1 Styling, Print Engine & Typography Contract

Built with **Tailwind CSS v3** ([`tailwind.config.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tailwind.config.ts)) and institutional slate/blue/rose/amber/emerald semantic palettes in [`app/globals.css`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/globals.css). Tabular figures (`tabular-nums` / `font-mono`) align scores, PANs, returns, and INR amounts. Dedicated `@media print` CSS hides dashboard chrome (`.hide-on-print`), locks landscape/portrait margins (`@page { size: A4; margin: 10mm 12mm; }`), and scales sequential `275mm` A4 dossier blocks cleanly with `break-inside: avoid` and `break-after: page`.

### 9.2 Application Shell & Page Route Workflows

- **Persistent Navigation Shell ([`components/layout/app-shell.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/layout/app-shell.tsx)):** Renders header navigation (`Watchlist` `/`, `System History` `/history`, `Model Settings` `/settings`), global quick ticker search overlay triggered via `⌘K` / `Ctrl+K` (or button click), a **5-minute polling notification bell** (`ALERT_POLL_INTERVAL_MS = 300_000`) highlighting High/Medium/Watchlist scrips or any scrip with `|Z| >= 1.645`, and active officer identity pill (`currentUser.role`). _Note:_ Clean-slate SSO refactor removed manual role-switchers and login modals from the shell UI.
- **`/` Watchlist Triage Dashboard ([`app/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx)):** Loads available dates (`/dates`), active model weights (`/weights`), and scored universe (`/scrips`) dynamically when `selectedDate` or `windowDays` (`15` default) changes; strips any legacy `exchange` URL query parameter; computes the exact N-day date range pill and passes records to `<AlertsTable />`.
- **`/analysis/[symbol]` & `/analyse/[symbol]`:** Async App Router page renders `<InvestigationWorkspace symbol={symbol} />` (with `/analyse/[symbol]` permanently redirecting to `/analysis/[symbol]`).
- **`/history` System Audit History ([`app/history/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/history/page.tsx)):** Fetches up to `200` `compliance_audit_logs` via `UserContext`, provides client-side filtering (search, action dropdown, user dropdown, date range), pagination (`pageSize`), and client-side RFC-4180 CSV export.
- **`/settings` Model Configuration ([`app/settings/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/settings/page.tsx)):** Single-tab configuration interface (`SETTING_TABS = ["Model Configuration"]`) with step-`5` weight sliders for the 5 PVASF dimensions, `Reset Defaults (20% each)`, `Auto-Balance to 100%`, `Alert Cutoff Threshold` input (`0–100`), `Save Model Parameters` button calling `POST /api/v1/surveillance/weights`, and live `0 / 1 / 3 / 5` Scoring Matrix reference table.

### 9.3 Dashboard & Investigation Visualization Specifications

1. **`AlertsTable` ([`components/dashboard/alerts-table.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx)):**
   - **Risk Tier KPI Filter Cards (`selectedRiskFilter = "High"` default):** `High`, `Medium`, `Low`, and `All`.
   - **Two-Tier Filter Toolbar:** Search box (`symbol` or `company`), Alphabet Range filter chips (`ALL`, `A–F`, `G–M`, `N–S`, `T–Z`), 5 binary metric trigger chips (`Price Spike >= 15%`, `Price Z >= 1.645`, `Volume Z >= 1.645`, `Circuit Hits >= 3`, `180D New Highs >= 1`), and client-side CSV download (`pvasf_alerts_{date}.csv`).
   - **Table & Pagination:** Sticky `thead`, sortable columns (`symbol`, `score`, `price_rise_pct`, `price_z`, `volume_z`, `band_hit_days`, `new_high_days`), progress-bar score badges, and configurable page size (`15` default, `25`, `50`, `All`).
2. **`InvestigationWorkspace` ([`components/investigation/investigation-workspace.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx)):**
   - **Concurrent Multi-Endpoint Hydration (`Promise.all`):** Fetches `fetchScripDetail`, `fetchScripParticipants`, `fetchShareholdingBreakdown`, `fetchCorporateActions`, `fetchModelWeights`, and `fetchAvailableTradingDates`.
   - **Live Data Hygiene Badges:** Displays **`Baseline Depth`** amber warning when returned OHLCV sessions `< 170`, and **`Feed Gap`** badge when gap between latest scrip trading session and requested observation date exceeds `15` calendar days.
   - **5 Workspace Tabs:** `OverviewTab`, `ShareholdersTab`, `AnnouncementsTab`, `CorporateActionsTab`, and `ParticipantsTab`. Supports fullscreen workspace toggle (`ESC` exit), chart fullscreen modal ([`FullscreenChartModal`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/fullscreen-chart-modal.tsx)), Excel export, and A4 PDF modal.
   - _Important UI Wiring Note:_ [`Client360Drawer`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/client-360-drawer.tsx) and `onSelectPan` props on [`ShareholdersTab`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shareholders-tab.tsx) / [`ParticipantsTab`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/participants-tab.tsx) + [`fetchClient360`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L550) are fully built, but `InvestigationWorkspace` does not currently mount `<Client360Drawer />` or wire `onSelectPan` (also tracked in §12.2).
3. **`OverviewTab` Quantitative Charts ([`components/investigation/charts.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx)):**
   - **`ParameterRadarChart` (`@mui/x-charts/RadarChart`):** 3-column layout with Left 3 KPI metric cards, center 380px Radar comparing Scrip Parameter Score (`0–5`) vs Risk Reference Ring (`3.0`), Right 2 KPI cards + dark `Composite Risk Profile` summary listing primary drivers.
   - **`CombinedMarketChart` (Recharts `ComposedChart`):** Interactive dual-axis Price + Volume chart with timeframe buttons `"15D" | "1M" (22d) | "3M" (65d) | "6M" (180d, default) | "Max"`, `"Pump Anomaly Detected"` button jumping straight to `"15D"`, shaded active window reference band, toggleable overlays (`20 DMA`, `50 DMA`, `Volume`, `Delivery %`, `Circuit/High Markers`), Y-bounds `priceMin = floor(min*0.94)`, `priceMax = ceil(max*1.06)`, `volMax = ceil(maxVol*3.4)`, and crosshair HUD (`O/H/L/Close`, `Vol`, `Delivery %`, `20 DMA`, `50 DMA`, conditional `bbUpper/bbLower`).
   - **`SurveillanceStatisticalDeck`:** 3 empirical statistical cards (`Price Rise`, `Price Z-Score`, `Volume Z-Score`), computing client-side daily spike counters across history (`abnormalMoveDays >= 1.645`, `criticalMoveDays >= 2.33`, `volSpikeDays` where `volume / rolling15d >= 1.5`).
   - **`AnomalyEventMatrixChart`:** Dual event summary cards (`Hit 180-day high` / `Hit record high`, `Hit >= 90% of price band`).
4. **`ShareholdersTab` & `ParticipantsTab`:**
   - `ShareholdersTab` gracefully renders empty-state compliance notices when `shareholding_summary` / `large_shareholders_registry` hold `0` rows, or reconstructs Promoter vs. Public float share counts client-side when quarterly data is populated.
   - `ParticipantsTab` displays Row 1 Pos/Neg LTP push tables (`Contribution %` bar + `Net LTP Impact` / `Scrip Mvmt %` summary footer), Row 2 Volume Dominance & Bilateral Counterparty Pairs (`PAN 1 ⇄ PAN 2`), Row 3 Profit Makers formatted in `₹ Cr` / `₹ L` (`formatINR`), and Row 4 Reversal Pairs (`RTR %`) & Circular Trade Loops (`A -> B -> C -> A`).

### 9.4 Dual Institutional Dossier Exports (5-Sheet Excel Workbook & 5-Page Print PDF)

#### Backend 5-Sheet Excel Workbook ([`backend/services/excel_exporter.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py), `1,418` lines)

Generated dynamically in-memory via `openpyxl` (`PVASF_Surveillance_{TICKER}_{DATE}.xlsx`) containing real spreadsheet formulas and zero fabricated fallback rows:

| Sheet # | Worksheet Title            | Verified Contents & Dynamic Excel Formulas                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| :-----: | :------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  **1**  | `Executive_Scorecard`      | Case header (`Symbol`, `Company`, `ISIN`, `Observation Date`, `Window`), 6 KPI cards (`Composite Score`, `Risk Tier`, `Status`, `180D Price Change %`, `15D Avg Volume`, `Shortlisted`), 5-parameter table with dynamic contribution formula `=D{row}*(E{row}*20)` + `=SUM(E...:E...)` + `=SUM(F...:F...)`, regulatory narrative                                                                                                                                                                           |
|  **2**  | `Market_Dynamics`          | 7 core market & outlier summary metrics (including `95%/99%/99.9%` outlier thresholds & `Modified Z`), followed by Section 2 ledger slicing `window_history = history[-window_days:]` (**last `window_days` sessions, default `15`, ordered latest-first**), including `=AVERAGE(B...:B...)` (Avg Close) and `=SUM(F...:F...)` (Total Volume) summary row                                                                                                                                                  |
|  **3**  | `Shareholding_Structure`   | 5 demographic KPIs, Section 2 Capital Distribution (`Promoter Group` vs `Public Float`, deriving public/total shares via `int(promoter_shares / (p_pct / 100.0))` + `=SUM(...)` or empty-feed notice), Section 3 `Significant Shareholders Register (Holdings >= 1.00%)` tagging `Substantial (>= 5.0%)` vs `Standard`                                                                                                                                                                                     |
|  **4**  | `Corporate_Actions`        | Capital Actions table (`Record Date`, `Ex-Date`, `Category`, `Purpose`, `Ratio/Value`, `Dilution Factor` amber-highlighted when `abs(dil_val - 1.0) > 1e-6`), Section 2 `Corporate Announcements (15-Day Surveillance Window)`                                                                                                                                                                                                                                                                             |
|  **5**  | `Participant_Surveillance` | Strictly **4** forensic sections: **(1)** Concentrated Market Participants (`volume_share`, `>= 5.0%` flagged), **(2)** Synchronized & Counterparty Trade Pairs (`counterparty_pairs`, `>= 3.0%` flagged `"Potential Synchronized Trade"`, `=SUM(D...:D...)` total), **(3)** LTP Contribution Price Impact Drivers (`pos_ltp[:5] + neg_ltp[:5]`), **(4)** Realized P&L Top Trading Beneficiaries (`profit_makers`, `"Net Cash Gainer"`). _Note: Does **NOT** export `reversal_pairs` or `circular_loops`._ |

#### Frontend 5-Page Vector Print PDF ([`components/investigation/surveillance-dossier-pdf.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx), `1,240` lines)

Renders a zoomable (`50%–150%`, step `15%`) A4 print preview modal using crisp `<VectorRadarChart />` SVG and native `@media print`:

- **Page 1:** Executive Risk Scorecard, Case Header (maps `COMPANY_NAMES` 11 blue-chip override list cleanly, defaults venue display to `"NSE"` when `_exchange === "ALL"`), 5-Parameter Weighted Breakdown, `<VectorRadarChart />`.
- **Page 2:** Market Dynamics & Window Ledger (`history.slice(-windowDays).reverse()`).
- **Page 3:** Shareholding & Demographic Concentration (`Quarterly Float` + `>= 1%` shareholders).
- **Page 4:** Corporate Announcements & Capital Actions (each capped at `.slice(0, 5)`).
- **Page 5:** Participant & Counterparty Forensics (`topParticipants.slice(0, 7)` volume share + `matchedTradePairs.slice(0, 4)` bilateral pairs; does not include RTR/Circular Loops).

### 9.5 Clean-Slate SSO UI Refactor & Legacy Component Boundaries

Following recent UI simplification (`UserProvider` + `app/settings/page.tsx` + `components/layout/app-shell.tsx`):

- `UserProvider` defaults directly to an authenticated **Admin** `defaultActiveUser` (`username: "analyst"`, `role: "Admin"`, `canEditSettings: true`, `isAdmin: true`) whenever `localStorage` holds no JWT token, keeping all routes frictionlessly accessible while remaining SSO/JWT-ready.
- `app/settings/page.tsx` renders **only** `"Model Configuration"`; officer management, user provisioning, and login-modal forms are absent from UI components even though backend RBAC endpoints remain active on FastAPI.

---

## 10. Complete 26-Endpoint API Service Reference Matrix

All HTTP endpoints served by FastAPI v2.5.0 ([`backend/main.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/main.py)) are documented below (`26` logical routes / `27` decorators):

|  #  | Method | Full Path                                                      | Router & Handler                                        | Auth Dependency             | Parameters, Headers & Response Contract                                                                                                                                                                                             |
| :-: | :----- | :------------------------------------------------------------- | :------------------------------------------------------ | :-------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | `GET`  | `/api/v1/surveillance/health`                                  | `surveillance.py`: `health_check()`                     | Public                      | Returns `status: "ONLINE"`, `system`, `engine` info                                                                                                                                                                                 |
|  2  | `GET`  | `/api/v1/surveillance/dates`                                   | `surveillance.py`: `get_available_dates()`              | `get_current_user`          | Returns descending `List[str]` of `daily_market_eod` session dates (`179` dates)                                                                                                                                                    |
|  3  | `GET`  | `/api/v1/surveillance/watchlist`                               | `surveillance.py`: `get_watchlist()`                    | `get_current_user`          | Delegates to `get_scrips(..., watchlist=True)`; params `search`, `as_of_date`, `window_days=15`, `exchange="ALL"`, `page`, `page_size`, `sort_by`, `order="desc"`; emits `X-Total-Count`                                            |
|  4  | `GET`  | `/api/v1/surveillance/scrips`                                  | `surveillance.py`: `get_scrips()`                       | `get_current_user`          | Optional `watchlist: bool`, pagination, sorting, search; returns `List[Dict]`; emits `X-Total-Count` header                                                                                                                         |
|  5  | `GET`  | `/api/v1/surveillance/scrip/{scrip_id}`                        | `surveillance.py`: `get_scrip_detail()`                 | `get_current_user`          | Query `as_of_date`, `window_days=15`, `exchange="ALL"`; returns `181`-session OHLCV + MA20/50 + flags, `metrics`, `score_breakdown`, `summary`, `shareholders`, `announcements`, `corporate_actions` (`404` on unknown scrip)       |
|  6  | `GET`  | `/api/v1/surveillance/scrip/{scrip_id}/participants`           | `surveillance.py`: `get_scrip_participants()`           | `get_current_user`          | Query `as_of_date`, `window_days=15`; returns window `pos_ltp_contributors`, `neg_ltp_contributors`, `ltp_contributors`, `volume_share`, `counterparty_pairs`, `reversal_pairs`, `circular_loops`, `profit_makers` (`404` on error) |
|  7  | `GET`  | `/api/v1/surveillance/scrip/{scrip_id}/shareholding-breakdown` | `surveillance.py`: `get_scrip_shareholding_breakdown()` | `get_current_user`          | Query `as_of_date`; returns `quarterly_history`, `promoter_group`, `major_shareholders`, `promoter_shares_t/180`, `top1_shares_t/180`                                                                                               |
|  8  | `GET`  | `/api/v1/surveillance/scrip/{scrip_id}/corporate-actions`      | `surveillance.py`: `get_scrip_corporate_actions()`      | `get_current_user`          | Query `as_of_date`; returns `BONUS`, `SPLIT`, `DIVIDEND`, `RIGHTS`, `BUYBACK`, `CAPITAL_REDUCTION` records with dilution factor                                                                                                     |
|  9  | `GET`  | `/api/v1/surveillance/scrip/{scrip_id}/export-excel`           | `surveillance.py`: `export_scrip_excel()`               | `get_current_user`          | Query `as_of_date`, `window_days=15`, `exchange="ALL"`; streams 5-sheet `.xlsx` with `Content-Disposition: attachment; filename=PVASF_Surveillance_{sym}_{date}.xlsx`                                                                       |
| 10  | `GET`  | `/api/v1/surveillance/weights`                                 | `surveillance.py`: `get_weights()`                      | `get_current_user`          | Returns active `weights` dict and `threshold` float                                                                                                                                                                                 |
| 11  | `POST` | `/api/v1/surveillance/weights`                                 | `surveillance.py`: `update_weights()`                   | `require_admin`             | Validates `weights` non-negative summing to `100.0 ± 0.01`, `0 <= threshold <= 100` (`400` on invalid); persists to `model_config.json`, clears LRU cache, logs `UPDATE_MODEL_WEIGHTS`                                              |
| 12  | `POST` | `/api/v1/surveillance/upload-eod`                              | `surveillance.py`: `upload_eod()`                       | `require_admin`             | Multipart `file`; allows `.csv/.xlsx/.xls` (`400` else), enforces `<= 50 MB` (`413` else), runs in-memory `load_eod_csv` without writing SQLite                                                                                     |
| 13  | `GET`  | `/api/v1/trades` & `/api/v1/trades/`                           | `trade_matches.py`: `list_trades()`                     | `get_current_user` (router) | Dual-mounted (`""` hidden alias + `"/"`); 18 filter/sort/pagination params (`page=1`, `page_size=50..500`); returns `{data, pagination}`                                                                                            |
| 14  | `GET`  | `/api/v1/trades/stats/daily`                                   | `trade_matches.py`: `daily_stats()`                     | `get_current_user` (router) | Trade count, total matched quantity & value grouped by `(symbol, trade_date)`                                                                                                                                                       |
| 15  | `GET`  | `/api/v1/trades/analysis/wash-trades`                          | `trade_matches.py`: `wash_trade_summary()`              | `get_current_user` (router) | Optional `date_from`, `date_to`; summarizes `is_same_broker_wash == 1` rows by symbol                                                                                                                                               |
| 16  | `GET`  | `/api/v1/trades/analysis/algo-breakdown`                       | `trade_matches.py`: `algo_breakdown()`                  | `get_current_user` (router) | Optional `date_from`, `date_to`; groups `algo_execution_flag` (`Manual` vs `Algo` vs `DMA`) per symbol                                                                                                                              |
| 17  | `GET`  | `/api/v1/trades/participant/{clnt_token}`                      | `trade_matches.py`: `participant_trades()`              | `get_current_user` (router) | Resolves deterministic PAN token across `counterparty_trade_pairs`; paginated                                                                                                                                                       |
| 18  | `GET`  | `/api/v1/trades/{trd_date}/{trd_num}`                          | `trade_matches.py`: `get_trade_detail()`                | `get_current_user` (router) | Single trade lookup by composite `(date, pair_match_id)` (`404` if missing)                                                                                                                                                         |
| 19  | `GET`  | `/api/v1/clients/pan/{pan}`                                    | `clients.py`: `get_client_by_pan()`                     | `get_current_user` (router) | Normalizes PAN uppercase; joins KYC + demat + broker TM ID; logs `LOOKUP_CLIENT_PAN` (`404` if missing)                                                                                                                             |
| 20  | `POST` | `/api/v1/auth/login`                                           | `auth.py`: `login()`                                    | Public + Rate Limiter       | JSON `{username, password}`; checks `LoginRateLimiter` (`429`), authenticates PBKDF2 hash (`401` on fail + audit `LOGIN_FAILED`), issues 24h token (`LOGIN_SUCCESS`)                                                                |
| 21  | `GET`  | `/api/v1/auth/me`                                              | `auth.py`: `get_me()`                                   | `get_current_user`          | Returns `UserResponse` for bearer token user or `DEFAULT_USER`                                                                                                                                                                      |
| 22  | `GET`  | `/api/v1/auth/users`                                           | `auth.py`: `list_users()`                               | `require_admin`             | Lists all `portal_user_accounts` (`UserResponse[]`)                                                                                                                                                                                 |
| 23  | `POST` | `/api/v1/auth/users`                                           | `auth.py`: `create_user()`                              | `require_admin`             | Creates new officer account (`>= 6`-char password, valid role), logs `CREATE_USER`                                                                                                                                                  |
| 24  | `PUT`  | `/api/v1/auth/users/{user_id}/role`                            | `auth.py`: `update_user_role()`                         | `require_admin`             | Updates role with last-active-Admin anti-lockout guard; logs `UPDATE_USER_ROLE`                                                                                                                                                     |
| 25  | `PUT`  | `/api/v1/auth/users/{user_id}/toggle`                          | `auth.py`: `toggle_user_active()`                       | `require_admin`             | Toggles `is_account_active` with last-active-Admin anti-lockout guard; logs `TOGGLE_USER_STATUS`                                                                                                                                    |
| 26  | `GET`  | `/api/v1/auth/audit-logs`                                      | `auth.py`: `get_audit_logs()`                           | `require_analyst`           | Query `limit` (`1–500`, default `100`); returns latest `compliance_audit_logs` (`Admin` & `Analyst` only; `Viewer` -> `403`)                                                                                                        |

---

## 11. Authentication, Clean-Slate SSO, RBAC & Security Controls

### 11.1 Password Hashing, Token Format & Production Secret Guard

- **Password Storage ([`backend/security.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/security.py)):** `hash_password()` generates a **16-byte cryptographic random salt** (`os.urandom(16)`) and computes **100,000 iterations** of **PBKDF2-HMAC-SHA256** (`pbkdf2_sha256$100000$<salt_hex>$<digest_hex>`). Verification uses constant-time `hmac.compare_digest` (supporting legacy SHA-256 HMAC fallback migration).
- **Session Tokens:** `create_access_token()` serializes JSON `{..., iat, exp}` with **24-hour expiration** (`TOKEN_EXPIRE_HOURS = 24`) formatted as `<payload_hex>.<hmac_sha256_sig>`. Tampered, malformed, or expired explicit tokens always raise `HTTP 401`.
- **Production Startup Fail-Fast:** When `PVASF_ENV` or `ENVIRONMENT` is `"production"` / `"prod"`, `backend/security.py` raises `RuntimeError` at import time unless `PVASF_SECRET_KEY` is explicitly overridden away from `DEFAULT_DEV_SECRET`.

### 11.2 Clean-Slate SSO Gateway vs. `PVASF_STRICT_AUTH` Mode

- **Clean-Slate Development / Pre-SSO Default (`PVASF_STRICT_AUTH` unset/`false`):**
  When requests arrive without an explicit `Authorization: Bearer <token>` header, `get_current_user()` returns `DEFAULT_USER` (`CurrentUser(user_id=1, username="analyst", role="Admin", email="analyst@exchange.internal")`), unblocking all frontend routes prior to corporate OIDC integration while keeping JWT token validation active whenever a token _is_ sent.
- **Strict Enforcement (`PVASF_STRICT_AUTH=true`, enabled in [`tests/conftest.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/conftest.py)):**
  Missing tokens immediately return `HTTP 401 Unauthorized`, and `require_role(...)` strictly enforces seeded database roles:
  - `require_admin` -> `["Admin"]` (`POST /weights`, `POST /upload-eod`, user provisioning/toggling)
  - `require_analyst` -> `["Admin", "Analyst"]` (`GET /auth/audit-logs`)
  - `require_viewer` -> `["Admin", "Analyst", "Viewer"]`

### 11.3 Seeded Portal Officer Profiles ([`backend/db/seed.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/seed.py))

| Username        | Assigned Role | Full Name & Email                                          | Department                    | Initial Password |
| :-------------- | :------------ | :--------------------------------------------------------- | :---------------------------- | :--------------- |
| `vishesh_admin` | **Admin**     | Vishesh Sanghvi (`vishesh@surveillance.exchange.org`)      | Surveillance & Risk Oversight | `vishesh123`     |
| `arao_analyst`  | **Analyst**   | Ananya Rao (`arao@surveillance.exchange.org`)              | Market Conduct Division       | `arao123`        |
| `analyst_surv`  | **Analyst**   | Surveillance Officer (`analyst@surveillance.exchange.org`) | Trade Investigations          | `analyst123`     |
| `guest_viewer`  | **Viewer**    | Audit Guest (`viewer@surveillance.exchange.org`)           | Compliance Review             | `guest123`       |

### 11.4 Edge Defenses & Resource Guards

- **Brute-Force Rate Limiting ([`backend/routers/auth.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/auth.py)):** Global singleton `_rate_limiter = LoginRateLimiter(max_attempts=25, window_seconds=60, lockout_seconds=30)` tracks failed attempts per client IP (`429 Too Many Requests` with remaining cooldown message).
- **Upload Format & Size Enforcement (`POST /api/v1/surveillance/upload-eod`):** Rejects extensions outside `(".csv", ".xlsx", ".xls")` with `400 Bad Request`; reads capped stream up to `50 MB + 1024 B`, returning `413 Payload Too Large` when exceeded.
- **Anti-Lockout Governance (`AuthService`):** Refuses `update_user_role` demotion or `toggle_user_active` deactivation if the user is the sole remaining active `Admin` in `portal_user_accounts`.

---

## 12. Verification Suite Inventory, Known Divergences & Teradata Offload Blueprint

### 12.1 Automated Pytest, Parity, Node E2E & Static Verification Suites

| Verification Layer                    | File / Command                                                                                                                                                                                                                           | Scope & Coverage                                                                                                                                                                                                                                                                                                                                     |
| :------------------------------------ | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Isolated Pytest E2E Suite**         | [`tests/test_surveillance_e2e.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/test_surveillance_e2e.py) + [`tests/conftest.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/conftest.py)                            | **22 tests across 6 classes** (`TestSurveillanceDatabase` [5], `TestSQLAlchemyModels` [2], `TestSurveillanceEngineMath` [3], `TestProprietaryLeakPrevention` [2], `TestFastAPIEndpoints` [6], `TestSecurityHardenings` [4]) executing against an isolated `sqlite3.backup` temp DB with `PVASF_STRICT_AUTH=true`.                                    |
| **Core Regression Unit Suite**        | [`tests/test_core_logic_fixes.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/tests/test_core_logic_fixes.py)                                                                                                                       | **17 targeted tests** (total **39 pytest tests**) verifying zero-close filtering, missing-circuit quantile fallback, OCCL daily flag parity, dilution consistency, CSV cache invalidation, shareholding chronological sort & multi-row summation, Excel band/weight formulas, LTP movement %, and `audit-logs` RBAC.                                 |
| **Mathematical DB Parity Verifier**   | [`scripts/cross_verify_data_parity.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/cross_verify_data_parity.py)                                                                                                             | Compares independent raw Pandas SQLite calculations against live FastAPI endpoints (`SKMEGGPROD`, `GUJRAFFIA`, etc.).                                                                                                                                                                                                                                |
| **Multi-Role E2E Node Verifier**      | [`scripts/verify_e2e.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/verify_e2e.mjs)                                                                                                                                       | Exercises Admin/Analyst/Viewer logins, 403 RBAC rejections, weight save-audit-restore roundtrip, score contribution sum equality, and SSR checks.                                                                                                                                                                                                    |
| **Route & Contract Smoke Suites**     | [`scripts/test_frontend_routes.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/test_frontend_routes.mjs), [`scripts/test_frontend_api.mjs`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/test_frontend_api.mjs) | Verifies HTTP 200 HTML rendering across Next.js App Router pages, `/analyse/*` redirect, and 14 live proxy API calls.                                                                                                                                                                                                                                |
| **Static & Automated Checks**           | `npx tsc --noEmit`<br/>`npm run lint`<br/>`python3 -m compileall -q ...`<br/>`pytest tests/test_surveillance_e2e.py` | Static builds passed (`TSC_OK`, `COMPILEALL_OK`, `next lint` exit `0` with 1 hook-deps warning). Full E2E suite ran in `93.55s` (`21 passed, 1 failed` at `test_orm_query_all_15_entities` line `136` expecting `>= 200` calendar rows vs cleaned `179`, with line `140` expecting `>= 1` audit log vs cleaned `0`). Filtered `test_core_logic_fixes.py` subset (`8 selected`) passed (`8 passed in 48.75s`). |

### 12.2 Code-Verified Cross-Layer Divergences & Technical Debt

Direct full-codebase reading uncovered seven concrete cross-layer mismatches that engineers should keep in mind before modifying pipelines or migrating to Teradata:

1. **`market_baseline_stats` Stored by ETL vs. Unused at Runtime (Definition Mismatch):**
   - `scripts/ingest_market_eod.py` writes **single-day** 180-session rolling `mean`/`std` of `total_traded_quantity` and `daily_return` directly from `input_df` (without reading prior SQLite history on incremental loads).
   - Runtime `SurveillanceEngine` **ignores `market_baseline_stats` completely** and computes **2-stage rolling means** (`mean`/`std` of **15-day moving averages** across the prior `180` sessions). Direct column substitution would alter every Price Z and Volume Z score!
2. **`MarketCalendarService` vs. `trading_session_calendar` SQL Table:**
   - `ingest_market_eod.py` populates SQL `trading_session_calendar` (`179` rows matching `daily_market_eod` dates `2025-02-11`..`2025-11-03`), yet `MarketCalendarService` reads only [`backend/data/market_calendar.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/data/market_calendar.json) (`"2026"` holidays only), and `get_available_trading_dates()` reads `DISTINCT trade_date FROM daily_market_eod`.
3. **SQL View vs. Python Engine Upper-Circuit Logic:**
   - SQL view `v_daily_surveillance_summary` defines `is_upper_circuit_hit = CASE WHEN close_price >= upper_circuit_limit THEN 1 ELSE 0 END`.
   - Runtime `SurveillanceEngine` Metric 4 evaluates `intraday high >= 0.90 * daily_band`, catching stocks hitting upper bands intraday without locking at close.
4. **`Client360Drawer` Component Built But Unwired in Workspace:**
   - [`components/investigation/client-360-drawer.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/client-360-drawer.tsx), [`fetchClient360()`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L550), `onSelectPan` props on [`ParticipantsTab`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/participants-tab.tsx) / [`ShareholdersTab`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shareholders-tab.tsx), and `GET /api/v1/clients/pan/{pan}` exist, yet `InvestigationWorkspace` does not currently render `<Client360Drawer />` or pass an `onSelectPan` handler.
5. **Reversal Pairs (RTR) & Circular Trade Loops Omitted From Dual Exports:**
   - `SurveillanceEngine.analyze_participants()`, `GET /scrip/{id}/participants`, and UI `ParticipantsTab` include `reversal_pairs` and `circular_loops`, whereas `excel_exporter.py` Sheet 5 (`Participant_Surveillance`) exports only 4 tables and `surveillance-dossier-pdf.tsx` Page 5 exports only 2 tables (volume share + counterparty pairs).
6. **Mixed 180-Day Price Change Semantics in API & UI:**
   - Metric 1 `price_rise_pct` measures **`last15_high` vs adjusted `close_{T-180}`**. Meanwhile, `summary.price_change_pct` (`get_scrips_summary` & `get_scrip_detail`) and the chart header % compare **`latest_close` vs adjusted `close_{T-180}`** (or earliest close in timeframe).
7. **Configuration Formatting Quirk (`.env.example`) & Upload Persistence Scope:**
   - [`.env.example`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/.env.example) line `14` contains leading whitespace formatting (`_SECRET_KEY=...` instead of `PVASF_SECRET_KEY=...`) and comments referencing `:8000` instead of FastAPI's current `:8005` default.
   - `POST /api/v1/surveillance/upload-eod` loads uploaded CSV/Excel data into `service.current_df` **in RAM only** (ephemeral across backend restarts), unlike CLI `ingest_market_eod.py` which commits to `daily_market_eod`.

### 12.3 Teradata Vantage MPP & Ingestion Pre-Computation Alignment Blueprint

To offload statistical computation cleanly to **Teradata Vantage MPP** (using `PARTITION BY symbol ORDER BY trade_date`, Monthly PPI `RANGE_N(trade_date ...)`, and `(symbol, trade_date)` NUPI) **with zero mathematical drift from `SurveillanceEngine`**, window SQL MUST mirror PVASF's exact **2-stage rolling average**, `* 100` percentage-point scaling, and **`180 PRECEDING AND 1 PRECEDING`** background exclusion:

```sql
-- Exact Teradata Vantage / ANSI SQL equivalent of SurveillanceEngine Metrics 1-3 baselines
-- Uses 3 stages so no OLAP window function is nested inside another OVER(...) clause.
WITH step1_returns AS (
    SELECT
        symbol,
        trade_date,
        close_price,
        day_high_price,
        total_traded_quantity,
        ((close_price - NULLIF(LAG(close_price, 1) OVER (PARTITION BY symbol ORDER BY trade_date), 0))
            / NULLIF(LAG(close_price, 1) OVER (PARTITION BY symbol ORDER BY trade_date), 0)) * 100.0 AS daily_ret_pct,
        -- Close at T-180 (falls back to earliest close when < 181 sessions exist)
        COALESCE(
            LAG(close_price, 180) OVER (PARTITION BY symbol ORDER BY trade_date),
            FIRST_VALUE(close_price) OVER (
                PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            )
        ) AS base_price_180d
    FROM daily_market_eod
),
step2_15d_rolling AS (
    SELECT
        symbol,
        trade_date,
        close_price,
        day_high_price,
        total_traded_quantity,
        base_price_180d,
        -- Stage 1: 15-session rolling averages
        AVG(total_traded_quantity) OVER (
            PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 14 PRECEDING AND CURRENT ROW
        ) AS vol_15d_avg,
        AVG(daily_ret_pct) OVER (
            PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 14 PRECEDING AND CURRENT ROW
        ) AS ret_15d_avg_pct,
        MAX(day_high_price) OVER (
            PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 180 PRECEDING AND 1 PRECEDING
        ) AS prior_180d_peak_high
    FROM step1_returns
)
-- Step 3: Evaluate prior 180-session μ and sample σ (excluding current row t)
SELECT
    symbol,
    trade_date,
    base_price_180d,
    prior_180d_peak_high,
    AVG(vol_15d_avg) OVER (
        PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 180 PRECEDING AND 1 PRECEDING
    ) AS vol_15d_bg_mean,
    STDDEV_SAMP(vol_15d_avg) OVER (
        PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 180 PRECEDING AND 1 PRECEDING
    ) AS vol_15d_bg_std,
    AVG(ret_15d_avg_pct) OVER (
        PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 180 PRECEDING AND 1 PRECEDING
    ) AS ret_15d_bg_mean,
    STDDEV_SAMP(ret_15d_avg_pct) OVER (
        PARTITION BY symbol ORDER BY trade_date ROWS BETWEEN 180 PRECEDING AND 1 PRECEDING
    ) AS ret_15d_bg_std
FROM step2_15d_rolling;
```

**Production Scaling Prerequisites Before Cutting Over From In-Process Calculation:**

1. **Incremental Window History in ETL:** Before reading `market_baseline_stats` from SQLite ingestion, `scripts/ingest_market_eod.py` must load the prior ~200 sessions from `daily_market_eod` per symbol during incremental runs; otherwise daily 1-day uploads yield `NULL`/`1`-row baselines.
2. **2-Stage Rolling Parity:** Update both SQLite ETL and Teradata views to store mean/std of **`15`-day moving averages** (or parameterize window length `15`) rather than raw single-day values, preserving exact `1.645` / `2.33` / `3.09` outlier calibration.
3. **Flexible Weight & Window Re-Scoring:** Keeping raw `z`-inputs / sub-scores allows `POST /api/v1/surveillance/weights` and `?window_days=` slider interactions to re-score instantly, whereas hard-baking composite `risk_score` at Teradata ingestion freezes custom `window_days` and dynamic weight experimentation.

---

_End of System Architecture Guide (`v12.0.0`)._
