# PVASF — On-the-Fly Calculations Reference (Page-by-Page & Formula Guide)

**Document Version:** 1.0.0  
**Scope:** Everything calculated dynamically at runtime (not pre-computed and read from database tables) across the FastAPI backend, SQLite analytical views, Excel/PDF exports, and React frontend.  
**Last Updated:** 2026-11-27

---

## Quick Overview: Where Calculations Happen

When you open a page in PVASF, numbers reach your screen through two layers:

```text
SQLite Database (Raw EOD prices, participant trades, matched pairs, etc.)
   │
   ├──▶ 1. Backend Python Runtime (Calculated on the fly per request / cached in RAM)
   │       • Statistical Z-scores, price rise %, circuit hits, 180D new highs, risk score 0–100
   │       • LTP contribution %, volume share %, counterparty pairs, reversal ratios, circular loops, realized P&L
   │       • Moving averages (20 DMA, 50 DMA), active PAN averages, Excel formulas
   │
   └──▶ 2. Browser React / JS (Calculated on the fly inside your browser)
           • Dashboard counts, trigger pills, sorting, alphabet buckets, CSV exports
           • Chart time-range % change, hover HUD stats, Y-axis scaling, rolling spike counts
           • T vs T-180 shareholder deltas, reconstructed total/public float shares, PDF geometry
           • Safety fallbacks (used only when a backend field is missing)
```

> **Important Note on "Pre-Computed" DB Tables:**
> Two pre-computed structures exist in SQLite—`market_baseline_stats` (daily EOD rolling baselines saved during ingest) and `surveillance_alert_cases` (20 watchlist snapshot rows)—along with `reverse_matched_quantity` in `counterparty_trade_pairs`. **None of the live UI pages read those pre-computed numbers.** Every page recalculates fresh metrics dynamically from raw rows so date changes, custom windows, and custom weight sliders always stay synchronized.

---

## How Each UI Page Calculates Data on the Fly

### Global Header & Notification Bell (Appears on Every Page)
**Files:** [`components/layout/app-shell.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/layout/app-shell.tsx) · [`lib/api.ts`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts)

| Item Seen in UI | Where Calculated | How It Is Calculated (Exact Formula / Rule) | Code Reference |
| :--- | :--- | :--- | :--- |
| **Scrips Feed (`fetchWatchlist`)** | Backend (API) | Calls `GET /api/v1/surveillance/scrips` (all qualifying ~2,148 scrips) and computes all 5 core metrics + risk scores on the fly. | [`lib/api.ts#L368-L398`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/lib/api.ts#L368-L398) |
| **Notification Bell List & Unread Badge** | Browser JS | Filters scrips where `risk === "High"`, `risk === "Medium"`, `watchlist === true`, or `Math.abs(price_z) >= 1.645` / `Math.abs(volume_z) >= 1.645`. Sorts unread first, then High before Medium. Refreshes every 5 minutes. | [`app-shell.tsx#L85-L157`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/layout/app-shell.tsx#L85-L157) |
| **Quick Search Score Color Pill (`⌘K`)** | Browser JS | Derives medium cutoff dynamically as `mediumCutoff = Math.max(10, Math.round(cutoff * 0.6))`: Red if `score >= cutoff`, Amber if `>= mediumCutoff`, Green otherwise. | [`app-shell.tsx#L305-L317`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/layout/app-shell.tsx#L305-L317) |

---

### Page 1: Dashboard / Watchlist (`/`)
**Files:** [`app/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx) · [`components/dashboard/alerts-table.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx) · [`backend/services/surveillance_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py) · [`pv_alert_surveillance.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py)

#### A. Calculated on the Fly by Backend (`GET /dates` & `GET /scrips`)
1. **Available Open Trading Dates (`GET /dates`):**
   - Collects unique dates from `daily_market_eod` and filters each through `MarketCalendarService.is_market_open(date, market="NSE")` (weekends + calendar holidays), sorted newest first.
   - Code: [`surveillance_service.py#L387-L431`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L387-L431), [`market_calendar_service.py#L28-L67`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/market_calendar_service.py#L28-L67).
2. **Observation Date Clamping & Snapping:**
   - Any requested `as_of_date` is clamped between newest and oldest available dates, or snapped backward to the nearest open trading date.
   - Code: [`surveillance_service.py#L438-L457`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L438-L457).
3. **Daily Regulatory Price Band (`Band`) & Fallback Band:**
   - Primary: `(UpperCircuitLimit - PrevClose) / PrevClose` wherever both values `> 0` (else `NaN`).
   - Fallback (when fewer than `window_days` sessions have valid exchange circuit bounds): computes the `0.99` quantile of `(High - PrevClose) / PrevClose` and buckets it into `2%`, `5%`, `10%`, or `20%` (`0.02`, `0.05`, `0.10`, `0.20`).
   - Code: [`surveillance_service.py#L193-L200`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L193-L200), [`pv_alert_surveillance.py#L348-L361`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L348-L361).
4. **Core 5 Surveillance Metrics & 0–100 Composite Risk Score:**
   - Recalculated for every scrip with at least `window_days + 5` rows up to `as_of_date` (with `effective_lookback = min(180, max(5, len(df) - recent - 1))`):
     - **Price Rise % & Score (`0/1/3/5`):** `((max(High[-recent:]) - Close_t180 * dilution_mult) / (Close_t180 * dilution_mult)) * 100`. Tiers: `<15% -> 0`, `15–75% -> 1`, `>75–150% -> 3`, `>150% -> 5`.
     - **Price Z-Score & Score (`0/1/3/5`):** Computes 15-day rolling mean of daily close-to-close returns (`(Close.pct_change() * 100).rolling(recent).mean()`). Compares the latest window value against the prior `effective_lookback` values (`mu`, sample `std` with `ddof=1`): `Z = (latest - mu) / std`. Tiers: `<1.645 -> 0`, `>=1.645 -> 1`, `>=2.33 -> 3`, `>=3.09 -> 5`.
     - **Volume Z-Score & Score (`0/1/3/5`):** Computes 15-day rolling mean volume (`Volume.rolling(recent).mean()`), then `(latest - mu) / std` against prior `effective_lookback` values (`ddof=1`), scored with the same Z tiers.
     - **Circuit Hits (`band_hit_days`) & Score (`0/1/3/5`):** Counts days in the recent window where `((High - PrevClose) / PrevClose) >= 0.90 * daily_band`. Tiers: `0–2 -> 0`, `3–5 -> 1`, `6–9 -> 3`, `>=10 -> 5`.
     - **180D New Highs (`new_high_days`) & Score (`0/1/3/5`):** Counts days in the recent window where `High > max(prior effective_lookback Highs)`. Tiers: `0 -> 0`, `1–4 -> 1`, `5–9 -> 3`, `>=10 -> 5`.
     - **Final Composite Score (`0–100`):** `round(sum((weight[k] * score[k]) / 5.0), 2)` using live weights from [`model_config.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/model_config.json).
   - Code: [`pv_alert_surveillance.py#L249-L551`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L249-L551), [`surveillance_service.py#L487-L596`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L487-L596).
5. **Risk Tier, Status, 6M Close-to-Close Change & Data Quality Flags:**
   - `risk` / `status`: `"High"/"Open"` (`score >= threshold`), `"Medium"/"Under review"` (`>= max(10, round(threshold * 0.6))`), else `"Low"/"Normal"`.
   - `price_change_pct`: Close-to-Close change from `Close[max(0, len - 181)] * dilution_mult` to `Close[-1]`.
   - `data_quality`: Adds `CONSOLIDATED_FEED_MISSING` / `{NSE,BSE}_FEED_MISSING` if a scrip's last row date is earlier than `resolved_date`.
   - Code: [`surveillance_service.py#L478-L485,L530-L561`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L478-L485).

#### B. Calculated on the Fly by Browser JS
- **Analysis Window Date Span (`windowStartDate`):** Finds `selectedDate` in `availableDates` and looks `windowDays - 1` entries back to show `Start -> End` in the amber badge; auto-snaps non-trading URL dates with a warning toast ([app/page.tsx#L46-L59,L146-L162](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/page.tsx#L146-L162)).
- **Risk Summary Cards & Medium Cutoff Subtitle:** Computes `High`, `Medium`, `Low`, and `All` counts on the loaded array and displays `mediumThreshold = Math.max(10, Math.round(effThreshold * 0.6))` ([alerts-table.tsx#L262-L310](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx#L262-L310)).
- **Search, Alphabet Buckets, Trigger Pills & Sorting:** Filters rows client-side (`price_rise_pct >= 15`, `price_z >= 1.645`, `volume_z >= 1.645`, `band_hit_days >= 3`, `new_high_days >= 1`, `A–E` .. `U–Z`), sorts on any column, paginates, and builds the exported CSV string ([alerts-table.tsx#L105-L260](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/dashboard/alerts-table.tsx#L105-L260)).

---

### Page 2: Scrip Investigation Workspace (`/analysis/[symbol]`)
**Files:** [`investigation-workspace.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx) · Tab components inside [`components/investigation/tabs/`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs)

#### Workspace Command Header
- **Backend On the Fly (`GET /scrip/{symbol}`):** Resolves `effective_date`, computes `risk`, `status`, `final_score`, active `threshold`, and `watchlist` flag ([surveillance_service.py#L598-L693](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L598-L693)).
- **Browser JS On the Fly:**
  - Computes `windowStartDate` from `availableDates` ([lines 223-227](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx#L223-L227)).
  - **Feed Gap Banner (`historyGap`):** Loops through consecutive `detail.history` trading dates and flags if any gap exceeds `15` calendar days ([lines 230-249](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx#L230-L249)).
  - **Active Weights Map (`activeWeights`):** Extracts calibrated parameter weights from `detail.score_breakdown` (defaulting to `20` each if absent) ([lines 252-276](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx#L252-L276)).

---

#### Tab 1: Overview
**Files:** [`overview-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/overview-tab.tsx) · [`charts.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx)

##### A. Backend On the Fly (`GET /scrip/{symbol}`)
- **Detailed Statistical Metrics (`metrics`):** All 5 indicator scores, Modified Z-scores (Median/MAD: `0.6745 * (latest - median) / MAD`), historical rolling means (`price_mean`, `volume_mean`), standard deviations (`price_std`, `volume_std`), and confidence cutoffs (`95% = μ + 1.645σ`, `99% = μ + 2.33σ`, `99.9% = μ + 3.09σ`). Code: [`pv_alert_surveillance.py#L471-L504`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L471-L504).
- **Weighted Point Contributions (`score_breakdown`):** `round((score / 5.0) * weight, 3)` per parameter ([surveillance_service.py#L694-L700](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L694-L700)).
- **Chart Series (`history[]`, up to 181 sessions):**
  - `ma20 = Close.rolling(20).mean().round(2)` & `ma50 = Close.rolling(50).mean().round(2)` ([surveillance_service.py#L640-L641](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L640-L641)).
  - `delivery_pct = round((DeliveryQuantity / Volume) * 100, 1)` (currently `None` because `delivery_quantity` is `NULL`) ([line 654](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L654)).
  - Per-day `is_band_hit` & `is_new_high` flags and `price_band` ([lines 642-670](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L642-L670)).
- **Summary Block:** `start_price` (`Close[max(0, len - 181)] * dilution_mult`), `latest_close`, `price_change_pct` (Close-to-Close), and `avg_15d_volume` ([lines 675-707](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L675-L707)).

##### B. Browser JS On the Fly
1. **Always Computed in `CombinedMarketChart` ([charts.tsx#L673-L805](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L673-L805)):**
   - Per-day `dailyReturn` (`(close - prevClose) / prevClose * 100`).
   - Timeframe `%` return (`priceChangePct`) from the first visible point in `15D`/`1M`/`3M`/`6M`/`Max` to the hovered crosshair point (or latest day).
   - Dynamic chart axis bounds (`priceMin = floor(min * 0.94)`, `priceMax = ceil(max * 1.06)`, `volMax = ceil(maxVol * 3.4)`) and 15D window shading box coordinates (`win15Start`..`win15End`).
2. **Always Computed in `SurveillanceStatisticalDeck` ([charts.tsx#L1236-L1315](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L1236-L1315)):**
   - Historical & recent highs (`max180High`, `max15High`), daily returns & rolling 15-day averages (`rolling15Returns`, `rolling15Vol`), active window mean return (`latest15MeanReturn`), active window mean volume (`latest15Vol`), and per-day spike counts (`abnormalMoveDays` where `z >= 1.645`, `criticalMoveDays` where `z >= 2.33`, and `volSpikeDays` where `vol / rolling15d >= 1.5`).
3. **Fallback-Only Calculations (run ONLY if a backend field is omitted):**
   - `computeMA()` for `dma20`/`dma50` when `pt.ma20`/`pt.ma50` is null ([charts.tsx#L685-L700](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L685-L700)).
   - `AnomalyEventMatrixChart` client recomputation of `hit180High` and `hitPriceBand` (using scalar `bandPercent`), only used if `metrics.new_high_days` / `band_hit_days` is absent ([charts.tsx#L89-L109](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L89-L109)).
   - `ParameterRadarChart` 0–5 score functions & `Math.round(sumScores * 4.0)` composite score fallback when `metrics.*_score` or `final_score` is absent ([charts.tsx#L219-L249,L367-L369](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L219-L249)).
   - `SurveillanceStatisticalDeck` population mean/std Z-score fallback when `metrics.price_mean`/`price_std`/`volume_mean`/`volume_std` is absent ([charts.tsx#L1266-L1315](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/charts.tsx#L1266-L1315)).

---

#### Tab 2: Shareholders
**Files:** [`shareholders-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shareholders-tab.tsx) · [`surveillance_service.py#L713-L859,L1140-L1257`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L713-L859)

- **Backend On the Fly:**
  - **Average Daily Trading PANs (`avg_trading_pans_15d`, `avg_trading_pans_180d`):** Queries `participant_daily_trades` bounded by `as_of_date`, counts distinct `client_pan` per date, and averages the latest `window_days` sessions (`15D`) vs. prior sessions outside the window (`distinct_trade_dates[eff_win:180]`). If empty, checks `ShareholdingSummary.avg_daily_trading_pans`.
  - **Quarter Comparison & Ownership Calculations (`GET /shareholding-breakdown`):**
    - Groups filings by `quarter_code`, sums category holdings (`PROMOTER`, `TOP_1_PCT`, `PUBLIC`), and uses `_select_prior_quarter()` to pick the prior quarter whose filing date is closest to `anchor - 180` calendar days.
    - Falls back `public_pct = round(max(0.0, 100.0 - promoter_pct), 2)` if no explicit public row exists.
    - Computes individual promoter pledge ratio `pledged_pct = round(pledged_shares_count / max(1, shares_held) * 100.0, 2)` and flags `is_substantial = holding_percentage >= 5.0`.
- **Browser JS On the Fly ([shareholders-tab.tsx#L22-L88](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/shareholders-tab.tsx#L22-L88)):**
  - **T vs T-180 Deltas:** Computes differences and `%` changes for `unique_pans_diff` (`unique_pans_pct_diff`), `avg_pans_diff` (`avg_pans_pct_diff`), `promoter_pct_diff`, `top1_pct_diff`, and `public_pct_diff`.
  - **Reconstructed Total & Public Float Share Counts:** Because the breakdown endpoint returns `promoter_shares` and percentages rather than total issued shares directly, JS approximates:
    - `total_shares_approx = Math.round(promoter_shares_t / (promoter_pct_t / 100))` (same formula for `T-180`)
    - `public_shares_t = Math.max(0, total_shares_approx - promoter_shares_t)` (and `public_shares_180`)
    - `public_pct_t = Number((100 - promoter_pct_t).toFixed(2))` (and `public_pct_180`)

---

#### Tab 3: Corporate Announcements
**Files:** [`announcements-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/announcements-tab.tsx) · [`surveillance_service.py#L861-L889`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L861-L889)

- **Backend On the Fly:** Filters `corporate_events_feed` for `symbol == ticker` and `announcement_date <= cutoff` sorted descending; fills default title `f"Corporate Action — {action_category}"` if `announcement_purpose` is blank.
- **Browser JS On the Fly:** None (direct rendering).

---

#### Tab 4: Corporate Actions
**Files:** [`corporate-actions-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/corporate-actions-tab.tsx) · [`surveillance_service.py#L1262-L1309`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L1262-L1309)

- **Backend On the Fly (`GET /corporate-actions`):** Filters `corporate_events_feed` to `ACTION_CATEGORIES = ["BONUS", "SPLIT", "DIVIDEND", "RIGHTS", "BUYBACK", "CAPITAL_REDUCTION"]` up to `cutoff`, and falls back `dilution_factor` to `_get_dilution_multiplier()` (`price_dilution_factors` table, default `1.0`).
- **Browser JS On the Fly:** Visual display only (shows `"1.00×"` when `dilution_factor` is absent/falsy).

---

#### Tab 5: Participants (& Client 360 Endpoint)
**Files:** [`participants-tab.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/participants-tab.tsx) · [`surveillance_service.py#L891-L1110`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L891-L1110) · [`pv_alert_surveillance.py#L580-L874`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L580-L874) · [`client_service.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/client_service.py)

- **Backend On the Fly (`GET /scrip/{symbol}/participants`):**
  1. **Net & Gross LTP Impact (`_load_db_trades`, `analyze_participants`, `get_scrip_participants`):**
     - `LTPContribution = PosContVal - NegContVal` ([surveillance_service.py#L314](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L314)).
     - Filters `participant_daily_trades` and `counterparty_trade_pairs` strictly to the `window_days` EOD dates (`window_dates`) ending on `as_of_date`, excluding placeholder PANs (`UNKNOWN`, `NAN`, `NONE`, empty).
     - Computes `scrip_15d_price_change = max(abs(Close[-1] - Close[-(eff_window + 1)]), 1e-4)`, plus market totals `total_market_pos_ltp` and `total_market_neg_ltp` (each falling back to `scrip_15d_price_change` if `<= 0`).
     - Per-PAN `%` shares: `contribution = (val / tot_pos_or_neg_ltp) * 100`, and `scrip_movement_contribution_pct = (val / scrip_15d_price_change) * 100` (when `scrip_15d_price_change > 0.05`).
  2. **Volume Share % (Top 5):**
     - `PANVolume = BuyVolume + SellVolume` over the window; `VolumeSharePercent = clip((PANVolume / (2 * total_exchange_vol)) * 100, 0, 100)` (`2 *` accounts for buyer leg + seller leg per traded share).
  3. **Counterparty Concentration Pairs (Top 5):**
     - Aggregates directed `(buyer_pan -> seller_pan)` volumes from `counterparty_trade_pairs` into undirected pairs `(A <-> B)` by summing `(A->B) + (B->A)`, then computes `SharePercent = min(100, round((pair_vol / max(total_exchange_vol, max_pair_vol, 1)) * 100, 2))`.
  4. **Trade Reversal Ratio / RTR % (Top 10)** *(computed & returned by API; currently not rendered in UI table)*:
     - For pairs with two-way trading (`V_AB > 0` and `V_BA > 0`), ignores stored `reverse_matched_quantity` and computes `ReversedVolume = min(V_AB, V_BA)` and `ReversalRatio = round((2 * ReversedVolume / (V_AB + V_BA)) * 100, 2)`.
  5. **Circular Trading Loops (`A -> B -> C -> A`, Top 10)** *(computed & returned by API; currently not rendered in UI)*:
     - Runs depth-bounded DFS (up to top `300` directed flow edges, `500` steps per start node, max `25` discovered loops of length `3–5`), computing `RotatedVolume = min(edge_vols)`, `GrossVolume = sum(edge_vols)`, and `EfficiencyPercent = round((RotatedVolume / GrossVolume) * 100, 1)`.
  6. **Realized Closed-Trade PnL (Top 5 Profit-Makers):**
     - Restricted to PANs with both `BuyVolume > 0` and `SellVolume > 0`: computes `matched_vol = min(BuyVol, SellVol)`, `avg_buy = BuyVal / BuyVol`, `avg_sell = SellVal / SellVol`, and `NetPnL = round(matched_vol * (avg_sell - avg_buy), 2)` for `NetPnL > 0`.
  7. **Client 360 API (`GET /api/v1/clients/pan/{pan}`, [`client_service.py#L23-L66`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/client_service.py#L23-L66)):**
     - Queries first non-null `trading_member_id` from `participant_daily_trades` and maps `is_poa_active` to `"Active"` vs `"Active (POA)"` *(note: PAN click drawer is currently unwired in [`investigation-workspace.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/investigation-workspace.tsx))*.
- **Browser JS On the Fly ([participants-tab.tsx#L38-L82,L523-L528](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/tabs/participants-tab.tsx#L38-L82)):**
  - Merges PAN legal names into `panNameMap`, splits `posList`/`negList` from `ltp_contributors` as fallback if dedicated arrays are absent, converts PnL magnitudes into `Cr` / `L` INR badges, and falls back `scripPriceRise` to `detail.metrics.price_rise_pct` if `scrip_15d_price_change` is absent.

---

### Exports (Triggered from Investigation Workspace Header)

#### Export 1: Printable Surveillance Dossier PDF (5 A4 Pages)
**File:** [`components/investigation/surveillance-dossier-pdf.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx) *(100% browser JS transformations on fetched API data)*

- **Page 1 — Executive Cover & Scorecard:**
  - Risk badge & zone colors via `getScoreZone` (`mediumCutoff = Math.max(10, Math.round(threshold * 0.6))`, [lines 47-69](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L47-L69)).
  - SVG `VectorRadarChart` vertex `(x, y)` coordinates calculated trigonometrically from 0–5 scores ([lines 97-202](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L97-L202)).
  - Weighted point fallback: uses `detail.score_breakdown` contributions when available, falling back to `rawScore * 4.0` ([lines 327-332](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L327-L332)).
  - Blue-chip `COMPANY_NAMES` reference lookup fallback if backend metadata matches symbol/N/A ([lines 32-44,302-306](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L32-L44)).
- **Page 2 — Market Dynamics Ledger:** Slices latest `history.slice(-windowDays).reverse()` ([line 336](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L336)).
- **Page 3 — Shareholding Pattern:** Reconstructs `public_pct = 100 - promoter_pct`, `total_shares = Math.round(promoter_shares / (promoter_pct / 100))`, and `public_shares = Math.max(0, total_shares - promoter_shares)` ([lines 816-831](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L816-L831)).
- **Page 4 — Corporate Events:** Counts dilution-impacting actions (`Math.abs(Number(c.dilution_factor || 1) - 1) > 1e-6`, [line 950](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L950)) and caps display tables at 5 rows.
- **Page 5 — Participants:** Slices top 7 volume leaders (flagging `share_pct >= 5.0` as `Alert`) and top 4 counterparty pairs ([lines 1117-1189](file:///Users/vishesh/Downloads/UI_PVASF%20copy/components/investigation/surveillance-dossier-pdf.tsx#L1117-L1189)).

#### Export 2: Multi-Sheet Excel Dossier (`.xlsx`, `GET /scrip/{symbol}/export-excel`)
**File:** [`backend/services/excel_exporter.py`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py) *(generated dynamically by Python + live Excel formulas evaluated by Excel)*

- **Sheet 1 (`Executive_Scorecard`):**
  - Embeds live Excel formulas `=D{r}*(E{r}*20)` for weighted parameter scores, `=SUM(E...:E...)` for total weight, and `=SUM(F...:F...)` for composite score ([lines 357-385](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L357-L385)), plus narrative summary text ([lines 407-415](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L407-L415)).
- **Sheet 2 (`Market_Dynamics`):**
  - Threshold badge status strings (`Volume Surge`, `Statistically Significant`, `Elevated Return`) and live Excel summary row `=AVERAGE(B...:B...)` close & `=SUM(F...:F...)` volume ([lines 467-511,610-622](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L610-L622)).
- **Sheet 3 (`Shareholding_Structure`):**
  - Reconstructs `total_shares = int(promoter_shares / (p_pct / 100.0))`, `public_shares = max(0, total_shares - promoter_shares)`, `public_pct_val = round(100.0 - p_pct, 2)`, Excel total `=SUM(B...:B...)`, and `Substantial (>= 5.0%)` holder flag ([lines 736-807,878-902](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L736-L807)).
- **Sheet 4 (`Corporate_Actions`):**
  - Computes dilutive flag `abs(dil_val - 1.0) > 1e-6` ([line 965](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L965)).
- **Sheet 5 (`Participant_Surveillance`):**
  - Embeds `=SUM(D...:D...)` for total matched pair volume and applies rule badges (`>= 5.0% Volume Share`, `>= 3.0%` `Potential Synchronized Trade`, `Net Cash Gainer` when `pnl_val > 0`) ([lines 1136-1406](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/excel_exporter.py#L1136-L1406)).

---

### Page 3: Audit History (`/history`)
**Files:** [`app/history/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/history/page.tsx) · [`backend/routers/auth.py#L204-L222`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/auth.py#L204-L222)

- **Backend On the Fly:** Queries latest `200` rows from `compliance_audit_logs` ordered by timestamp desc and formats `timestamp` as `%Y-%m-%d %H:%M:%S`.
- **Browser JS On the Fly ([app/history/page.tsx#L72-L104](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/history/page.tsx#L72-L104)):** Derives unique `action` dropdown options, filters rows by keyword/action, slices pages, and generates CSV download text.

---

### Page 4: Admin & Model Settings (`/settings`)
**Files:** [`app/settings/page.tsx`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/settings/page.tsx) · [`backend/routers/surveillance.py#L206-L265`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/routers/surveillance.py#L206-L265)

- **Backend On the Fly:** Reads [`model_config.json`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/model_config.json) (or recovers weights/threshold via regex from latest `UPDATE_MODEL_WEIGHTS` audit log row in [`surveillance_service.py#L104-L128`](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/services/surveillance_service.py#L104-L128)), and validates `abs(sum(weights) - 100.0) <= 0.01` before re-initializing `SurveillanceEngine` & clearing in-memory/disk summary caches.
- **Browser JS On the Fly ([app/settings/page.tsx#L95-L128](file:///Users/vishesh/Downloads/UI_PVASF%20copy/app/settings/page.tsx#L95-L128)):** Computes real-time weight total and `handleAutoBalanceWeights()` (scales the first 4 weights proportionally via `Math.round((w / sum) * 100)` and sets `wHigh = 100 - (r1 + r2 + r3 + r4)`).

---

## Other Runtime Calculations Outside the 4 UI Pages

### A. SQL Analytical Views ([backend/db/schema.sql#L412-L462](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/db/schema.sql#L412-L462))
Computed dynamically whenever a SQL query selects from these views:
- `v_daily_surveillance_summary`: computes `price_change_pct = ROUND(((close_price - COALESCE(prev_close_price, close_price)) / NULLIF(prev_close_price, 0)) * 100.0, 2)` and `is_upper_circuit_hit = CASE WHEN close_price >= upper_circuit_limit THEN 1 ELSE 0 END`.
- `v_participant_conduct_ranking`: computes `net_ltp_impact = gross_positive_ltp_value - gross_negative_ltp_value`.

### B. Trade Matches API (`/api/v1/trades/*` — [trade_matches_repo.py](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py))
Computed on the fly if queried via REST/Swagger (not called by the 4 Next.js pages):
- `trade_price = round(matched_turnover_value / matched_quantity, 2)` ([line 34](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L34)).
- `buyer_client_token` / `seller_client_token` via `zlib.crc32(pan) % 1_000_000` ([lines 22-23](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L22-L23)).
- Record metadata defaults: `trade_timestamp` (`trade_date` at `00:00:00`), `series="EQ"`, `session_type=2`, `segment_code=1`, `exchange="NSE"` ([lines 36-64](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L36-L64)).
- Aggregations: `wash_pct = round((wash_count / total_count) * 100.0, 2)` ([lines 141-185](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L141-L185)), `manual_count` & `algo_pct` ([lines 187-220](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L187-L220)), and `count_by_symbol_date` ([lines 247-267](file:///Users/vishesh/Downloads/UI_PVASF%20copy/backend/repositories/trade_matches_repo.py#L247-L267)).

### C. Standalone CLI Pipeline Fallbacks ([pv_alert_surveillance.py#L927-L948](file:///Users/vishesh/Downloads/UI_PVASF%20copy/pv_alert_surveillance.py#L927-L948))
Used only when running `pv_alert_surveillance.py` via CLI on raw CSVs missing columns (not used in FastAPI DB mode):
- Estimates `BuyValue = BuyVolume * Close`, `SellValue = SellVolume * Close`, and `LTPContribution = ((BuyVolume - SellVolume) / Volume) * (Close - Open)` when absent.
