-- ======================================================================================
-- PRICE-VOLUME ALERT SURVEILLANCE FRAMEWORK (PVASF)
-- RELATIONAL DATABASE SCHEMA & DATA SPECIFICATION
-- ======================================================================================
-- Aligned directly with: PVASF_CORE_SPEC.md
-- Target Dialect: SQLite 3.35+ / PostgreSQL 14+ / ANSI SQL Compliant
-- Design Principle: Standardized, Non-Proprietary Relational Data Model
-- Purpose: Complete data specification guide for data custodians to supply
--          the exact data points required by the PVASF Surveillance Engine.
--
-- ======================================================================================
-- FRAMEWORK MODULES & SPECIFICATION REFERENCE (PVASF_CORE_SPEC.md)
-- ======================================================================================
--  MODULE 1: Client KYC & Demat Account Registry (PVASF_CORE_SPEC §4 & §5.3)
--    * client_identity_master      : Legal entity KYC records (PAN, Entity Type, City, Risk Grade)
--    * client_demat_accounts       : Depository BO accounts, DP IDs, Joint holders, POA status
--
--  MODULE 2: Scrip Master & Daily Market Prices (PVASF_CORE_SPEC §1 & §2 - Shortlisting Metrics)
--    * daily_market_eod            : Consolidated OHLCV, Circuit Price Bands, Traded Value, 52W stats
--    * market_baseline_stats       : Rolling 180-day baseline statistics (Mean, Std Dev, 180D High)
--
--  MODULE 3: Participant Level Metrics - Identifying Suspects (PVASF_CORE_SPEC §4)
--    * participant_daily_trades    : LTP Contribution (§4.1), Volume Share (§4.2), Aggressive Orders
--
--  MODULE 4: Counterparty Concentration & Circular Trading (PVASF_CORE_SPEC §4.3)
--    * counterparty_trade_pairs    : Matched Buyer-Seller Pairs, Circular Trading Rings, Same-Broker Wash
--
--  MODULE 5: Shareholder Statistics (PVASF_CORE_SPEC §5.3)
--    * shareholding_summary        : Promoter %, Top 1% Public %, General Public Float %, Pledged Shares %
--    * large_shareholders_registry : Specific entity breakdown for Promoters and Top 1% Shareholders
--
--  MODULE 6: Corporate Announcements & Price Adjustments (PVASF_CORE_SPEC §2.1.1 & §5.2)
--    * corporate_events_feed       : Announcements for Bonus, Splits, Dividends, Board Meetings
--    * price_dilution_factors      : Historical dilution multipliers for split/bonus baseline adjustment
--
--  MODULE 7: Market Trading Calendar & Broker Totals (PVASF_CORE_SPEC §1 & §2)
--    * trading_session_calendar    : Trading days vs holidays for 15-day and 180-day rolling windows
--    * broker_daily_summary        : Broker-level daily volume and internal cross-trade totals
--
--  MODULE 8: Scrip Scoring, Alert Watchlist & Audit Trail (PVASF_CORE_SPEC §3 & §5)
--    * surveillance_alert_cases    : Scrip Risk Score, Shortlisted Watchlist, Investigation Dashboard
--    * portal_user_accounts        : System user authentication and Role-Based Access Control (RBAC)
--    * compliance_audit_logs       : Regulatory audit trail of officer investigations and mark-safe events
--
-- ======================================================================================
-- DATA REQUIREMENT SUMMARY (ALIGNED TO PVASF_CORE_SPEC.md)
-- ======================================================================================
--  Module Name                      | Target Table               | Frequency | PVASF Core Spec Metric
--  ---------------------------------+----------------------------+-----------+-------------------------------------
--  Scrip Master & Daily Market Data | daily_market_eod           | Daily EOD | §2.1 Price Rise, §2.4 Bands, §2.5 Highs
--  Historical Baseline Statistics   | market_baseline_stats      | Daily/Wk  | §2.2 Price Z-Score, §2.3 Volume Z-Score
--  Participant Trading Conduct      | participant_daily_trades   | Daily EOD | §4.1 LTP Contribution, §4.2 Volume Share
--  Counterparty Trading Pairs       | counterparty_trade_pairs   | Daily EOD | §4.3 Counterparty Concentration
--  Shareholder Statistics           | shareholding_summary       | Quarterly | §5.3 Shareholder Concentration
--  Large Shareholder Registry       | large_shareholders_registry| Quarterly | §5.3.3 Promoter & Top 1% Breakdown
--  Corporate Announcements          | corporate_events_feed      | Daily/AdH | §5.2 Announcements, §2.1 Dilution
--  Price Dilution Adjustment        | price_dilution_factors     | Ad-hoc    | §2.1.1 Baseline Price Normalization
--  Market Trading Calendar          | trading_session_calendar   | Annual/Mo | §1.2 & §2 15-Day / 180-Day Windows
--  Broker Member Summary            | broker_daily_summary       | Daily EOD | Member-level volume concentration
--  Client KYC Master Registry       | client_identity_master     | Monthly   | §4 & §5.3 Connected Group Tracking
--  Client Demat Account Master      | client_demat_accounts      | Monthly   | Depository BO accounts & POA links
-- ======================================================================================

PRAGMA foreign_keys = ON;

-- ======================================================================================
-- MODULE 1: Client KYC & Demat Account Registry (PVASF_CORE_SPEC §4 & §5.3)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 1.1: client_identity_master
-- Represents verified legal entities (Individual, Corporate, Promoter, FPI) trading on market.
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS client_identity_master (
    client_pan              VARCHAR(10)     NOT NULL PRIMARY KEY,
    client_legal_name       VARCHAR(250)    NOT NULL,
    entity_type             VARCHAR(30)     NOT NULL, -- 'INDIVIDUAL', 'CORPORATE', 'HUF', 'PROMOTER', 'FPI'
    account_state           VARCHAR(20)     NOT NULL DEFAULT 'ACTIVE', -- 'ACTIVE', 'SUSPENDED', 'DORMANT', 'CLOSED'
    residential_city        VARCHAR(100),
    registration_date       DATE            NOT NULL,
    risk_profile_grade      VARCHAR(10)     DEFAULT 'STANDARD' -- 'LOW', 'STANDARD', 'WATCHLIST', 'HIGH_RISK'
);

-- --------------------------------------------------------------------------------------
-- Table 1.2: client_demat_accounts
-- Depository beneficiary owner (BO) accounts linked to the legal entity PAN.
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS client_demat_accounts (
    account_id              INTEGER         PRIMARY KEY AUTOINCREMENT,
    client_pan              VARCHAR(10)     NOT NULL,
    depository_id           VARCHAR(16)     NOT NULL, -- NSDL / CDSL DP Registration Code
    beneficiary_acc_no      VARCHAR(20)     NOT NULL UNIQUE,
    account_open_date       DATE            NOT NULL,
    joint_holder_pan_2      VARCHAR(10),              -- Second Joint Account Holder (Connected entity)
    joint_holder_pan_3      VARCHAR(10),              -- Third Joint Account Holder
    is_poa_active           BOOLEAN         NOT NULL DEFAULT FALSE,
    bank_account_masked     VARCHAR(20),
    FOREIGN KEY (client_pan) REFERENCES client_identity_master (client_pan)
);

CREATE INDEX IF NOT EXISTS idx_demat_pan ON client_demat_accounts (client_pan);
CREATE INDEX IF NOT EXISTS idx_demat_joint2 ON client_demat_accounts (joint_holder_pan_2);

-- ======================================================================================
-- MODULE 2: Scrip Master & Daily Market Prices (PVASF_CORE_SPEC §1 & §2)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 2.1: daily_market_eod
-- Daily consolidated market data feeding Shortlisting Metrics: Price Rise (§2.1), Circuit Bands (§2.4), New Highs (§2.5)
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS daily_market_eod (
    record_id               INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                  VARCHAR(20)     NOT NULL,
    trade_date              DATE            NOT NULL,
    isin                    CHAR(12)        NOT NULL,
    company_name            VARCHAR(200)    NOT NULL DEFAULT '', -- Registered corporate entity name
    open_price              DECIMAL(15, 2)  NOT NULL,
    day_high_price          DECIMAL(15, 2)  NOT NULL,
    day_low_price           DECIMAL(15, 2)  NOT NULL,
    close_price             DECIMAL(15, 2)  NOT NULL, -- Official 30-min VWAP consolidated close
    total_traded_quantity   BIGINT          NOT NULL, -- Combined volume (NSE + BSE)
    total_traded_value      DECIMAL(20, 2)  NOT NULL, -- Combined traded value (NSE + BSE)
    upper_circuit_limit     DECIMAL(15, 2)  NOT NULL, -- Statutory daily upper price band
    lower_circuit_limit     DECIMAL(15, 2),           -- Statutory daily lower price band
    delivery_quantity       BIGINT,                   -- Delivery quantity for Screener Delivery %
    prev_close_price        DECIMAL(15, 2),           -- Previous day consolidated close price
    week_52_high_price      DECIMAL(15, 2),           -- Rolling 52-week highest traded price
    week_52_low_price       DECIMAL(15, 2),           -- Rolling 52-week lowest traded price
    base_price_180d         DECIMAL(15, 2),           -- [Optional inline baseline] T-180 closing price adjusted for splits
    baseline_volume_mean    DECIMAL(18, 2),           -- [Optional inline baseline] 180-day baseline mean daily volume
    baseline_volume_std     DECIMAL(18, 2),           -- [Optional inline baseline] 180-day baseline volume std
    CONSTRAINT uk_market_symbol_date UNIQUE (symbol, trade_date)
);

CREATE INDEX IF NOT EXISTS idx_market_sym_date ON daily_market_eod (symbol, trade_date);
CREATE INDEX IF NOT EXISTS idx_market_date ON daily_market_eod (trade_date);

-- --------------------------------------------------------------------------------------
-- Table 2.2: market_baseline_stats
-- Pre-calculated 180-day historical baseline metrics used for Z-score standardizations.
-- Provided for normalized enterprise database architectures.
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS market_baseline_stats (
    stat_id                 INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                  VARCHAR(20)     NOT NULL,
    trade_date              DATE            NOT NULL,
    base_price_180d         DECIMAL(15, 2)  NOT NULL, -- Closing price at T-180 (adjusted for splits)
    baseline_volume_mean    DECIMAL(18, 2)  NOT NULL, -- 180-day baseline mean daily volume (mu_V)
    baseline_volume_std     DECIMAL(18, 2)  NOT NULL, -- 180-day baseline volume standard deviation (sigma_V)
    return_mean_180d        DECIMAL(12, 6)  DEFAULT 0.0, -- 180-day baseline mean daily return (mu_R)
    return_std_180d         DECIMAL(12, 6)  DEFAULT 0.02, -- 180-day baseline return standard deviation (sigma_R)
    peak_high_180d          DECIMAL(15, 2),           -- 180-day rolling highest price peak
    FOREIGN KEY (symbol, trade_date) REFERENCES daily_market_eod (symbol, trade_date)
);

CREATE INDEX IF NOT EXISTS idx_baseline_sym_date ON market_baseline_stats (symbol, trade_date);

-- ======================================================================================
-- MODULE 3: Participant Level Metrics - Identifying Suspects (PVASF_CORE_SPEC §4)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 3.1: participant_daily_trades
-- Daily participant trade summaries for LTP Contribution (§4.1) and Volume Share (§4.2)
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS participant_daily_trades (
    trade_summary_id          INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    trade_date                DATE            NOT NULL,
    client_pan                VARCHAR(10)     NOT NULL,
    client_legal_name         VARCHAR(250),             -- Registered legal name from KYC records
    trading_member_id         VARCHAR(20),              -- Trading Member / Broker ID
    buy_quantity              BIGINT          NOT NULL DEFAULT 0,
    sell_quantity             BIGINT          NOT NULL DEFAULT 0,
    buy_turnover_value        DECIMAL(20, 2)  NOT NULL DEFAULT 0.00,
    sell_turnover_value       DECIMAL(20, 2)  NOT NULL DEFAULT 0.00,
    gross_positive_ltp_value  DECIMAL(20, 2)  NOT NULL DEFAULT 0.00, -- Buy orders lifting ask (+₹ price push)
    gross_negative_ltp_value  DECIMAL(20, 2)  NOT NULL DEFAULT 0.00, -- Sell orders hitting bid (-₹ price pull)
    same_broker_wash_quantity BIGINT          DEFAULT 0,             -- Quantity matched within same broker/account
    buy_trade_count           BIGINT          DEFAULT 0,             -- Number of executed buy trades
    sell_trade_count          BIGINT          DEFAULT 0,             -- Number of executed sell trades
    aggressor_buy_quantity    BIGINT          DEFAULT 0,             -- Buy volume executing as aggressive taker
    client_category           VARCHAR(30)     DEFAULT 'INDIVIDUAL',  -- 'INDIVIDUAL', 'CORPORATE', 'PROMOTER', 'HNI', 'FPI'
    CONSTRAINT uk_participant_sym_date_pan UNIQUE (symbol, trade_date, client_pan),
    FOREIGN KEY (client_pan) REFERENCES client_identity_master (client_pan)
);

CREATE INDEX IF NOT EXISTS idx_part_sym_date ON participant_daily_trades (symbol, trade_date);
CREATE INDEX IF NOT EXISTS idx_part_pan ON participant_daily_trades (client_pan);

-- ======================================================================================
-- MODULE 4: Counterparty Concentration & Circular Trading (PVASF_CORE_SPEC §4.3)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 4.1: counterparty_trade_pairs
-- Matched buyer-seller pairs for detecting Circular Trading Rings and Wash Trades (§4.3)
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS counterparty_trade_pairs (
    pair_match_id             INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    trade_date                DATE            NOT NULL,
    buyer_pan                 VARCHAR(10)     NOT NULL,
    buyer_legal_name          VARCHAR(250),             -- Buyer legal entity name from KYC records
    seller_pan                VARCHAR(10)     NOT NULL,
    seller_legal_name         VARCHAR(250),             -- Seller legal entity name from KYC records
    buyer_tm_id               VARCHAR(20),
    seller_tm_id              VARCHAR(20),
    matched_quantity          BIGINT          NOT NULL,
    matched_turnover_value    DECIMAL(20, 2)  NOT NULL,
    pairwise_ltp_push_value   DECIMAL(15, 2)  DEFAULT 0.00, -- Gross upward price push contributed by trades between pair (Logic 1)
    pairwise_ltp_push_value_logic_2 DECIMAL(15, 2) DEFAULT 0.00, -- Depth sweep LTP push value (Logic 2)
    reverse_matched_quantity  BIGINT          DEFAULT 0,             -- Volume traded in reverse direction Seller -> Buyer (for RTR)
    is_same_broker_wash       BOOLEAN         NOT NULL DEFAULT FALSE, -- TRUE if buyer_tm_id == seller_tm_id
    algo_execution_flag       SMALLINT        DEFAULT 0,             -- 0=Manual, 1=Algo/HFT, 2=DMA
    FOREIGN KEY (buyer_pan) REFERENCES client_identity_master (client_pan),
    FOREIGN KEY (seller_pan) REFERENCES client_identity_master (client_pan)
);

CREATE INDEX IF NOT EXISTS idx_cpty_sym_date ON counterparty_trade_pairs (symbol, trade_date);
CREATE INDEX IF NOT EXISTS idx_cpty_buyer ON counterparty_trade_pairs (buyer_pan);
CREATE INDEX IF NOT EXISTS idx_cpty_seller ON counterparty_trade_pairs (seller_pan);

-- ======================================================================================
-- MODULE 5: Shareholder Statistics (PVASF_CORE_SPEC §5.3)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 5.1: shareholding_summary
-- Quarterly ownership structure for Promoter & Top 1% concentration analysis (§5.3)
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS shareholding_summary (
    filing_id                 INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    quarter_code              VARCHAR(10)     NOT NULL, -- 'Q126', 'Q226', 'Q326', 'Q426'
    filing_date               DATE            NOT NULL,
    category_type             VARCHAR(40)     NOT NULL, -- 'PROMOTER_GROUP', 'TOP_1_PCT_PUBLIC', 'GENERAL_PUBLIC_FLOAT'
    total_shares_count        BIGINT          NOT NULL,
    holding_percentage        DECIMAL(6, 2)   NOT NULL,
    pledged_shares_percentage DECIMAL(6, 2)   DEFAULT 0.00,
    locked_in_shares_percentage DECIMAL(6, 2)   DEFAULT 0.00, -- Pre-IPO or Promoter statutory lock-in
    unique_holding_pans       INTEGER,
    avg_daily_trading_pans    INTEGER         DEFAULT 0, -- Average unique trading PAN count per day
    CONSTRAINT uk_shldng_sym_qtr_cat UNIQUE (symbol, quarter_code, category_type)
);

CREATE INDEX IF NOT EXISTS idx_shldng_sym_date ON shareholding_summary (symbol, filing_date);

-- --------------------------------------------------------------------------------------
-- Table 5.2: large_shareholders_registry
-- Specific entity breakdown for Promoters and Top 1% public institutional/HNI holders.
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS large_shareholders_registry (
    record_id                 INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    quarter_code              VARCHAR(10)     NOT NULL,
    holder_pan                VARCHAR(10)     NOT NULL,
    holder_legal_name         VARCHAR(250)    NOT NULL,
    holder_category           VARCHAR(30)     NOT NULL, -- 'PROMOTER', 'INSTITUTIONAL_DII', 'INSTITUTIONAL_FPI', 'PUBLIC_INDIVIDUAL'
    shares_held               BIGINT          NOT NULL,
    holding_percentage        DECIMAL(6, 2)   NOT NULL,
    pledged_shares_count      BIGINT          DEFAULT 0,
    FOREIGN KEY (holder_pan) REFERENCES client_identity_master (client_pan)
);

CREATE INDEX IF NOT EXISTS idx_large_shldr_sym_qtr ON large_shareholders_registry (symbol, quarter_code);

-- ======================================================================================
-- MODULE 6: Corporate Announcements & Price Adjustments (PVASF_CORE_SPEC §2.1.1 & §5.2)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 6.1: corporate_events_feed
-- Corporate announcements for baseline price normalization across splits and bonuses (§2.1.1 & §5.2)
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS corporate_events_feed (
    event_id                  INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    isin                      CHAR(12)        NOT NULL,
    action_category           VARCHAR(40)     NOT NULL, -- 'BONUS', 'SPLIT', 'DIVIDEND', 'RIGHTS', 'BOARD_MEETING', 'AGM'
    announcement_purpose      VARCHAR(500)    NOT NULL,
    announcement_date         DATE            NOT NULL,
    ex_date                   DATE,
    record_date               DATE,
    ratio_or_value            VARCHAR(50),              -- Execution ratio or dividend amount (e.g. '1:1', 'INR 4.50/sh')
    dilution_factor           DECIMAL(8, 6)   DEFAULT 1.000000 -- Price adjustment multiplier (e.g. 0.500000 for 1:1 bonus)
);

CREATE INDEX IF NOT EXISTS idx_corp_sym_date ON corporate_events_feed (symbol, announcement_date);

-- --------------------------------------------------------------------------------------
-- Table 6.2: price_dilution_factors
-- Multiplicative adjustment factors used to normalize historical baseline prices ($T-180$).
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS price_dilution_factors (
    factor_id                 INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    split_multiplier          DECIMAL(10, 6)  NOT NULL, -- e.g., 0.50 for 1:1 bonus, 0.10 for 10:1 split
    valid_from_date           DATE            NOT NULL,
    valid_thru_date           DATE            NOT NULL DEFAULT '9999-12-31'
);

CREATE INDEX IF NOT EXISTS idx_dilution_sym ON price_dilution_factors (symbol, valid_from_date);

-- ======================================================================================
-- MODULE 7: Market Trading Calendar & Broker Totals (PVASF_CORE_SPEC §1 & §2)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 7.1: trading_session_calendar
-- Trading days and market holidays for rolling 15-day and 180-day window counting (§1.2 & §2)
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS trading_session_calendar (
    calendar_date             DATE            PRIMARY KEY,
    is_trading_day            BOOLEAN         NOT NULL, -- TRUE if markets open; FALSE if holiday/weekend
    holiday_name              VARCHAR(100),
    is_special_auction        BOOLEAN         NOT NULL DEFAULT FALSE -- e.g., Diwali Muhurat Trading
);

-- --------------------------------------------------------------------------------------
-- Table 7.2: broker_daily_summary
-- Daily volume and internal cross volume aggregated by Trading Member (Broker).
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS broker_daily_summary (
    broker_summary_id         INTEGER         PRIMARY KEY AUTOINCREMENT,
    trading_member_id         VARCHAR(20)     NOT NULL,
    trading_member_name       VARCHAR(250)    NOT NULL,
    symbol                    VARCHAR(20)     NOT NULL,
    trade_date                DATE            NOT NULL,
    total_buy_volume          BIGINT          NOT NULL DEFAULT 0,
    total_sell_volume         BIGINT          NOT NULL DEFAULT 0,
    same_broker_wash_volume   BIGINT          NOT NULL DEFAULT 0,
    total_turnover_value      DECIMAL(20, 2)  NOT NULL DEFAULT 0.00,
    CONSTRAINT uk_broker_sym_date UNIQUE (trading_member_id, symbol, trade_date)
);

-- ======================================================================================
-- MODULE 8: Scrip Scoring, Alert Watchlist & Audit Trail (PVASF_CORE_SPEC §3 & §5)
-- ======================================================================================

-- --------------------------------------------------------------------------------------
-- Table 8.1: surveillance_alert_cases
-- System-generated alert cases with composite risk scores and investigation workflows.
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS surveillance_alert_cases (
    case_reference_id         INTEGER         PRIMARY KEY AUTOINCREMENT,
    symbol                    VARCHAR(20)     NOT NULL,
    observation_date          DATE            NOT NULL,
    composite_risk_score      DECIMAL(5, 2)   NOT NULL, -- Score between 0.00 and 100.00
    alert_severity_level      VARCHAR(15)     NOT NULL, -- 'LOW', 'MEDIUM', 'HIGH'
    surveillance_status       VARCHAR(20)     NOT NULL DEFAULT 'ACTIVE', -- 'ACTIVE', 'SAFE', 'ESCALATED', 'CLOSED'
    metric_price_rise_pct     DECIMAL(8, 2)   NOT NULL,
    metric_price_zscore       DECIMAL(6, 2)   NOT NULL,
    metric_volume_zscore      DECIMAL(6, 2)   NOT NULL,
    metric_band_hit_days      INTEGER         NOT NULL,
    metric_new_high_days      INTEGER         NOT NULL,
    assigned_officer          VARCHAR(50),
    investigation_notes       TEXT,
    last_updated_time         TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_alert_sym_date UNIQUE (symbol, observation_date)
);

-- --------------------------------------------------------------------------------------
-- Table 8.2: portal_user_accounts
-- User authentication and Role-Based Access Control (Admin, Analyst, Viewer).
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS portal_user_accounts (
    user_id                   INTEGER         PRIMARY KEY AUTOINCREMENT,
    username                  VARCHAR(50)     NOT NULL UNIQUE,
    email                     VARCHAR(100)    NOT NULL UNIQUE,
    full_name                 VARCHAR(100)    NOT NULL DEFAULT '',
    department                VARCHAR(100)    NOT NULL DEFAULT 'Market Conduct',
    password_hash             VARCHAR(255)    NOT NULL,
    assigned_role             VARCHAR(20)     NOT NULL DEFAULT 'Viewer', -- 'Admin', 'Analyst', 'Viewer'
    is_account_active         BOOLEAN         NOT NULL DEFAULT TRUE,
    created_timestamp         TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
    last_login_at             TIMESTAMP
);

-- --------------------------------------------------------------------------------------
-- Table 8.3: compliance_audit_logs
-- Immutable tamper-evident audit trail recording all user actions and workflow status changes.
-- --------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS compliance_audit_logs (
    log_id                    INTEGER         PRIMARY KEY AUTOINCREMENT,
    log_timestamp             TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    username                  VARCHAR(50)     NOT NULL,
    role                      VARCHAR(20)     NOT NULL DEFAULT 'Analyst',
    action_code               VARCHAR(100)    NOT NULL, -- 'MARK_SAFE', 'RECALIBRATE_MODEL', 'EXPORT_REPORT'
    target_entity             VARCHAR(50),              -- e.g. Stock symbol or Config key
    action_narrative          TEXT            NOT NULL,
    client_ip_address         VARCHAR(45)
);

CREATE INDEX IF NOT EXISTS idx_audit_sym ON compliance_audit_logs (target_entity);
CREATE INDEX IF NOT EXISTS idx_audit_time ON compliance_audit_logs (log_timestamp);


-- ======================================================================================
-- ZERO-MOCK DATA INTEGRITY POLICY
-- All 15 relational tables are populated exclusively through production ingestion pipelines
-- (scripts/ingest_*.py) from genuine exchange and depository feeds.
-- Master DDL defines clean schema structures, constraints, indexes, and analytical views
-- with zero bundled synthetic records or fake client entities.
-- ======================================================================================

-- ======================================================================================
-- ANALYTICAL SURVEILLANCE VIEWS
-- ======================================================================================

CREATE VIEW IF NOT EXISTS v_daily_surveillance_summary AS
SELECT 
    d.symbol,
    d.trade_date,
    d.close_price,
    d.prev_close_price,
    ROUND(((d.close_price - COALESCE(d.prev_close_price, d.close_price)) / NULLIF(d.prev_close_price, 0)) * 100.0, 2) AS price_change_pct,
    d.total_traded_quantity,
    d.total_traded_value,
    d.upper_circuit_limit,
    d.lower_circuit_limit,
    CASE WHEN d.close_price >= d.upper_circuit_limit THEN 1 ELSE 0 END AS is_upper_circuit_hit,
    d.baseline_volume_mean,
    d.baseline_volume_std
FROM daily_market_eod d;

CREATE VIEW IF NOT EXISTS v_participant_conduct_ranking AS
SELECT 
    p.symbol,
    p.trade_date,
    p.client_pan,
    p.client_legal_name,
    p.trading_member_id,
    p.buy_quantity,
    p.sell_quantity,
    p.buy_turnover_value,
    p.sell_turnover_value,
    p.gross_positive_ltp_value,
    p.gross_negative_ltp_value,
    (p.gross_positive_ltp_value - p.gross_negative_ltp_value) AS net_ltp_impact,
    p.same_broker_wash_quantity,
    p.client_category
FROM participant_daily_trades p;

CREATE VIEW IF NOT EXISTS v_counterparty_concentration AS
SELECT 
    c.symbol,
    c.trade_date,
    c.buyer_pan,
    c.buyer_legal_name,
    c.seller_pan,
    c.seller_legal_name,
    c.buyer_tm_id,
    c.seller_tm_id,
    c.matched_quantity,
    c.matched_turnover_value,
    c.pairwise_ltp_push_value,
    c.is_same_broker_wash,
    c.algo_execution_flag
FROM counterparty_trade_pairs c;

-- ======================================================================================
-- END OF SCHEMA
-- ======================================================================================

