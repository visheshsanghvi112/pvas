# PVASF — Current API Calling & View-Model Deep Dive

This document provides a deep, technical breakdown of **how the frontend communicates with the backend** in the current Price-Volume Alert Surveillance Framework (PVASF).

---

## 1. Core Architectural Philosophy: Page-Wise (BFF) Pattern

Instead of traditional, fine-grained REST where a page must make 10 separate API calls to stitch together prices, company names, Z-scores, and circuit limits, PVASF uses the **Page-Wise View-Model (Backend-For-Frontend)** design:

* **1 Screen = 1 Composite Network Request:** Each endpoint bundles all required time-series, anomaly scores, and metadata into a single ready-to-render JSON payload.
* **Zero Client-Side Math:** All 180-day baseline rolling stats, standard deviations, moving averages, and composite scores are calculated server-side before delivery.
* **Central Client Abstraction:** All HTTP communication is isolated inside [`lib/api.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts). Frontend components never write raw `fetch()` calls; they call typed helper functions.

---

## 2. Client Transport & Authentication Layer

### Configuration & Base URL
* **Base URL:** Defined via `process.env.NEXT_PUBLIC_API_URL` with a fallback to `http://localhost:8005`.
* **Transport Helper:** `fetchWithAuth(url, options)` in [`lib/api.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L344) handles all outbound requests:
  1. Retrieves the active JWT Bearer Token from `localStorage.getItem("pvasf_auth_token")` or cookie.
  2. Injects the `Authorization: Bearer <token>` header into every request.
  3. If a `401 Unauthorized` is returned (expired token), it automatically invokes `ensureAuthToken()` to re-authenticate transparently.

---

## 3. Deep Breakdown by Page & Feature

---

### Module 1: Executive Watchlist Dashboard (`/`)
* **Page Source:** [`app/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx)
* **Goal:** Renders the 2,191-stock universe, Scrip Alphabet allotment tabs (`A-E`, `F-J`, etc.), live anomaly filter pills, and risk tier badges.

#### API 1.1: Trading Calendar Dates
* **Function:** `fetchAvailableTradingDates()`
* **Endpoint:** `GET /api/v1/surveillance/dates`
* **Backend Handler:** `get_available_dates()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L26)
* **Underlying Source:** `trading_session_calendar` table via `MarketCalendarService`.
* **Response Payload:**
```json
[
  "2025-11-03",
  "2025-10-31",
  "2025-10-30",
  "..."
]
```
* **UI Usage:** Populates the "Observation Date" dropdown calendar so officers can rewind surveillance to any historical trading day.

---

#### API 1.2: Watchlist & Scrip Summary Deck
* **Function:** `fetchWatchlist(search, asOfDate, windowDays, exchange)`
* **Endpoint:** `GET /api/v1/surveillance/watchlist`
* **Query Parameters:**
  * `search` *(string)*: Substring filter matching ticker or company name.
  * `as_of_date` *(string, optional)*: EOD observation date `YYYY-MM-DD`. Defaults to latest session.
  * `window_days` *(int)*: Observation lookback window (default: `15`).
  * `exchange` *(string)*: Market scope (`ALL`, `NSE`, `BSE`).
* **Backend Handler:** `get_watchlist()` calling `EODSurveillanceService.get_scrips_summary()` in [`backend/services/surveillance_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L483).
* **Response Payload (Array of ScripSummary objects):**
```json
[
  {
    "ticker": "SKMEGGPROD",
    "symbol": "SKMEGGPROD",
    "company": "SKM EGG PRODUCTS EXPORT",
    "isin": "INE941D01014",
    "latest_close": 425.80,
    "price_change_pct": 20.00,
    "risk_score": 80.00,
    "score": 80.00,
    "price_rise_pct": 145.20,
    "price_z": 2.85,
    "volume_z": 3.12,
    "band_hit_days": 4,
    "new_high_days": 6,
    "watchlist": true,
    "threshold": 60.0,
    "risk": "High",
    "status": "Open",
    "exchange_scope": "ALL",
    "data_quality": [],
    "venue_trigger": null
  }
]
```
* **UI Usage:** Renders the sticky-column data table on the home screen. Powers the 5 instant anomaly filter toggles (`Price ≥ 15%`, `Price Z ≥ 1.65σ`, `Vol Z ≥ 1.65σ`, `Circuit ≥ 3d`, `180D Highs ≥ 1`).

---

### Module 2: Single-Stock Forensic Analysis (`/analysis/[symbol]`)
* **Page Source:** [`app/analysis/[symbol]/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/analysis/[symbol]/page.tsx) $\rightarrow$ [`components/investigation/investigation-workspace.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx)
* **Goal:** A multi-tab forensic workspace providing deep quantitative, participant, shareholding, and corporate action evidence for a flagged stock.

When the user enters `/analysis/SKMEGGPROD`, the workspace executes **parallel API calls** to hydrate all tabs independently:

#### API 2.1: Scrip Overview & Historical Chart Series (Overview Tab)
* **Function:** `fetchScripDetail(symbol, asOfDate, windowDays, exchange)`
* **Endpoint:** `GET /api/v1/surveillance/scrip/{symbol}`
* **Backend Handler:** `get_scrip_detail()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L61)
* **Response Payload (Composite Overview View-Model):**
```json
{
  "ticker": "SKMEGGPROD",
  "company": "SKM EGG PRODUCTS EXPORT",
  "isin": "INE941D01014",
  "risk": "High",
  "status": "Open",
  "score": 80.00,
  "threshold": 60.0,
  "watchlist": true,
  "price_band": 0.20,
  "metrics": {
    "price_rise_pct": 145.20,
    "price_rise_score": 3,
    "price_z": 2.85,
    "price_z_score": 3,
    "volume_z": 3.12,
    "volume_z_score": 5,
    "band_hit_days": 4,
    "band_score": 1,
    "new_high_days": 6,
    "new_high_score": 3,
    "final_score": 80.00,
    "price_mean": 0.0012,
    "price_std": 0.0215,
    "volume_mean": 245000.0,
    "volume_std": 412000.0
  },
  "score_breakdown": [
    {"label": "Price Rise", "score": 3, "weight": 20.0, "contribution": 12.0},
    {"label": "Price Z", "score": 3, "weight": 20.0, "contribution": 12.0},
    {"label": "Volume Z", "score": 5, "weight": 20.0, "contribution": 20.0},
    {"label": "Band Persistence", "score": 1, "weight": 20.0, "contribution": 4.0},
    {"label": "180 Day New High", "score": 3, "weight": 20.0, "contribution": 12.0}
  ],
  "history": [
    {
      "date": "2025-11-03",
      "open": 355.00,
      "high": 425.80,
      "low": 352.00,
      "close": 425.80,
      "volume": 1850420,
      "delivery_pct": 34.2,
      "ma20": 342.10,
      "ma50": 310.50,
      "is_band_hit": true,
      "is_new_high": true
    }
  ],
  "summary": {
    "start_price": 173.50,
    "latest_close": 425.80,
    "price_change_pct": 145.42,
    "avg_15d_volume": 412000
  }
}
```
* **UI Usage:** Renders the dual-axis 180-day price/volume chart, 20-DMA and 50-DMA overlays, delivery % indicators, the 5-parameter Radar Signature chart, and the 3-pillar normal distribution bell curve deck.

---

#### API 2.2: Participant Conduct & Ring Detection (Participants Tab)
* **Function:** `fetchScripParticipants(symbol, asOfDate, windowDays)`
* **Endpoint:** `GET /api/v1/surveillance/scrip/{symbol}/participants`
* **Backend Handler:** `get_scrip_participants()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L75)
* **Underlying Source:** `participant_daily_trades` and `counterparty_trade_pairs` processed through `SurveillanceEngine.analyze_participants()`.
* **Response Payload (Participant View-Model):**
```json
{
  "ltp_contributors": [
    {
      "PAN": "AAAPA1234K",
      "LTPContribution": 14.50,
      "PosContVal": 18.20,
      "NegContVal": 3.70,
      "Effect": "POSITIVE"
    }
  ],
  "volume_share": [
    {
      "PAN": "AAAPA1234K",
      "PANVolume": 450000,
      "VolumeSharePercent": 24.32
    }
  ],
  "counterparty_pairs": [
    {
      "Pair": "AAAPA1234K <-> BBBPB5678L",
      "Volume": 320000,
      "SharePercent": 17.29
    }
  ],
  "reversal_pairs": [
    {
      "Pair": "AAAPA1234K <-> BBBPB5678L",
      "Vol_A_to_B": 160000,
      "Vol_B_to_A": 155000,
      "ReversedVolume": 155000,
      "GrossVolume": 315000,
      "ReversalRatio": 98.41
    }
  ],
  "circular_loops": [
    {
      "Cycle": "PAN1 -> PAN2 -> PAN3 -> PAN1",
      "Length": 3,
      "RotatedVolume": 85000,
      "GrossVolume": 260000,
      "EfficiencyPercent": 32.7
    }
  ],
  "profit_makers": [
    {
      "PAN": "AAAPA1234K",
      "BuyVolume": 160000,
      "SellVolume": 155000,
      "RealizedPnL": 1425000.00
    }
  ]
}
```
* **UI Usage:** Renders the 5 sub-sections of the Participants Tab: Net LTP Pushers, Dominant Volume Concentrators, Collusive Matched Pairs, Wash Trade Reversal Ratio (RTR %), and Graph Circular Loops.

---

#### API 2.3: Shareholding Pattern Breakdown (Shareholders Tab)
* **Function:** `fetchShareholdingBreakdown(symbol, asOfDate)`
* **Endpoint:** `GET /api/v1/surveillance/scrip/{symbol}/shareholding-breakdown`
* **Backend Handler:** `get_scrip_shareholding_breakdown()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L92)
* **Underlying Source:** `shareholding_summary` and `large_shareholders_registry`.
* **Response Payload:**
```json
{
  "summary": {
    "promoter_percent": 58.45,
    "public_percent": 41.55,
    "top_1pct_concentration": 12.30,
    "unique_holding_pans": 14250,
    "filing_date": "2025-09-30"
  },
  "substantial_holders": [
    {
      "holder_name": "Nova Promoter Trust",
      "holder_pan": "AAACN1234F",
      "shares_held": 42000000,
      "percentage": 42.00,
      "pledged_percentage": 0.00
    }
  ]
}
```

---

#### API 2.4: Corporate Action Disclosures (Actions Tab)
* **Function:** `fetchCorporateActions(symbol, asOfDate)`
* **Endpoint:** `GET /api/v1/surveillance/scrip/{symbol}/corporate-actions`
* **Backend Handler:** `get_scrip_corporate_actions()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L101)
* **Underlying Source:** `corporate_events_feed`.
* **Response Payload:**
```json
[
  {
    "announcement_date": "2025-10-20",
    "action_category": "BONUS",
    "announcement_purpose": "Board approves 1:1 Bonus Issue of Equity Shares",
    "ratio_or_value": "1:1",
    "record_date": "2025-10-28",
    "ex_date": "2025-10-27"
  }
]
```

---

#### API 2.5: Client 360 PAN Investigation Drawer
* **Function:** `fetchClient360(pan)`
* **Endpoint:** `GET /api/v1/clients/pan/{pan}`
* **Backend Handler:** `get_client_by_pan()` in [`backend/routers/clients.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/clients.py#L36)
* **Underlying Source:** `client_identity_master` cross-referenced with `client_demat_accounts` and `participant_daily_trades`.
* **Response Payload:**
```json
{
  "pan": "ABNPP8622K",
  "clnt_id": "CLI-8622",
  "legal_name": "PADMABEN MUKESHBHAI PATEL",
  "client_category": "INDIVIDUAL",
  "category_decoded": "Resident Individual (Code 1)",
  "trading_member_id": "10548",
  "city": "AHMEDABAD",
  "state": "GUJARAT",
  "demat_accounts": [
    {
      "depository": "NSDL",
      "dp_id": "IN300126",
      "client_id": "11234567",
      "account_status": "ACTIVE"
    }
  ]
}
```
* **UI Usage:** Triggered whenever an officer clicks on any PAN link across any table. Slides out a lateral 360-degree drawer showing KYC entity details and linked depository accounts.
* **Compliance Side-Effect:** Automatically writes an audit log entry (`LOOKUP_CLIENT_PAN`) in `compliance_audit_logs`.

---

#### API 2.6: Institutional Excel Dossier Export
* **Function:** `downloadScripExcel(symbol, asOfDate, windowDays, exchange)`
* **Endpoint:** `GET /api/v1/surveillance/scrip/{symbol}/export-excel`
* **Backend Handler:** `export_scrip_excel()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L110)
* **Response:** Binary Stream (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`).
* **Underlying Engine:** [`backend/services/excel_exporter.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py) builds a formatted 5-tab workbook (`Overview`, `Historical Prices`, `Participant Audit`, `Shareholding`, `Corporate Actions`).

---

### Module 3: Security & Compliance Audit Trail (`/history`)
* **Page Source:** [`app/history/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/history/page.tsx)
* **Goal:** Provides an immutable audit trail of surveillance officer activity, model changes, and PII lookups.

#### API 3.1: Audit Log Stream
* **Endpoint:** `GET /api/v1/auth/audit-logs?limit=200`
* **Backend Handler:** `get_audit_logs()` in [`backend/routers/auth.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/auth.py#L173)
* **Underlying Source:** `compliance_audit_logs` table.
* **Response Payload:**
```json
[
  {
    "id": 1353,
    "timestamp": "2026-11-18T16:34:00Z",
    "username": "vishesh_admin",
    "role": "Admin",
    "action": "UPDATE_MODEL_WEIGHTS",
    "target": "MODEL_CONFIG",
    "details": "Updated weights: Price Rise 20.0, Price Z 20.0, Vol Z 20.0. Threshold: 60.0",
    "ip_address": "127.0.0.1"
  }
]
```

---

### Module 4: Settings & Model Calibration (`/settings`)
* **Page Source:** [`app/settings/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/settings/page.tsx)
* **Goal:** Admin interface to calibrate weights ($w_1 \dots w_5$) and the shortlist cutoff threshold.

#### API 4.1: Fetch Model Weights
* **Function:** `fetchModelWeights()`
* **Endpoint:** `GET /api/v1/surveillance/weights`
* **Backend Handler:** `get_weights()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L167)
* **Response Payload:**
```json
{
  "weights": {
    "price_rise": 20.0,
    "price_z": 20.0,
    "volume_z": 20.0,
    "band_persistence": 20.0,
    "new_high": 20.0
  },
  "threshold": 60.0
}
```

#### API 4.2: Update Model Weights
* **Function:** `saveModelWeights(weights, threshold)`
* **Endpoint:** `POST /api/v1/surveillance/weights`
* **Backend Handler:** `update_weights()` in [`backend/routers/surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L176)
* **Payload Sent:**
```json
{
  "weights": {
    "price_rise": 25.0,
    "price_z": 25.0,
    "volume_z": 20.0,
    "band_persistence": 15.0,
    "new_high": 15.0
  },
  "threshold": 65.0
}
```
* **Side Effects:** Persists to `backend/db/model_config.json`, clears in-memory caches, and writes an entry into `compliance_audit_logs`.

---

## 4. Summary Matrix (API Route vs Frontend Component)

| # | Route | Method | Frontend Caller (`lib/api.ts`) | UI Component / Page | Purpose |
| :-: | :--- | :---: | :--- | :--- | :--- |
| 1 | `/api/v1/surveillance/dates` | `GET` | `fetchAvailableTradingDates()` | `app/page.tsx`, `investigation-workspace.tsx` | Calendar date picker options |
| 2 | `/api/v1/surveillance/watchlist` | `GET` | `fetchWatchlist()` | `app/page.tsx`, `app-shell.tsx` (Search) | Watchlist table & global search |
| 3 | `/api/v1/surveillance/scrip/{symbol}` | `GET` | `fetchScripDetail()` | `investigation-workspace.tsx` (Overview) | 180D OHLCV chart & 5 anomaly scores |
| 4 | `/api/v1/surveillance/scrip/{symbol}/participants` | `GET` | `fetchScripParticipants()` | `participants-tab.tsx` | LTP pushers, wash trades & rings |
| 5 | `/api/v1/surveillance/scrip/{symbol}/shareholding-breakdown` | `GET` | `fetchShareholdingBreakdown()` | `shareholders-tab.tsx` | Float breakdown & substantial holders |
| 6 | `/api/v1/surveillance/scrip/{symbol}/corporate-actions` | `GET` | `fetchCorporateActions()` | `corporate-actions-tab.tsx` | Dividends, bonus, split history |
| 7 | `/api/v1/clients/pan/{pan}` | `GET` | `fetchClient360()` | `client-360-drawer.tsx` | Lateral Client 360 KYC & Demat drawer |
| 8 | `/api/v1/surveillance/scrip/{symbol}/export-excel` | `GET` | `downloadScripExcel()` | `investigation-workspace.tsx` (Export) | 5-Tab Institutional Excel Dossier |
| 9 | `/api/v1/surveillance/weights` | `GET` / `POST` | `fetchModelWeights()` / `saveModelWeights()` | `app/settings/page.tsx` | Weight calibration & threshold sliders |
| 10 | `/api/v1/auth/audit-logs` | `GET` | `fetchAuditLogs()` | `app/history/page.tsx` | Compliance audit trail records |
