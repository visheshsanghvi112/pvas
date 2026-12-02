# PVASF — Data Feed Audit, Ingestion Lineage & Calculation Tracking

**Document Version:** 3.0.0 (End-to-End Code & Warehouse Forensic Audit)  
**Framework Target:** Price-Volume Alert Surveillance Framework (PVASF)  
**Primary Specifications:**  
* [`PVASF_CORE_SPEC.md`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PVASF_CORE_SPEC.md) (Core Surveillance Engine & Mathematical Formulas)  
* [`DATA_REQUEST_SPEC.md`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/DATA_REQUEST_SPEC.md) (Formal Data Delivery Schema)  
**Database Target:** `backend/db/surveillance.db` (SQLite relational warehouse)  
**Last Updated:** 2026-11-26

---

## 1. Executive Summary: Data Lineage & What This Audit Tracks

This document is the single source of truth tracking **where every data point in PVASF comes from**:
1. **Raw Delivered Excel Columns** (exact headers inside the 5 exchange Excel files).
2. **Ingestion-Time Calculations, Heuristics & Synthetic Fallbacks** (computed in `scripts/ingest_*.py` before writing to `surveillance.db`).
3. **Backend Runtime ("On-the-Fly") Calculations** (computed dynamically per request or cache-warm in `pv_alert_surveillance.py`, `surveillance_service.py`, `client_service.py`, `trade_matches_repo.py`, and `excel_exporter.py`).
4. **Frontend UI ("On-the-Fly") Calculations & Fallbacks** (computed in React components `charts.tsx`, `alerts-table.tsx`, `shareholders-tab.tsx`, `surveillance-dossier-pdf.tsx`, `app-shell.tsx`).

### Delivered Raw Excel Files Overview

| File Name | Functional Scope | Period Covered | Trading Days | Total Records | Unique Scrips | Primary Spec Section | Delivery Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| [`result_part1.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/result_part1.xlsx) | EOD Market OHLCV & Circuit Limits (Part 1) | 2025-02-11 $\rightarrow$ 2025-07-03 | 96 Days | **176,056** | 2,010 | **Section 1: Daily Market OHLCV** | **COMPLETE** |
| [`result_part2.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/result_part2.xlsx) | EOD Market OHLCV & Circuit Limits (Part 2) | 2025-07-04 $\rightarrow$ 2025-11-03 | 83 Days | **157,918** | 2,155 | **Section 1: Daily Market OHLCV** | **COMPLETE** |
| **Combined EOD Universe** | **Full 180-Day EOD Baseline Universe** | **2025-02-11 $\rightarrow$ 2025-11-03** | **179 Days** | **333,974** | **2,191** | **Section 1 (Complete)** | **ACTIVE IN DB** |
| [`client_data.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/client_data.xlsx) | Participant Trading & Intraday LTP Impact | 2025-10-14 $\rightarrow$ 2025-11-03 | Up to 14 Days | **58,898** | 3 | **Section 2: Participant Conduct** | **ACTIVE IN DB** |
| [`PAN_PAIR_GUJRAFFIA.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PAN_PAIR_GUJRAFFIA.xlsx) | Counterparty Matched Trades & Rings | 2025-10-14 $\rightarrow$ 2025-10-21 | 6 Days | **2,713** | 1 (`GUJRAFFIA`) | **Section 3: Matched Pairs** | **INGESTED & ACTIVE** |
| [`PAN_PAIR_SKMEGGPROD.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PAN_PAIR_SKMEGGPROD.xlsx) | Counterparty Matched Trades & Rings | 2025-11-03 | 1 Day | **3,987** | 1 (`SKMEGGPROD`) | **Section 3: Matched Pairs** | **INGESTED & ACTIVE** |
| **Combined PAN Pairs** | **Bilateral Matched Trade Logs** | **2025-10-14 $\rightarrow$ 2025-11-03** | **7 Days** | **6,700** | **2 Scrips** | **Section 3 (Alert Scrips)** | **INGESTED & ACTIVE** |

> **Important Note on Sample Workbook:** [`PVASF_Production_Full_Data.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/PVASF_Production_Full_Data.xlsx) is a legacy/demo multi-sheet template (`NOVAENERGY`, etc.) and is **not** ingested into the live database.

---

## 1.1. Master Classification Matrix: Raw Excel vs. What We Calculate

> **Quick Summary for Quick Reference:**
> * 🟢 **RAW FROM EXCEL:** Directly pulled from the provided Excel files without mathematical alteration (only cleaned/trimmed).
> * 🟡 **CALCULATED AT INGEST:** Computed during the Python ingestion script (`scripts/ingest_*.py`) and saved into `surveillance.db`.
> * 🟠 **CALCULATED ON THE FLY (BACKEND):** Computed dynamically in memory per API call (`pv_alert_surveillance.py`, `surveillance_service.py`).
> * 🔵 **CALCULATED ON THE FLY (FRONTEND):** Computed dynamically in browser JavaScript (`charts.tsx`, `alerts-table.tsx`).
> * 🔴 **SYNTHESIZED / MOCKED (MISSING IN EXCEL):** Not in Excel at all; generated via hash algorithms or mock fallbacks.

| Category / Domain | Field / Metric | Raw From Excel? | Where Processed? | How It Is Handled / Exact Formula |
| :--- | :--- | :---: | :--- | :--- |
| **Market Data** | Symbol, Trade Date, ISIN, Company Name | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `result_part1.xlsx` & `result_part2.xlsx`. |
| **Market Data** | Open, High, Low, Close, Prev Close | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `result_part1.xlsx` & `result_part2.xlsx`. |
| **Market Data** | Total Traded Qty (Volume), Upper/Lower Circuit Limits | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `result_part1.xlsx` & `result_part2.xlsx`. |
| **Market Data** | Delivery Quantity & Delivery % | 🔴 **NO** | Ingest (Omitted) | Column aliased in `ingest_market_eod.py` but omitted from insert; currently `NULL` for all rows. |
| **Market Data** | 180-Day Baseline Stats (`vol_mean`, `vol_std`, `peak_high`, `returns`) | 🟡 **NO** | **Calculated at Ingest** | `scripts/ingest_market_eod.py` computes rolling 180-day mean & std of daily volume and returns into `market_baseline_stats`. |
| **Market Data** | Moving Averages (`MA20`, `MA50` / `DMA20`, `DMA50`) | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | Computed dynamically in `surveillance_service.py` via `Close.rolling(20).mean()` and `rolling(50).mean()`. |
| **Market Data** | Empirical Price Band (5%, 10%, 20%) | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | `_assign_empirical_band()` derives the modal circuit band percentage from 180-day historical limits. |
| **Market Data** | Daily Band-Hit (`IsBandHit`) & New-High (`IsNewHigh`) Flags | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | `(High - PrevClose)/PrevClose >= 0.90 * Band` and `High > max(prior 180 sessions)` in `pv_alert_surveillance.py`. |
| **Surveillance Scoring** | **Parameter 1: Price Rise % & Score (0–20)** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | `((Close_t - Close_{t-15}) / Close_{t-15}) * 100`. Scored on stepped tiers (20% $\rightarrow$ 20pts, 15% $\rightarrow$ 15pts, etc.). |
| **Surveillance Scoring** | **Parameter 2: Price Z-Score & Score (0–20)** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | `(PriceRise - BaselineMean) / BaselineStd`. Scored on stepped tiers (Z $\ge$ 3 $\rightarrow$ 20pts, Z $\ge$ 2 $\rightarrow$ 15pts, etc.). |
| **Surveillance Scoring** | **Parameter 3: Volume Z-Score & Score (0–20)** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | `(15D_AvgVolume - BaselineMean) / BaselineStd`. Scored on stepped tiers (Z $\ge$ 3 $\rightarrow$ 20pts, etc.). |
| **Surveillance Scoring** | **Parameter 4: Circuit Band-Hit Days & Score (0–20)** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | Count of days in 15D window where `IsBandHit == True` ($\ge$ 5 days $\rightarrow$ 20pts, 3–4 days $\rightarrow$ 15pts, etc.). |
| **Surveillance Scoring** | **Parameter 5: New-High Days & Score (0–20)** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | Count of days in 15D window where `IsNewHigh == True` ($\ge$ 5 days $\rightarrow$ 20pts, 3–4 days $\rightarrow$ 15pts, etc.). |
| **Surveillance Scoring** | **Final Alert Score (0–100)** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | Sum of 5 parameter scores (`Score_P1 + Score_P2 + Score_P3 + Score_P4 + Score_P5`). |
| **Surveillance Scoring** | **Risk Level (`HIGH`/`MED`/`LOW`) & Status** | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | Score $\ge 60 \rightarrow$ `HIGH` / `CRITICAL ALERT`; Score $\ge 40 \rightarrow$ `MEDIUM` / `UNDER SURVEILLANCE`; else `LOW`. |
| **Client KYC** | Client PAN (`PAN_NO`) & Client Legal Name | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `client_data.xlsx`. |
| **Client KYC** | Demat Account Number & DP ID | 🔴 **NO** | **Purged (Empty Table)** | Exchange feed omitted depository data. Fake SHA-256 accounts and HDFC bank numbers were completely purged (table kept empty awaiting genuine NSDL/CDSL feed). |
| **Client KYC** | Entity Type (`INDIVIDUAL` vs `CORPORATE`) | 🟡 **NO** | **Calculated at Ingest** | Strictly mapped from 4th character of PAN (`P` $\rightarrow$ Individual, `C` $\rightarrow$ Corporate, `F` $\rightarrow$ LLP, `T` $\rightarrow$ Trust, `H` $\rightarrow$ HUF) and exchange `cat == 0` / `PROP*` pool flag. |
| **Client KYC** | Client Risk Grade | 🔴 **NO** | **Ingest Default** | Set to schema default `'STANDARD'`. Fake turnover-based tiers (`> 50 Cr -> HIGH`) have been purged. |
| **Client KYC** | Residential City, Bank Acc, Registration Date, Status | 🔴 **NO** | **Ingest (Cleaned)** | `residential_city` set to `NULL` (purged hardcoded `"MUMBAI"`). `registration_date` set to real first observed trade date (purged fake `"2023-01-15"`). Bank accounts purged. |
| **Participant Conduct** | Buy Volume, Sell Volume, Buy Value, Sell Value | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `client_data.xlsx`. |
| **Participant Conduct** | Gross Positive & Negative LTP Contribution Value | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `client_data.xlsx`. |
| **Participant Conduct** | Same-Broker Wash Trade Quantity | 🟡 **NO** | **Calculated at Ingest** | Estimated as `min(buy_quantity, sell_quantity)` inside `scripts/ingest_client_data.py`. |
| **Participant Conduct** | Buy Trade Count & Sell Trade Count | 🔴 **NO** | **Ingest (Default 0)** | Defaults to 0 when not provided by exchange feed; previously fabricated as `// 250` (now removed). |
| **Participant Conduct** | Net LTP Contribution & Volume Share % | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | `net_ltp = gross_pos_ltp - gross_neg_ltp`; `volume_share = (client_vol / total_scrip_vol) * 100`. |
| **Matched Trade Pairs** | Buyer PAN, Seller PAN, Scrip, Matched Qty, Value, Date | 🟢 **YES** | Raw $\rightarrow$ Ingest $\rightarrow$ DB | Read directly from `PAN_PAIR_GUJRAFFIA.xlsx` and `PAN_PAIR_SKMEGGPROD.xlsx`. |
| **Matched Trade Pairs** | Same-Broker Flag (`is_same_broker_wash`) | 🟡 **NO** | **Calculated at Ingest** | Derived as `buyer_member_id == seller_member_id` in `scripts/ingest_pan_pairs.py`. |
| **Matched Trade Pairs** | Algo/HFT Flag (`algo_execution_flag`) | 🔴 **NO** | **Ingest (Default 0)** | Defaults to `0` across all `6,700` rows because exchange `PAN_PAIR` extracts omit order-level algo flags (legacy name-keyword heuristic removed). |
| **Matched Trade Pairs** | Intraday Trade Log (`trade_id`, `trade_time`, `order_id`) | 🔴 **NO** | **Synthesized On-the-Fly (Backend)** | `trade_matches_repo.py` generates fake trade IDs `TM-{crc32}`, fixed time `10:30:00`, `price = val / qty`. |
| **Matched Trade Pairs** | Circular Trading Rings (A $\rightarrow$ B $\rightarrow$ C $\rightarrow$ A) | 🟠 **NO** | **Calculated On-the-Fly (Backend)** | Graph cycle detection (NetworkX / DFS) executed dynamically in `pv_alert_surveillance.py`. |
| **Shareholding & Corp** | Promoter %, Public %, DII %, FII % Breakdown | 🔴 **NO** | **Mock Fallback (Backend)** | **Zero files provided**. Backend falls back to mock 50% Promoter, 30% Public, 12% DII, 8% FII if DB empty. |
| **Shareholding & Corp** | Corporate Actions (Dividends, Splits, Bonus Multiplier) | 🔴 **NO** | **Mock Fallback (Backend)** | **Zero files provided**. Backend defaults dilution multiplier to `1.0`. |
| **UI Interactive** | Tooltip / HUD Display on Mouse Hover | 🔵 **NO** | **UI Display Only (Frontend)** | Instant lookup of already-computed data point in React memory (`charts.tsx`); **no calculation on hover**. |
| **UI Interactive** | Client-Side 20 DMA / 50 DMA Fallback | 🔵 **NO** | **Calculated On-the-Fly (Frontend)** | Local JavaScript 20-day / 50-day average slice in `charts.tsx` (only executed if backend `ma20`/`ma50` is null). |

---

## 2. Raw Excel Feeds: Exact Delivered Fields vs. Missing Fields

### 2.1. Files 1 & 2: `result_part1.xlsx` & `result_part2.xlsx` $\rightarrow$ `daily_market_eod`
Ingested by [`scripts/ingest_market_eod.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py).

| # | Spec Field Name | Spec Variable | Delivered Excel Column | Excel Data Type | DB Column (`daily_market_eod`) | DB Schema Type | Sample Value | Status & Notes |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Scrip Symbol | `symbol` | `SCRIP_SYMBOL` | `str` | `symbol` | `VARCHAR(20) NOT NULL` | `'20MICRONS'` | **RAW FROM EXCEL** (trimmed & uppercased) |
| 2 | Trade Date | `trade_date` | `TRADE_DATE` | `datetime` | `trade_date` | `DATE NOT NULL` | `2025-02-11` | **RAW FROM EXCEL** (formatted `YYYY-MM-DD`) |
| 3 | ISIN Code | `isin` | `ISIN` | `str` | `isin` | `VARCHAR(12) NOT NULL` | `'INE144J01027'` | **RAW FROM EXCEL** (`""` if blank) |
| 4 | Company Legal Name | `company_name` | `COMPANY_LEGAL_NAME` | `str` | `company_name` | `VARCHAR(200) NOT NULL` | `'20 MICRONS LTD'` | **RAW FROM EXCEL** (`""` if blank) |
| 5 | Day Open Price | `open_price` | `DAY_OPEN_PRICE` | Numeric `str` | `open_price` | `NUMERIC(15, 2) NOT NULL` | `176.44` | **RAW FROM EXCEL** |
| 6 | Day High Price | `day_high_price` | `DAY_HIGH_PRICE` | Numeric `str` | `day_high_price` | `NUMERIC(15, 2) NOT NULL` | `177.99` | **RAW FROM EXCEL** |
| 7 | Day Low Price | `day_low_price` | `DAY_LOW_PRICE` | Numeric `str` | `day_low_price` | `NUMERIC(15, 2) NOT NULL` | `167.41` | **RAW FROM EXCEL** |
| 8 | Close Price (VWAP) | `close_price` | `CLOSE_PRICE` | Numeric `str` | `close_price` | `NUMERIC(15, 2) NOT NULL` | `168.42` | **RAW FROM EXCEL** |
| 9 | Previous Close Price | `prev_close_price` | `PREVIOUS_CLOSE_PRICE` | Numeric `str` | `prev_close_price` | `NUMERIC(15, 2)` | `176.94` | **RAW FROM EXCEL** |
| 10 | Total Traded Quantity | `total_traded_quantity` | `TOTAL_TRADED_QUANTITY` | Numeric `str` | `total_traded_quantity` | `BIGINT NOT NULL` | `207691` | **RAW FROM EXCEL** |
| 11 | Total Traded Turnover | `total_traded_value` | `TOTAL_TRADED_TURNOVER` | Numeric `str` | `total_traded_value` | `NUMERIC(20, 2) NOT NULL` | `35454739.45` | **RAW FROM EXCEL** |
| 12 | Upper Circuit Limit | `upper_circuit_limit` | `UPPER_CIRCUIT_LIMIT` | Numeric `str` | `upper_circuit_limit` | `NUMERIC(15, 2) NOT NULL` | `212.32` | **RAW FROM EXCEL** |
| 13 | Lower Circuit Limit | `lower_circuit_limit` | `LOWER_CIRCUIT_LIMIT` | Numeric `str` | `lower_circuit_limit` | `NUMERIC(15, 2)` | `141.55` | **RAW FROM EXCEL** |
| 14 | 52-Week High Price | `week_52_high_price` | `WEEK_52_HIGH_PRICE` | Numeric `str` | `week_52_high_price` | `NUMERIC(15, 2)` | `348.00` | **RAW FROM EXCEL** |
| 15 | 52-Week Low Price | `week_52_low_price` | `WEEK_52_LOW_PRICE` | Numeric `str` | `week_52_low_price` | `NUMERIC(15, 2)` | `132.00` | **RAW FROM EXCEL** |
| 16 | Delivery Quantity | `delivery_quantity` | *(Not in files)* | — | `delivery_quantity` | `BIGINT` | `NULL` (`0/333,974` populated) | **MISSING IN EXCEL & OMITTED IN INGEST**: Defined in [`ingest_market_eod.py#L88-L91`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L88-L91) `COLUMN_ALIASES`, but excluded from `numeric_cols` and `eod_cols` (`L294-L301`). UI `delivery_pct` is always `null`. |

---

### 2.2. File 3: `client_data.xlsx` $\rightarrow$ `participant_daily_trades`
Ingested by [`scripts/ingest_client_data.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py).

| # | Spec Field Name | Spec Variable | Delivered Excel Column | Excel Data Type | DB Column (`participant_daily_trades`) | DB Schema Type | Sample Value | Status & Notes |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Scrip Symbol | `symbol` | `symbol` | `str` | `symbol` | `VARCHAR(20) NOT NULL` | `'GUJRAFFIA'` | **RAW FROM EXCEL** |
| 2 | Trade Date | `trade_date` | `trade_date` | `datetime` | `trade_date` | `DATE NOT NULL` | `2025-10-14` | **RAW FROM EXCEL** |
| 3 | Client PAN | `client_pan` | `client_pan` | `str` | `client_pan` | `VARCHAR(10) NOT NULL` | `'ACIPP5434B'` | **RAW FROM EXCEL** (`2` null-PAN `cat=0` rows mapped to omnibus pool `'PROP90187P'`) |
| 4 | Client Legal Name | `client_legal_name` | `client_legal_name` | `str` | `client_legal_name` | `VARCHAR(250)` | `'KUNAL SIDDHARTH POTHIWALA'` | **RAW FROM EXCEL** |
| 5 | Trading Member ID | `trading_member_id` | `trading_member_id` | `int64` | `trading_member_id` | `VARCHAR(20)` | `10548` | **RAW FROM EXCEL** (cast `int -> str`) |
| 6 | Client Category | `client_category` | `client_category` | `int64` | `client_category` | `VARCHAR(30)` | `1`, `3`, `4`, `11`, `15` | **RAW FROM EXCEL** (UCC numeric code; see Section 6 decoder) |
| 7 | Buy Quantity | `buy_quantity` | `BUY_QUANTITY` | `int64` | `buy_quantity` | `BIGINT NOT NULL` | `160` | **RAW FROM EXCEL** |
| 8 | Sell Quantity | `sell_quantity` | `SELL_QUANTITY` | `int64` | `sell_quantity` | `BIGINT NOT NULL` | `160` | **RAW FROM EXCEL** |
| 9 | Buy Turnover Value | `buy_turnover_value` | `BUY_TURNOVER_VALUE` | `float64` | `buy_turnover_value` | `NUMERIC(20, 2) NOT NULL` | `5969.60` | **RAW FROM EXCEL** |
| 10 | Sell Turnover Value | `sell_turnover_value` | `SELL_TURNOVER_VALUE` | `float64` | `sell_turnover_value` | `NUMERIC(20, 2) NOT NULL` | `6061.30` | **RAW FROM EXCEL** |
| 11 | Aggressor Buy Quantity | `aggressor_buy_quantity` | `AGGRESSOR_BUY_QUANTITY` | `int64` | `aggressor_buy_quantity` | `BIGINT` | `0`, `28500` | **RAW FROM EXCEL** |
| 12 | *Aggressor Sell Quantity* | *(Bonus field)* | `AGGRESSOR_SELL_QUANTITY` | `int64` | *(No DB column — dropped)* | — | `110` | **DROPPED AT INGEST**: Read & defaulted in `ingest_client_data.py#L149`, never stored in `participant_daily_trades`. |
| 13 | Gross Positive LTP Value | `gross_positive_ltp_value` | `GROSS_POSITIVE_LTP_VALUE` | `float64` | `gross_positive_ltp_value` | `NUMERIC(20, 2) NOT NULL` | `31.40` | **RAW FROM EXCEL** |
| 14 | Gross Negative LTP Value | `gross_negative_ltp_value` | `GROSS_NEGATIVE_LTP_VALUE` | `float64` | `gross_negative_ltp_value` | `NUMERIC(20, 2) NOT NULL` | `32.25` | **RAW FROM EXCEL** |
| 15 | Same-Broker Wash Qty | `same_broker_wash_quantity` | *(Not in file)* | — | `same_broker_wash_quantity` | `BIGINT` | `160` (`23,650` rows `> 0`) | **CALCULATED AT INGEST** (see Section 3.2) |
| 16 | Buy Trade Count | `buy_trade_count` | *(Not in file)* | — | `buy_trade_count` | `BIGINT` | `0` (`0` nonzero rows) | **DEFAULT 0 (OMITTED IN EXCEL)** (see Section 3.2) |
| 17 | Sell Trade Count | `sell_trade_count` | *(Not in file)* | — | `sell_trade_count` | `BIGINT` | `0` (`0` nonzero rows) | **DEFAULT 0 (OMITTED IN EXCEL)** (see Section 3.2) |

#### Scrip Coverage in `client_data.xlsx`
| Scrip Symbol | Total Trade Records | Unique Client PANs | Trading Days Present | Date Span | Observation Window Completeness |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`TDPOWERSYS`** | **55,893** | **55,892** | **14 Days** | Oct 14, 2025 $\rightarrow$ Nov 03, 2025 | **Complete** (~15-day statutory observation window) |
| **`GUJRAFFIA`** | **1,235** | **1,235** | **6 Days** | Oct 14, 2025 $\rightarrow$ Oct 21, 2025 | **Partial** (6 sessions) |
| **`SKMEGGPROD`** | **1,770** | **1,770** | **1 Day** | Nov 03, 2025 | **Single Session Snapshot** (Peak trigger day) |

---

### 2.3. Files 4 & 5: `PAN_PAIR_GUJRAFFIA.xlsx` & `PAN_PAIR_SKMEGGPROD.xlsx` $\rightarrow$ `counterparty_trade_pairs`
Ingested by [`scripts/ingest_pan_pairs.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_pan_pairs.py).

| # | Spec Field Name | Spec Variable | Delivered Excel Column | Excel Data Type | DB Column (`counterparty_trade_pairs`) | DB Schema Type | Sample Value | Status & Notes |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Scrip Symbol | `symbol` | `SYMBOL` | `str` | `symbol` | `VARCHAR(20) NOT NULL` | `'GUJRAFFIA'` | **RAW FROM EXCEL** |
| 2 | Trade Date | `trade_date` | `TRADE_DATE` | `datetime` | `trade_date` | `DATE NOT NULL` | `2025-10-21` | **RAW FROM EXCEL** |
| 3 | Buyer PAN | `buyer_pan` | `BUYER_PAN` | `str` | `buyer_pan` | `VARCHAR(10) NOT NULL` | `'BITPP7966C'` | **RAW FROM EXCEL** |
| 4 | Buyer Legal Name | `buyer_legal_name` | `BUYER_NAME` | `str` | `buyer_legal_name` | `VARCHAR(250)` | `'RAMANJANEYULU PUTTA'` | **RAW FROM EXCEL** |
| 5 | Buyer Broker ID | `buyer_tm_id` | `BUYER_BROKER_ID` | `int64` | `buyer_tm_id` | `VARCHAR(20)` | `90187` | **RAW FROM EXCEL** |
| 6 | Seller PAN | `seller_pan` | `SELLER_PAN` | `str` | `seller_pan` | `VARCHAR(10) NOT NULL` | `'AACPP2588E'` | **RAW FROM EXCEL** |
| 7 | Seller Legal Name | `seller_legal_name` | `SELLER_NAME` | `str` | `seller_legal_name` | `VARCHAR(250)` | `'NANALAL PARSHOTTAM PARIKH'` | **RAW FROM EXCEL** |
| 8 | Seller Broker ID | `seller_tm_id` | `SELLER_BROKER_ID` | `int64` | `seller_tm_id` | `VARCHAR(20)` | `6378` | **RAW FROM EXCEL** |
| 9 | Matched Quantity | `matched_quantity` | `MATCHED_QUANTITY` | `int64` | `matched_quantity` | `BIGINT NOT NULL` | `242` | **RAW FROM EXCEL** |
| 10 | Matched Turnover Value | `matched_turnover_value` | `MATCHED_TURNOVER_VALUE` | `float64` | `matched_turnover_value` | `NUMERIC(20, 2) NOT NULL` | `18846.96` | **RAW FROM EXCEL** |
| 11 | Pairwise LTP Push (Logic 1) | `pairwise_ltp_push_value` | `LTP_PUSH_VALUE_LOGIC_1` | `float64` | `pairwise_ltp_push_value` | `NUMERIC(15, 2) DEFAULT 0.0` | `97163.00` | **RAW FROM EXCEL (STORED ONLY)**: Ignored by runtime engine & UI. |
| 12 | Pairwise LTP Push (Logic 2) | `pairwise_ltp_push_value_logic_2` | `LTP_PUSH_VALUE_LOGIC_2` | `int64`/`float64` | `pairwise_ltp_push_value_logic_2` | `NUMERIC(15, 2) DEFAULT 0.0` | `0` | **RAW FROM EXCEL (STORED ONLY)**: Ignored by runtime engine & UI. |
| 13 | Reverse Matched Quantity | `reverse_matched_quantity` | `REVERSE_MATCHED_QUANTITY` | `int64` | `reverse_matched_quantity` | `BIGINT DEFAULT 0` | `0` | **RAW FROM EXCEL** (Note: runtime RTR % recomputes reverse flow dynamically from directed pairs rather than trusting this column). |
| 14 | Same-Broker Wash Flag | `is_same_broker_wash` | *(Not in file)* | — | `is_same_broker_wash` | `BOOLEAN NOT NULL` | `1` / `0` | **CALCULATED AT INGEST** (see Section 3.3) |
| 15 | Algo Execution Flag | `algo_execution_flag` | *(Not in file)* | — | `algo_execution_flag` | `SMALLINT DEFAULT 0` | `0` (`0` nonzero rows) | **DEFAULT 0 (OMITTED IN EXCEL)** (see Section 3.3) |

---

## 3. Master Audit: Calculations & Synthesis During Ingestion (ETL Time)

Everything in this section is **not delivered in raw Excel files** — it is computed, defaulted, or synthetically generated by `scripts/ingest_*.py` when loading `surveillance.db`.

### 3.1. `scripts/ingest_market_eod.py` (EOD Ingestion & Baseline Pre-Computation)

| Output Field / Table | Target Table | Exact Formula / Logic in Code | Code Location | Audit Impact & Production Note |
| :--- | :--- | :--- | :--- | :--- |
| `base_price_180d` | `daily_market_eod`, `market_baseline_stats` | `groupby("symbol")["close_price"].shift(180)` with fallback to earliest session `.transform("first")`, rounded to 2 decimals. | [`ingest_market_eod.py#L243-L246`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L243-L246) | **Unused at runtime!** `SurveillanceEngine` recomputes `close_t180` dynamically from raw rows instead of reading this column. |
| `baseline_volume_mean` | `daily_market_eod`, `market_baseline_stats` | `groupby("symbol")["total_traded_quantity"].rolling(180, min_periods=1).mean()`, rounded to 2 decimals. | [`ingest_market_eod.py#L251`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L251) | **Unused at runtime!** Runtime uses rolling **15-day average** volume mean (`vol_roll.mean()`), whereas ingest stores rolling **daily** volume mean. |
| `baseline_volume_std` | `daily_market_eod`, `market_baseline_stats` | `groupby("symbol")["total_traded_quantity"].rolling(180, min_periods=2).std()`, filled `0.0`, rounded to 2 decimals. | [`ingest_market_eod.py#L253`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L253) | **Unused at runtime!** Same 15D-mean vs daily distinction. |
| `return_mean_180d` | `market_baseline_stats` | `daily_return = close_price.pct_change()`, then `rolling(180, min_periods=1).mean()`, filled `0.0`, rounded to 6 decimals. | [`ingest_market_eod.py#L239,L257`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L239) | **Unused at runtime!** |
| `return_std_180d` | `market_baseline_stats` | `daily_return.rolling(180, min_periods=2).std()`, filled `0.02`, rounded to 6 decimals. | [`ingest_market_eod.py#L258`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L258) | **Unused at runtime!** |
| `peak_high_180d` | `market_baseline_stats` | `groupby("symbol")["day_high_price"].rolling(180, min_periods=1).max()`, rounded to 2 decimals. | [`ingest_market_eod.py#L262`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L262) | **Unused at runtime!** |
| `trading_session_calendar` rows | `trading_session_calendar` | `INSERT OR IGNORE ... VALUES (trade_date, 1, NULL, 0)` for every distinct `trade_date` ingested. | [`ingest_market_eod.py#L357-L363`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L357-L363) | Automatically marks ingested dates as open trading days. |
| Missing-column fallbacks | `daily_market_eod` | If absent/NaN: `isin -> ""`; `company_name -> ""`; `open/high/low/prev_close -> close_price`; `total_traded_value -> qty * close`; `upper_circuit_limit -> 0.0`; `lower_circuit_limit -> 0.0`. | [`ingest_market_eod.py#L153-L206`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_market_eod.py#L153-L206) | Never fabricates synthetic `INE...` ISINs, `{symbol} Ltd` names, or `±20%` circuit bands. |

### 3.2. `scripts/ingest_client_data.py` (Participant & Derived KYC Registry)
> **Note:** `client_identity_master` (`58,897` unique PANs) is derived solely from genuine `client_data.xlsx` + `PAN_PAIR_*.xlsx` participants with zero synthetic seed rows; `client_demat_accounts` has **0 rows** (all synthetic depository/bank placeholders purged awaiting official NSDL/CDSL feeds).

| Output Field | Target Table | Exact Formula / Logic in Code | Code Location | Audit Impact |
| :--- | :--- | :--- | :--- | :--- |
| `same_broker_wash_quantity` | `participant_daily_trades` | `min(BUY_QUANTITY, SELL_QUANTITY)` if both `> 0`, else `0`. | [`ingest_client_data.py#L168-L172`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py#L168-L172) | **Derived intraday estimate** from exchange daily summary; not order-matched intraday wash pairs. |
| `buy_trade_count`, `sell_trade_count` | `participant_daily_trades` | Populated if provided in source feed; else defaults to `0` across all `58,898` rows. | [`ingest_client_data.py#L173-L184`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py#L173-L184) | **Fixed:** Zero placeholder trade counts when omitted by exchange extract. |
| Omnibus `client_pan` & `client_legal_name` | `participant_daily_trades`, `client_identity_master` | If `client_pan` is null/empty: `"PROP" + TM_ID.zfill(5) + "P"`, `"PROPRIETARY TRADING POOL - TM {TM_ID}"`. | [`ingest_client_data.py#L131-L135`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py#L131-L135) | Represents `1` genuine null-PAN proprietary pool identity (`PROP90187P`, `client_category = 0`, `2` trade rows). |
| `entity_type` | `client_identity_master` | `classify_entity(pan, name, cat)`: returns `PROPRIETARY` for `cat == "0"` / `PROP*` pool, otherwise maps strictly from statutory PAN 4th character (`P -> INDIVIDUAL`, `C -> CORPORATE`, `H -> HUF`, `F -> PARTNERSHIP_LLP`, `T -> TRUST`, `A -> AOP`, `B -> BOI`, `G -> GOVERNMENT`, `J -> ARTIFICIAL_JURIDICAL`, `L -> LOCAL_AUTHORITY`). | [`ingest_client_data.py#L38-L63`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py#L38-L63) | **Cleaned:** Purged misleading name-substring heuristics (`POOL`/`CAPITAL`/`SECURITIES`/`RESEARCH`). |
| `risk_profile_grade` | `client_identity_master` | Defaulted to `'STANDARD'` across all `58,897` rows. | [`ingest_client_data.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py) | **Cleaned:** Awaiting genuine compliance risk grades. |
| `residential_city`, `registration_date` | `client_identity_master` | `residential_city = NULL` (`0` populated); `registration_date` set to first observed trade date (`2025-10-14` .. `2025-11-03`). | [`ingest_client_data.py#L180-L195`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py#L180-L195) | **Cleaned:** City left `NULL` and fake dates purged until official UCC master arrives. |
| `depository_id`, `beneficiary_acc_no`, etc. | `client_demat_accounts` | **Purged (`0` rows).** Legacy SHA-256 accounts and fake bank placeholders removed. | [`ingest_client_data.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_client_data.py) | **Cleaned:** Table kept empty awaiting real NSDL/CDSL depository records. |

### 3.3. `scripts/ingest_pan_pairs.py` (Matched Pairs Ingestion)

| Output Field | Target Table | Exact Formula / Logic in Code | Code Location | Audit Impact |
| :--- | :--- | :--- | :--- | :--- |
| `is_same_broker_wash` | `counterparty_trade_pairs` | `1 if str(BUYER_BROKER_ID) == str(SELLER_BROKER_ID) else 0`. | [`ingest_pan_pairs.py#L143`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_pan_pairs.py#L143) | Derived deterministically from broker IDs. |
| `algo_execution_flag` | `counterparty_trade_pairs` | Set to `0` (`0 / 6,700` flagged `1`). | [`ingest_pan_pairs.py#L144-L145`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_pan_pairs.py#L144-L145) | **Cleaned:** Raw `PAN_PAIR_*.xlsx` files omit order-level algo flags; legacy keyword heuristic removed. |
| Missing counterparty KYC rows | `client_identity_master` | Missing buyer/seller PANs derive `entity_type` from PAN 4th character (or `PROPRIETARY` for `PROP*`), with `("ACTIVE", NULL, min_trade_date, "STANDARD")`. | [`ingest_pan_pairs.py#L98-L120`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/scripts/ingest_pan_pairs.py#L98-L120) | Prevents FK failures without hardcoded city, date, or `"INDIVIDUAL"` assumptions. |

---

## 4. Master Audit: Backend Runtime ("On-the-Fly") Calculations

Everything in this section is calculated **dynamically in Python memory or SQL at runtime** (either on server boot/cache warm or per API request).

### 4.1. Data Loading & Pre-Processing (`surveillance_service.py` & `pv_alert_surveillance.py`)

| Computed / Transformed Field | Method & File | Exact Logic / Formula | When It Runs |
| :--- | :--- | :--- | :--- |
| Full EOD, Trades & Pairs Cache | [`EODSurveillanceService.__init__`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L55-L86) | Reads **entire** `daily_market_eod` (`333,974` rows), `participant_daily_trades` (`58,898` rows), and `counterparty_trade_pairs` (`6,700` rows) via `pd.read_sql`, then pre-warms top 10 dates in a daemon thread. | Server startup + cache miss |
| `Band` (Daily Price Band %) | [`_assign_empirical_band`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L193-L200) | `(UpperCircuitLimit - PrevClose) / PrevClose` where `PrevClose > 0` and `UpperCircuitLimit > 0` (else `NaN`). | On EOD load |
| Cleaned OHLCV bounds | [`clean_historical_data`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L66-L88) | Drops NaN `Ticker/Date/Close/Volume`, fills `Open/High/Low` with `Close`, deduplicates `(Ticker, Date)`, filters `Close > 0` & `Volume >= 0`. | On EOD load / CSV upload |
| `LTPContribution` | [`_load_db_trades`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L310-L315) | `PosContVal - NegContVal` (`gross_positive_ltp_value - gross_negative_ltp_value`). Also sets `CounterpartyPAN = "UNKNOWN"`. | On trades load |
| Resolved Observation Date | [`_resolve_observation_date`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L438-L457) | Clamps `as_of_date` to `[avail[-1], avail[0]]` or snaps backward to nearest open date in `get_available_trading_dates()` (filtered via `MarketCalendarService` & [`market_calendar.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/data/market_calendar.json)). | Every summary / detail / participant call |
| `dilution_multiplier` | [`_get_dilution_multiplier`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L240-L283) | Queries `price_dilution_factors` for active `valid_from_date <= cutoff <= valid_thru_date` (defaults to `1.0` — table currently has `0` rows). | Summary & detail calls |

### 4.2. Core 5 Surveillance Metrics & Scoring (`SurveillanceEngine` in `pv_alert_surveillance.py`)

Calculated inside [`calculate_core_metrics`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L395-L551) and [`compute_daily_event_flags`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L334-L393):

| Metric / Field | Formula / Logic Executed On the Fly | Code Location |
| :--- | :--- | :--- |
| **`effective_lookback`** | `min(180, max(5, len(df) - recent - 1))` (where `recent = window_days`, default `15`). | [`L424`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L424) |
| **`band_percent` fallback** | If `Band` column has `< recent` valid rows: computes `0.99` quantile of `(High - prev_Close) / prev_Close` and buckets into `0.02`, `0.05`, `0.10`, or `0.20` (`default_band_percent = 0.20`). | [`L348-L389`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L348-L389) |
| **`is_band_hit` (per day)** | `((High - prev_Close) / prev_Close) >= 0.90 * daily_band` (uses empirical `Band` when available, else fallback `band_percent`). | [`L382-L389`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L382-L389) |
| **`is_new_high` (per day)** | `High > High.shift(1).rolling(effective_lookback, min_periods=min(15, effective_lookback)).max()`. | [`L391-L392`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L391-L392) |
| **`price_rise_pct`** | `((max(High[-recent:]) - safe_close_t180) / safe_close_t180) * 100`, where `safe_close_t180 = max(Close[max(0, len - 181)] * dilution_mult, 1e-4)`. | [`L439-L443`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L439-L443) |
| **`price_z`, `price_mean`, `price_std`** | Computes `price_roll = (Close.pct_change() * 100).rolling(recent).mean()`. Compares `latest = price_roll[-1]` against prior `effective_lookback` values (`mu`, `sigma`): `z = (latest - mu) / sigma` (`0.0` if `sigma < 1e-6`). | [`L447-L468, L487-L490`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L447-L490) |
| **`volume_z`, `volume_mean`, `volume_std`** | Computes `vol_roll = Volume.rolling(recent).mean()`. Compares `latest = vol_roll[-1]` against prior `effective_lookback` values (`mu`, `sigma`): `z = (latest - mu) / sigma`. | [`L451-L468, L497-L500`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L451-L500) |
| **`price_mod_z`, `volume_mod_z`** | Robust MAD Z-score: `0.6745 * (latest - median(background)) / MAD(background)`. | [`L471-L483, L489, L499`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L471-L499) |
| **`{price,volume}_threshold_{95,99,999}`** | `mean + k * std` where `k ∈ {1.645, 2.33, 3.09}`. | [`L491-L493, L501-L503`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L491-L503) |
| **`band_hit_days`, `new_high_days`** | Sum of `is_band_hit[-recent:]` and `is_new_high[-recent:]`. | [`L507, L512`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L507) |
| **5 Component Tier Scores (`0–5`)** | `score_price_rise` (`<15 -> 0`, `<=75 -> 1`, `<=150 -> 3`, `>150 -> 5`); `score_zscore` (`>=3.09 -> 5`, `>=2.33 -> 3`, `>=1.645 -> 1`); `score_band_persistence` (`>=10 -> 5`, `>=6 -> 3`, `>=3 -> 1`); `score_new_high` (`>=10 -> 5`, `>=5 -> 3`, `>=1 -> 1`). | [`L249-L332`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L249-L332) |
| **`final_score`** | `round(sum((weight[k] * score[k]) / 5.0 for k in 5 metrics), 2)`. | [`L518-L524`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L518-L524) |

### 4.3. Summary, Detail & View-Model Calculations (`EODSurveillanceService` & `routers/surveillance.py`)

| Endpoint / Method | Computed Field | Exact Runtime Calculation | Code Location |
| :--- | :--- | :--- | :--- |
| `get_scrips_summary` | `risk`, `status` | `score >= threshold` $\rightarrow$ `"High"/"Open"`; `>= max(10, round(threshold * 0.6))` $\rightarrow$ `"Medium"/"Under review"`; else `"Low"/"Normal"`. | [`surveillance_service.py#L478-L485`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L478-L485) |
| `get_scrips_summary` & `get_scrip_detail` | `price_change_pct`, `summary.start_price` | Close-to-close `%` change from `Close[max(0, len - 181)] * dilution_mult` to `Close[-1]`. | [`surveillance_service.py#L530-L534, L675-L678`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L530-L534) |
| `get_scrips_summary` | `data_quality` flags | Appends `CONSOLIDATED_FEED_MISSING` / `{NSE,BSE}_FEED_MISSING` if scrip's latest `DateStr != resolved_date`. | [`surveillance_service.py#L551-L561`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L551-L561) |
| `get_scrip_detail` | `history[].ma20`, `ma50` | `Close.rolling(20).mean().round(2)` and `Close.rolling(50).mean().round(2)` (over last 181 rows). | [`surveillance_service.py#L640-L641`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L640-L641) |
| `get_scrip_detail` | `history[].delivery_pct` | `round((DeliveryQuantity / Volume) * 100, 1)` (always `None` today because `delivery_quantity` is `NULL`). | [`surveillance_service.py#L652-L654`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L652-L654) |
| `get_scrip_detail` | `score_breakdown[].contribution` | `round((score / 5.0) * weight, 3)`. | [`surveillance_service.py#L694-L700`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L694-L700) |
| `get_scrip_detail` | `summary.avg_15d_volume` | `int(df_t["Volume"].tail(eff_window).mean())`. | [`surveillance_service.py#L706`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L706) |
| `get_scrips` (router) | Filtering, sorting, `X-Total-Count`, pagination | Filters `search` substring, sorts in Python, counts total, slices `[start:start+page_size]`. | [`routers/surveillance.py#L77-L95`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L77-L95) |

### 4.4. Participant Conduct, Graph Cycles & Realized PnL (`analyze_participants` & `get_scrip_participants`)

| Computed Field / Section | Exact Runtime Calculation | Code Location |
| :--- | :--- | :--- |
| `scrip_15d_price_change` | `max(abs(Close[-1] - Close[-(eff_window + 1)]), 1e-4)` (fallback to `Close[0]` or `1.0`). | [`surveillance_service.py#L921-L927`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L921-L927) |
| `total_market_pos_ltp`, `total_market_neg_ltp` | Sum of `PosContVal` / `NegContVal` across all window participant trades (fallback to `scrip_15d_price_change`). | [`surveillance_service.py#L953-L969`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L953-L969) |
| `ltp_contributors`, `pos_ltp_contributors`, `neg_ltp_contributors` | Groups valid PANs; classifies `"POSITIVE"` (`> 0.001`) / `"NEGATIVE"` (`< -0.001`) / `"NEUTRAL"`. Computes `contribution = (val / tot_pos_or_neg_ltp) * 100` and `scrip_movement_contribution_pct = (val / scrip_15d_price_change) * 100` (if `> 0.05`). | [`pv_alert_surveillance.py#L606-L655`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L606-L655), [`surveillance_service.py#L1015-L1053`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L1015-L1053) |
| `volume_share` (Top 5) | `PANVolume = BuyVolume + SellVolume`. `SharePercent = clip((PANVolume / (2 * total_exchange_vol)) * 100, 0, 100)` (`2 *` because each exchange share trade has 1 buyer + 1 seller leg). | [`pv_alert_surveillance.py#L661-L667`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L661-L667) |
| `counterparty_pairs` (Top 5) | Aggregates directed pair volumes `(A->B) + (B->A)` into undirected `(p1 <-> p2)`. `SharePercent = min(100, round((vol / max(total_exchange_vol, max_pair_vol, 1)) * 100, 2))`. | [`pv_alert_surveillance.py#L670-L713`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L670-L713) |
| `reversal_pairs` (RTR %, Top 10) | For pairs with bidirectional flow (`V_AB > 0` & `V_BA > 0`): `ReversedVolume = min(V_AB, V_BA)`, `GrossVolume = V_AB + V_BA`, `ReversalRatio = (2 * ReversedVolume / GrossVolume) * 100`. | [`pv_alert_surveillance.py#L715-L748`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L715-L748) |
| `circular_loops` (Lengths 3–5, Top 10) | Graph DFS (max 300 top-volume edges, max 500 steps/node, max 25 loops) finding directed cycles `A->B->C->A`. Computes `RotatedVolume = min(edge_vols)`, `GrossVolume = sum(edge_vols)`, `EfficiencyPercent = (RotatedVolume / GrossVolume) * 100`. | [`pv_alert_surveillance.py#L750-L816`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L750-L816) |
| `profit_makers` (Realized PnL, Top 5) | Closed-trade only (`BuyVol > 0` and `SellVol > 0`): `NetPnL = min(BuyVol, SellVol) * ((SellVal / SellVol) - (BuyVal / BuyVol))`, filtered to `NetPnL > 0`. | [`pv_alert_surveillance.py#L824-L863`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L824-L863) |
| Legal Name Enrichment (`pan_names`) | Batch SQL lookup on `ClientIdentityMaster` for all PANs in top LTP, volume, reversal, and loop results. | [`surveillance_service.py#L972-L1007`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L972-L1007) |

### 4.5. Shareholding, Client 360, Trade Matches & Excel Export

| Module & Location | Computed / Synthesized Field | Exact Runtime Calculation |
| :--- | :--- | :--- |
| **Shareholding Stats** [`surveillance_service.py#L713-L859`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L713-L859) | `avg_trading_pans_15d`, `avg_trading_pans_180d` | Live SQL `AVG(COUNT(DISTINCT client_pan))` per `trade_date` from `participant_daily_trades` across latest `eff_win` sessions vs `[eff_win:180]` prior sessions. |
| **Shareholding Breakdown** [`surveillance_service.py#L1140-L1241`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L1140-L1241) | `promoter_pct`, `public_pct`, `pledged_pct`, `is_substantial`, `_select_prior_quarter` | Sums multiple category rows per quarter; falls back `public_pct = 100 - promoter_pct`; `pledged_pct = pledged_shares_count / max(1, shares_held) * 100`; `is_substantial = holding_pct >= 5.0`; picks prior quarter closest to `cutoff - 180 calendar days`. |
| **Client 360 Service** [`client_service.py#L23-L66`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/client_service.py#L23-L66) | `clnt_id`, `client_code`, `tm_id`, `status` | Maps `clnt_id = pan` and `client_code = pan` (legacy `CLI-`/`CL-` prefixes removed); queries `ParticipantDailyTrade` for first non-null `trading_member_id`; formats `"Active"` vs `"Active (POA)"`. |
| **Trade Matches Repo** [`trade_matches_repo.py#L22-L195`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L22-L195) | `trade_price`, `buyer/seller_client_token`, `series`, `session_type`, `segment_code`, `exchange`, `wash_pct`, `algo_pct`, `dma_count`, `spoof_ratio` | `trade_price = round(val / qty, 2)`; `_pan_token = crc32(pan) % 1_000_000`; parses real digits from `buyer/seller_tm_id` (removed `101/102` fallback); computes true daily `wash_pct = (wash_count / total_count) * 100` (removed hardcoded `100.0`); sets `spoof_ratio = 0.0`, `dma_count = 0`. |
| **Excel Exporter** [`excel_exporter.py#L309-L833`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L309-L833) | Excel formulas, `total_shares`, `public_shares`, narrative summary | Embeds live formulas (`=D{r}*(E{r}*20)`, `=SUM(...)`, `=AVERAGE(...)`); reconstructs `total_shares = int(promoter_shares / (p_pct / 100))` and `public_shares = total_shares - promoter_shares` when only promoter count is returned. |

---

## 5. Master Audit: Frontend UI ("On-the-Fly") Calculations & Fallbacks

| Frontend File | Computed Value / Fallback | Exact Logic in Client Code | Why It Exists / Audit Note |
| :--- | :--- | :--- | :--- |
| [`alerts-table.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx#L105-L310) | Tier counts, risk cutoffs, trigger pill filters, sorting, CSV export | Client-side filters across all 2,148 scrips (`price_rise_pct >= 15`, `price_z >= 1.645`, `volume_z >= 1.645`, `band_hit_days >= 3`, `new_high_days >= 1`, alphabet buckets); computes `mediumThreshold = max(10, round(effThreshold * 0.6))`. | Note: [`fetchWatchlist()`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L368-L379) requests `/scrips` (all 2,148 rows) rather than `/watchlist`. |
| [`app-shell.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/layout/app-shell.tsx#L85-L130) | Notification alert items & priorities | Flags alerts where `risk === "High"`, `risk === "Medium"`, `watchlist`, or `Math.abs(price_z) >= 1.645 || Math.abs(volume_z) >= 1.645`; sorts unread first then priority. | Runs on mount and polls every 5 minutes. |
| [`charts.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L44-L1315) | `CombinedMarketChart`, `SurveillanceStatisticalDeck`, `AnomalyEventMatrixChart`, `ParameterRadarChart` | Computes timeframe `priceChangePct`, dynamic `priceMin/priceMax/volMax`; provides client fallbacks for `dma20/dma50`, `computeMA`, `dailyReturns`, `rolling15Returns`, `rolling15Vol`, `surgeRatio` (`vol / ma15 >= 1.5`), `abnormalMoveDays`, `criticalMoveDays`, `volSpikeDays`, `latest15MeanReturn`, `latest15Vol`, and 0–5 tier scoring. | Uses backend `price_mean`/`price_std`/`volume_mean`/`volume_std` and `ma20`/`ma50` as primary when present, falling back to local JS calculations if absent. |
| [`shareholders-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shareholders-tab.tsx#L22-L87) | `*_diff`, `*_pct_diff`, `total_shares_approx`, `public_shares_t/180`, `public_pct_t/180` | Computes Day $T$ vs $T-180$ deltas (`unique_pans_diff`, `avg_pans_diff`, `promoter_pct_diff`, `top1_pct_diff`); reconstructs `total_shares_approx = Math.round(promoter_shares / (promoter_pct / 100))` and `public_shares = total - promoter_shares`. | Approximated because backend breakdown returns promoter & top-1% shares, not total issued shares directly. |
| [`participants-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/participants-tab.tsx#L38-L55,L523-L528) | `macroLabel` (`Cr` / `L`), fallback `posList`/`negList` | Formats `>= 1 Cr` / `>= 1 L` badges for Realized PnL; filters `ltp_contributors` if `pos_ltp_contributors` / `neg_ltp_contributors` omitted. | Pure UI display formatting + legacy fallback. |
| [`investigation-workspace.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx#L230-L276) | `historyGap`, `activeWeights` | Scans `detail.history` for calendar gaps `> 15` days; maps `score_breakdown` into `activeWeights`. | Data quality warning banner. |
| [`surveillance-dossier-pdf.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L32-L98,L300-L336,L829-L830) | `COMPANY_NAMES` lookup, 0–5 scores, `w*` contributions, `total_shares` | Contains `11`-scrip reference lookup table (`TCS`, `RELIANCE`, etc.; removed `NOVAENERGY`/`ALPHATECH`/`ZENITHBIO`/`ORBITCEM` mocks and `Ltd` suffix synthesis); reflects `_exchange` prop cleanly instead of `"NSE & BSE"`. | Print/PDF view-model formatting. |

---

## 6. Master Decoder Key: `Decl_Clnt_Catg_Type` (Client Category)

The `client_category` column in [`client_data.xlsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/client_data.xlsx) contains numeric codes conforming to the official regulatory Unique Client Code (UCC) specification for **`Decl_Clnt_Catg_Type`**:

### 6.1. Standard Exchange Categories (Codes 1 – 18)

| Code | Official UCC Category Name | Regulatory Definition | Records in `client_data.xlsx` | Share of Feed | Surveillance & Enforcement Role |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **`1`** | **Individuals** | Indian resident individual (Retail / HNI) | **56,716** | **96.30%** | Retail market participants; checks for mule accounts / front-running. |
| **`2`** | **Partnership Firms** | Partnership entities registered under Indian Partnership Act | **190** | **0.32%** | Closely-held firms; frequently used in cartel trading rings. |
| **`3`** | **HUF** | Hindu Undivided Family | **651** | **1.11%** | Family trusts/entities; critical for detecting family-coordinated manipulation rings. |
| **`4`** | **Public & Private Companies / Bodies Corporate** | Incorporated Indian corporates (Pvt Ltd / Ltd) | **258** | **0.44%** | Operating companies or suspected shell entities accumulating float. |
| **`5`** | **Trust / Society** | Registered public/charitable/family trusts | **12** | **0.02%** | Dedicated promoter trusts or non-profit entities. |
| **`6`** | **Mutual Funds** | SEBI-registered Asset Management Companies (AMCs) | **20** | **0.03%** | Institutional domestic long-only funds. |
| **`7–10`** | **DFI / Banks / Insurance / Statutory Bodies** | Domestic institutions, banks, insurers, govt bodies | **0** | 0.00% | Institutional / treasury pools. |
| **`11`** | **NRIs** | Non-Resident Indian accounts | **428** | **0.73%** | Offshore Indian individuals; checked for foreign remittance flows. |
| **`12–14`** | **FIIs / OCBs / FDI-FVCI** | Legacy FII, overseas corporate bodies, FDI | **0** | 0.00% | Cross-border / round-tripping entities. |
| **`15`** | **PMS Clients** | Portfolio Management Service clients | **297** | **0.50%** | Discretionary / non-discretionary managed portfolios. |
| **`16–18`** | **NPS / Non-Taxpaying / Others** | Pension funds, exempt & unclassified accounts | **0** | 0.00% | Other institutional/exempt accounts. |

### 6.2. Extended Institutional & Sub-Category Codes (> 18)

| Code | Decoded Institutional Category | Entities Found in Feed | Sample Legal Names | Records |
| :---: | :--- | :--- | :--- | :---: |
| **`51`** | **Alternative Investment Funds (AIFs)** | SEBI Category I/II/III Domestic AIFs | `PERSISTENCE CAPITAL FUND I`, `MOTILAL OSWAL INDIA EXCELLENCE FUND` | **10** |
| **`69`** | **FPI Category II (Offshore Funds)** | Broad-based foreign funds, offshore hedge funds | `QUADRATURE CAPITAL VECTOR SP`, `DIMENSIONAL EMERGING MARKETS FUND` | **6** |
| **`80`** | **Corporate Special Category** | Foreign corporate holding vehicles | `RED BAY LTD` | **1** |
| **`92`** | **FPI Category I (Global Custody / Sovereign)** | Sovereign wealth funds, global investment banks | `BOFA SECURITIES EUROPE SA`, `CITADEL SECURITIES`, `GOLDMAN SACHS` | **32** |
| **`125`** | **Foreign Individual Investor** | Qualified foreign individuals | `JOHN ALBERT GUNN` | **1** |
| **`244`** | **NRI Special Repatriable / NRE-NRO** | NRI accounts with designated repatriation flags | `ABDUL MAJID`, `NAVINKUMAR MAHABIRPRASAD DALMIA` | **274** |

---

## 7. Database State & Hygiene Verification (`surveillance.db`)

| Table Name | Record Count | Origin / Lineage | Key Audit Observations |
| :--- | :---: | :--- | :--- |
| `daily_market_eod` | **333,974** | `result_part1.xlsx` + `result_part2.xlsx` | 2,191 symbols (`2025-02-11` $\rightarrow$ `2025-11-03`). **`delivery_quantity` is `NULL` on all 333,974 rows.** |
| `market_baseline_stats` | **333,974** | **Computed at ingest** (`ingest_market_eod.py`) | 100% populated, but **not read by runtime `SurveillanceEngine`**. |
| `participant_daily_trades` | **58,898** | `client_data.xlsx` + **ingest derivations** | `same_broker_wash_quantity > 0` (`23,650` rows) derived as `min(buy, sell)`; `buy/sell_trade_count = 0` (`0` nonzero rows); `2` rows attributed to null-PAN pool `PROP90187P`. |
| `counterparty_trade_pairs` | **6,700** | `PAN_PAIR_GUJRAFFIA.xlsx` (2,713) + `PAN_PAIR_SKMEGGPROD.xlsx` (3,987) | `is_same_broker_wash` derived from TM equality; `algo_execution_flag = 0` across all `6,700` rows (name-keyword heuristic purged). |
| `client_identity_master` | **58,897** | **Derived from genuine feeds** (`client_data.xlsx` & `PAN_PAIR_*.xlsx`) | `entity_type` mapped strictly via PAN 4th char + `cat == 0` (`PROPRIETARY: 1`); `risk_profile_grade = 'STANDARD'`; `residential_city = NULL`; `registration_date` = first observed trade date (`2025-10-14`..`2025-11-03`). |
| `client_demat_accounts` | **0** | **Purged** | All synthetic depository/HDFC bank placeholders removed awaiting official NSDL/CDSL feed. |
| `corporate_events_feed` | **0** | **Purged** | All 7 synthetic 2026 sample rows removed awaiting official corporate actions feed. |
| `trading_session_calendar` | **426** | Seed + `ingest_market_eod.py` sync | `2025-08-01` $\rightarrow$ `2026-09-30`. **Note:** Runtime `MarketCalendarService` reads `backend/data/market_calendar.json` (only 2026 holidays), not this table. |
| `surveillance_alert_cases` | **20** | **Rebuilt from live `EODSurveillanceService.get_watchlist('2025-11-03')`** | Exact parity with live 2025-11-03 watchlist (`BINANIIND` 76, `HYBRIDFIN` 76, `INFOMEDIA` 76, `LOTUSEYE` 72, `SKMEGGPROD` 72, etc.); `assigned_officer = NULL`. |
| `portal_user_accounts` | **4** | Operational RBAC table | `vishesh_admin`, `arao_analyst`, `analyst_surv`, `guest_viewer`. |
| `compliance_audit_logs` | **593** | Operational audit trail (cleaned) | Purged `785` synthetic (`NOVAENERGY`/`HWFTM1488X`) & `testclient` pollution rows. |
| `shareholding_summary` | **0** | Pending quarterly SHP feed | Empty (awaiting real exchange feed). |
| `large_shareholders_registry` | **0** | Pending substantial holders feed | Empty (awaiting real exchange feed). |
| `price_dilution_factors` | **0** | Pending corporate actions feed | Empty (all dilution factors default to `1.0`). |
| `broker_daily_summary` | **0** | Pending broker aggregate feed | Empty (awaiting feed). |

---

## 8. Enterprise Warehouse Readiness & Specification Gap Summary

When migrating from sample Excel files + local SQLite to a **central enterprise database warehouse**, this audit highlights the exact disconnects to resolve:

1. **Fields to Supply from Genuine Upstream Feeds (Currently Empty/Defaulted):**
   * **Client KYC & Demat (`client_identity_master`, `client_demat_accounts`):** Populate genuine enterprise UCC master fields (`residential_city`, compliance `risk_profile_grade`), decode `Decl_Clnt_Catg_Type` categories alongside PAN 4th-char `entity_type`, and ingest real NSDL/CDSL depository records into `client_demat_accounts`.
   * **Participant & Pair Flags:** Pull real `buy_trade_count`, `sell_trade_count` (currently 0 because omitted from extract feed), `same_broker_wash_quantity`, `algo_execution_flag` (`0` across all 6,700 pairs), and `delivery_quantity` from actual trade logs instead of `min(buy, sell)` and empty defaults.
   * **Missing Modules:** Supply `shareholding_summary`, `large_shareholders_registry`, `corporate_events_feed`, `price_dilution_factors`, and `broker_daily_summary`.
2. **Pre-Computed vs. On-the-Fly Alignment:**
   * Decide whether **180-day rolling baselines** (`market_baseline_stats`) are computed once in daily EOD batch (and read directly by backend) OR computed dynamically via **date-bounded SQL (`WHERE trade_date BETWEEN :start_dt AND :as_of_date`)** — removing the current startup full-table Pandas loads (`_load_db_eod`, `_load_db_trades`, `_load_db_pairs`).
3. **Calendar Authority:**
   * Switch `MarketCalendarService` to query the database `trading_session_calendar` table instead of the 2026-only [`market_calendar.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/data/market_calendar.json).
4. **Why `TDPOWERSYS` Has No `PAN_PAIR` Extract (Historical Note):**
   * `TDPOWERSYS` had 55,893 participant rows without circuit locks (continuous institutional trading), whereas `GUJRAFFIA` (5 circuit locks) and `SKMEGGPROD` (+20% circuit day) were extracted specifically for bilateral ring analysis. In an enterprise warehouse, querying `counterparty_trade_pairs` strictly by `(symbol, trade_date BETWEEN ...)` handles high-volume scrips like `TDPOWERSYS` cleanly without sample extracts.

---

## 9. Cross-Layer Calculation Conflicts & Discrepancies

Deep cross-layer verification across `ingest_*.py`, `surveillance.db`, `pv_alert_surveillance.py`, `backend/services/surveillance_service.py`, `backend/db/schema.sql`, and frontend components exposed **7 concrete calculation items (1 resolved)**:

| # | Conflict / Discrepancy | Observed Divergence Across Layers | Impact & Remediation |
|---|---|---|---|
| **1** | **`surveillance_alert_cases` Parity (`2025-11-03`) — RESOLVED** | Previously held 13 stale/divergent rows (`SKMEGGPROD` `80`, etc.). Rebuilt directly from live `EODSurveillanceService.get_watchlist(as_of_date="2025-11-03", window_days=15)` (`20` cases: `BINANIIND` `76`, `HYBRIDFIN` `76`, `INFOMEDIA` `76`, `LOTUSEYE` `72`, `SKMEGGPROD` `72`). | Keep EOD batch upsert tied to `get_watchlist()` outputs on every EOD ingestion so SQL table and live endpoints never diverge. |
| **2** | **Three Incompatible Circuit / Band-Hit Definitions** | 1) SQL view `v_daily_surveillance_summary` (`backend/db/schema.sql`) checks `close_price >= upper_circuit_limit` (100% threshold on **Close**).<br>2) Runtime `SurveillanceEngine` checks `(High - prev_Close) / prev_Close >= 0.90 * daily_band` (90% threshold on **High** vs `prev_Close`).<br>3) Frontend `AnomalyEventMatrixChart` (`components/investigation/charts.tsx`) fallback uses a single scalar `bandPercent` across days instead of daily `UpperCircuitLimit`. | A scrip hitting intraday upper circuit (`High`) and closing slightly lower fails the SQL view check (`is_upper_circuit_hit = 0`) while counting as a band-hit day in Python. Standardize one canonical formula across SQL views, Python engine, and UI fallback. |
| **3** | **Ingest `market_baseline_stats` vs. Runtime Z-Score Math Mismatch** | `scripts/ingest_market_eod.py#L224-L265` pre-computes rolling 180-day mean and std of **daily** volume (`baseline_volume_mean/std`) and **daily** returns (`return_mean_180d`, `return_std_180d`). Runtime `SurveillanceEngine` instead computes mean/std of **15-day rolling averages** (`rolling(recent).mean()`). | `market_baseline_stats` cannot be swapped directly into runtime scoring without changing alert scores. Align batch baseline definitions with `SurveillanceEngine` before reading pre-computed stats. |
| **4** | **Mixed 180-Day Windows (Trading vs. Calendar vs. Sliced)** | Core market metrics (`price_rise_pct`, `price_z`, `volume_z`, `new_high`) use `180` **trading** rows; `_select_prior_quarter()` (`backend/services/surveillance_service.py`) uses `timedelta(days=180)` (**calendar** days); `_calculate_shareholder_stats()` slices `distinct_trade_dates[eff_win:180]` (at most `180 - eff_win` sessions, e.g. `165` sessions outside a 15-day window). | Subtle lookback shifts around holidays and inconsistent "180D baseline" labels across tabs. Standardize explicit `lookback_trading_days` vs. `calendar_days` semantics. |
| **5** | **`MarketCalendarService` 2025 Gap & Unused DB Calendar** | `get_available_trading_dates()` validates EOD dates via `MarketCalendarService` ([`market_calendar_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/market_calendar_service.py)), which reads [`market_calendar.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/data/market_calendar.json). That JSON only contains `"2026"` holidays and `2026-11-07` — **zero 2025 holidays**, even though all `333,974` EOD rows are in 2025 — while `trading_session_calendar` synced by `ingest_market_eod.py#L355-L363` is ignored. | Holiday checks for 2025 dates silently miss exchange holidays. Switch `MarketCalendarService` to query `trading_session_calendar` (backed by the database calendar master). |
| **6** | **Broken `delivery_quantity` Pipeline (`333,974 / 333,974` NULL)** | `daily_market_eod` schema, `ingest_market_eod.py` `COLUMN_ALIASES` (`#L88-L91`), `surveillance_service.py`, and `charts.tsx` (`delivery_pct`) all reference delivery volume, yet `ingest_market_eod.py` omits `delivery_quantity` from `numeric_cols` (`#L171-L176`) and `eod_cols` (`#L294-L301`). | Every row (`333,974 / 333,974`) in `daily_market_eod.delivery_quantity` is `NULL`, disabling genuine delivery-% signals on the backend and charts. Add `delivery_quantity` to `numeric_cols` and `eod_cols` once fed by live exchange feeds. |
| **7** | **`fetchWatchlist()` Endpoint Mismatch & Retained UI Fallbacks** | `fetchWatchlist()` in [`lib/api.ts#L375-L396`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L375-L396) calls `/scrips` (~`2,148` rows, ~`930 KB`) instead of `/watchlist` (`watchlist=true`), while [`alerts-table.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx), [`charts.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx), `shareholders-tab.tsx`, and [`surveillance-dossier-pdf.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx) retain client-side fallback scoring/reconstructions (`total_shares_approx`, `* 4.0` weights, `11`-scrip `COMPANY_NAMES`, `mediumThreshold = max(10, round(effThreshold * 0.6))`). | High initial payload per watchlist load and risk of silent UI/backend score divergence if API fields are omitted. Enforce strict API contract fields and remove fallback client-side score estimators. |

---

## 10. Additional Calculation Entry Points (SQL Views, CLI/CSV Fallbacks & UI State Helpers)

Beyond the primary ingest and engine pipelines documented in Sections 2–6, the following secondary calculation paths exist in the repository:

| Layer & Location | Symbol / Block | Exact Formula / Transformation |
|---|---|---|
| **SQL View** ([`schema.sql#L526-L540`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql#L526-L540)) | `v_daily_surveillance_summary` | Computes `ROUND(((d.close_price - COALESCE(d.prev_close_price, d.close_price)) / NULLIF(d.prev_close_price, 0)) * 100.0, 2) AS price_change_pct` and `CASE WHEN d.close_price >= d.upper_circuit_limit THEN 1 ELSE 0 END AS is_upper_circuit_hit`. |
| **SQL View** ([`schema.sql#L542-L558`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql#L542-L558)) | `v_participant_conduct_ranking` | Computes `(p.gross_positive_ltp_value - p.gross_negative_ltp_value) AS net_ltp_impact`. |
| **In-Memory Upload** ([`surveillance_service.py#L1112-L1138`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L1112-L1138)) | `load_eod_csv()` | Parses uploaded CSV/Excel through `clean_historical_data()`, replaces `self.current_df` **in memory only** (does not persist to SQLite), and immediately recalculates `get_scrips_summary()`. |
| **CLI Pipeline Fallback** ([`pv_alert_surveillance.py#L927-L948`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L927-L948)) | `SurveillanceEngine.run_pipeline()` | When `BuyValue`, `SellValue`, or `LTPContribution` are absent in standalone runs, estimates `BuyValue = BuyVolume * Close`, `SellValue = SellVolume * Close`, and `LTPContribution = ((BuyVolume - SellVolume) / Volume) * (Close - Open)`. |
| **Dashboard Window Date** ([`app/page.tsx#L146-L150`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx#L146-L150)) | `windowStartDate` & `snapToTradingDate` | Derives `windowStartDate = availableDates[Math.min(availableDates.length - 1, dateIndex + windowDays - 1)]` and snaps non-trading calendar dates to the nearest prior entry in `availableDates`. |
| **Settings Auto-Balance** ([`app/settings/page.tsx#L95-L117`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/settings/page.tsx#L95-L117)) | `handleAutoBalanceWeights()` | Proportionally scales 4 metric weights via `Math.round((w / sum) * 100)` and assigns the remainder `wHigh = 100 - (r1 + r2 + r3 + r4)` so total equals `100%`. |
| **Frontend API Client** ([`lib/api.ts#L229`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L229), [`#L464-L487`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L464-L487), [`#L546`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L546)) | `isTokenExpired`, `fetchScripDetail`, `fetchTradeLog` | `isTokenExpired` applies a `30s` early expiry buffer (`payload.exp <= now + 30`); `fetchScripDetail` falls back to `Math.max(10, Math.round(effThreshold * 0.6))` for `risk`/`status`; `fetchTradeLog` defaults `exchange` to `r.exchange \|\| "NSE"`. |
