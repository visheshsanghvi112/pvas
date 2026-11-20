import io
import os
import sys
import json
import re
import ast
import hashlib
import logging
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional, cast
import numpy as np
import pandas as pd

logger = logging.getLogger("pvasf.surveillance")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

CONFIG_PATH = os.path.join(ROOT_DIR, "backend", "db", "model_config.json")
CACHE_DIR = os.path.join(ROOT_DIR, "backend", "data", ".cache_summaries")
CACHE_VERSION = "v2"

from pv_alert_surveillance import (
    SurveillanceConfig,
    SurveillanceEngine,
    clean_historical_data,
    MarketMetricsResult,
    ParticipantAuditResult
)
from backend.services.market_calendar_service import MarketCalendarService

# Core company metadata is dynamically queried from daily_market_eod


class EODSurveillanceService:
    """
    Enterprise EOD Surveillance Service.
    
    Coordinates the Price-Volume Alert Surveillance Framework (PVASF) across:
      1. Market Data Extraction: Queries daily_market_eod with rolling 180-day baseline
         and 15-day evaluation windows.
      2. Scoring & Anomaly Detection: Drives SurveillanceEngine to evaluate Price Rise,
         Price Z-Score, Volume Z-Score, Upper Circuit Persistence, and 180D New Highs.
      3. Participant Conduct Auditing: Queries participant_daily_trades & counterparty_trade_pairs
         to calculate net LTP contributions, volume dominance, counterparty rings, and PnL.
      4. Shareholder & Governance Analytics: Queries shareholding_summary, large_shareholders_registry,
         and corporate_events_feed for ownership concentration and corporate announcements.
    """
    current_df: pd.DataFrame
    current_trades_df: pd.DataFrame
    current_pairs_df: Optional[pd.DataFrame]

    def __init__(self):
        self.config = SurveillanceConfig()
        self._load_persisted_config()
        self.engine = SurveillanceEngine(self.config)
        self.calendar = MarketCalendarService()
        self._summary_cache: OrderedDict[str, List[Dict[str, Any]]] = OrderedDict()
        self._cached_trading_dates: Optional[List[str]] = None
        
        # Load genuine EOD pricing archives from daily_market_eod
        db_df = self._load_db_eod()
        self.current_df = db_df if db_df is not None else pd.DataFrame()
        self._ticker_set = set(self.current_df["Ticker"].unique()) if not self.current_df.empty else set()

        # Load genuine participant trade logs from participant_daily_trades
        db_trades = self._load_db_trades()
        self.current_trades_df = db_trades if db_trades is not None else pd.DataFrame()

        # Load genuine bilateral trade matches from counterparty_trade_pairs
        self.current_pairs_df = self._load_db_pairs()

        # Pre-warm recent trading dates in background daemon thread
        import threading
        threading.Thread(target=self._prewarm_recent_dates, daemon=True).start()

    def _prewarm_recent_dates(self) -> None:
        """Pre-warms the top 10 most recent trading sessions so date switching is instantaneous."""
        try:
            dates = self.get_available_trading_dates()
            for d in dates[:10]:
                self.get_scrips_summary(as_of_date=d)
        except Exception:
            pass

    def _load_persisted_config(self) -> None:
        """Loads model weights and risk threshold from disk or latest compliance audit log."""
        try:
            if os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "r") as f:
                    data = json.load(f)
                    if "weights" in data and isinstance(data["weights"], dict):
                        for k, v in data["weights"].items():
                            if k in self.config.weights:
                                self.config.weights[k] = float(v)
                    if "threshold" in data and data["threshold"] is not None:
                        self.config.threshold = float(data["threshold"])
                    return
        except Exception as e:
            logger.warning(f"Failed to load config from {CONFIG_PATH}: {e}")

        # Fallback: check SQLite compliance_audit_logs for most recent UPDATE_MODEL_WEIGHTS record
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import SysAuditLog
            db = SessionLocal()
            try:
                log = db.query(SysAuditLog).filter(
                    SysAuditLog.action == "UPDATE_MODEL_WEIGHTS"
                ).order_by(SysAuditLog.id.desc()).first()
                if log and log.details:
                    thresh_match = re.search(r"thresholds?\s*\(([\d\.]+)\)", log.details)
                    if thresh_match:
                        self.config.threshold = float(thresh_match.group(1))
                    weights_match = re.search(r"model weights\s*\((\{.*?\})\)", log.details)
                    if weights_match:
                        parsed_w = ast.literal_eval(weights_match.group(1))
                        if isinstance(parsed_w, dict):
                            for k, v in parsed_w.items():
                                if k in self.config.weights:
                                    self.config.weights[k] = float(v)
                    self._save_persisted_config()
            finally:
                db.close()
        except Exception as e:
            logger.warning(f"Audit log config recovery error: {e}")

    def _save_persisted_config(self) -> None:
        """Persists current weights and threshold to disk."""
        try:
            os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
            payload = {
                "weights": self.config.weights,
                "threshold": self.config.threshold,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            with open(CONFIG_PATH, "w") as f:
                json.dump(payload, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to write {CONFIG_PATH}: {e}")

    def _load_db_eod(self) -> Optional[pd.DataFrame]:
        """Loads EOD OHLCV data directly from daily_market_eod with true dynamic price bands."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import DailyMarketEod

            db = SessionLocal()
            q = db.query(
                DailyMarketEod.symbol.label("Ticker"),
                DailyMarketEod.trade_date.label("Date"),
                DailyMarketEod.open_price.label("Open"),
                DailyMarketEod.day_high_price.label("High"),
                DailyMarketEod.day_low_price.label("Low"),
                DailyMarketEod.close_price.label("Close"),
                DailyMarketEod.prev_close_price.label("PrevClose"),
                DailyMarketEod.upper_circuit_limit.label("UpperCircuitLimit"),
                DailyMarketEod.lower_circuit_limit.label("LowerCircuitLimit"),
                DailyMarketEod.total_traded_quantity.label("Volume"),
                DailyMarketEod.company_name.label("CompanyName"),
                DailyMarketEod.isin.label("ISIN"),
                DailyMarketEod.delivery_quantity.label("DeliveryQuantity")
            ).order_by(DailyMarketEod.symbol, DailyMarketEod.trade_date)

            df = pd.read_sql(q.statement, db.bind)
            if not df.empty and len(df) > 10:
                df = self._assign_empirical_band(df)
                cleaned = clean_historical_data(df)
                if not cleaned.empty and "Date" in cleaned.columns:
                    cleaned["DateStr"] = cleaned["Date"].astype(str).str[:10]
                return cleaned
        except Exception as e:
            logger.error(f"DB EOD load error: {e}")
        finally:
            if db:
                db.close()
        return None

    @staticmethod
    def _parse_cutoff_date(as_of_date: Optional[str]):
        """Parses YYYY-MM-DD observation date string into a datetime.date object, or returns None."""
        if not as_of_date:
            return None
        try:
            return datetime.strptime(str(as_of_date)[:10], "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _assign_empirical_band(df: pd.DataFrame) -> pd.DataFrame:
        """Computes daily regulatory Band from UpperCircuitLimit/PrevClose; leaves missing values as NaN so quantile estimation applies."""
        upper = pd.to_numeric(df["UpperCircuitLimit"], errors="coerce")
        prev_c = pd.to_numeric(df["PrevClose"], errors="coerce")
        valid = (prev_c > 0) & (upper > 0)
        df["Band"] = np.nan
        df.loc[valid, "Band"] = (upper[valid] - prev_c[valid]) / prev_c[valid]
        return df

    def _load_single_ticker_eod(self, ticker: str) -> Optional[pd.DataFrame]:
        """Loads EOD OHLCV data for a specific ticker directly from daily_market_eod using indexed symbol."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import DailyMarketEod

            db = SessionLocal()
            q = db.query(
                DailyMarketEod.symbol.label("Ticker"),
                DailyMarketEod.trade_date.label("Date"),
                DailyMarketEod.open_price.label("Open"),
                DailyMarketEod.day_high_price.label("High"),
                DailyMarketEod.day_low_price.label("Low"),
                DailyMarketEod.close_price.label("Close"),
                DailyMarketEod.prev_close_price.label("PrevClose"),
                DailyMarketEod.upper_circuit_limit.label("UpperCircuitLimit"),
                DailyMarketEod.lower_circuit_limit.label("LowerCircuitLimit"),
                DailyMarketEod.total_traded_quantity.label("Volume"),
                DailyMarketEod.company_name.label("CompanyName"),
                DailyMarketEod.isin.label("ISIN"),
                DailyMarketEod.delivery_quantity.label("DeliveryQuantity")
            ).filter(DailyMarketEod.symbol == ticker).order_by(DailyMarketEod.trade_date)

            df = pd.read_sql(q.statement, db.bind)
            if not df.empty:
                df = self._assign_empirical_band(df)
                cleaned = clean_historical_data(df)
                if not cleaned.empty and "Date" in cleaned.columns:
                    cleaned["DateStr"] = cleaned["Date"].astype(str).str[:10]
                return cleaned
        except Exception as e:
            logger.error(f"DB single EOD load error for {ticker}: {e}")
        finally:
            if db:
                db.close()
        return None

    def _load_all_dilution_factors(self, as_of_date: Optional[str] = None) -> Dict[str, float]:
        """Loads active dilution factors from database, scoped by observation date when provided."""
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import PriceDilutionFactor
            db = SessionLocal()
            try:
                q = db.query(PriceDilutionFactor)
                cutoff = self._parse_cutoff_date(as_of_date)
                if cutoff is not None:
                    q = q.filter(
                        PriceDilutionFactor.valid_from_date <= cutoff,
                        PriceDilutionFactor.valid_thru_date >= cutoff,
                    )
                recs = q.order_by(PriceDilutionFactor.valid_from_date.desc()).all()
                factors: Dict[str, float] = {}
                for r in recs:
                    if r.split_multiplier is not None and r.symbol not in factors:
                        factors[r.symbol] = float(r.split_multiplier)
                return factors
            finally:
                db.close()
        except Exception:
            return {}

    def _get_dilution_multiplier(self, ticker: str, as_of_date: Optional[str] = None) -> float:
        """Returns the split/bonus dilution multiplier for ticker valid as of observation date, defaulting to 1.0."""
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import PriceDilutionFactor
            db = SessionLocal()
            try:
                q = db.query(PriceDilutionFactor).filter(PriceDilutionFactor.symbol == ticker)
                cutoff = self._parse_cutoff_date(as_of_date)
                if cutoff is not None:
                    q = q.filter(PriceDilutionFactor.valid_from_date <= cutoff, PriceDilutionFactor.valid_thru_date >= cutoff)
                rec = q.order_by(PriceDilutionFactor.valid_from_date.desc()).first()
                if rec and rec.split_multiplier is not None:
                    return float(rec.split_multiplier)
            finally:
                db.close()
        except Exception:
            pass
        return 1.0

    def _load_db_trades(self) -> Optional[pd.DataFrame]:
        """Loads genuine participant daily trades and LTP contributions directly from participant_daily_trades."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import ParticipantDailyTrade

            db = SessionLocal()
            q_clnt = db.query(
                ParticipantDailyTrade.symbol.label("Ticker"),
                ParticipantDailyTrade.trade_date.label("Date"),
                ParticipantDailyTrade.client_pan.label("PAN"),
                ParticipantDailyTrade.client_legal_name.label("ClientName"),
                ParticipantDailyTrade.client_category.label("ClientCategory"),
                ParticipantDailyTrade.trading_member_id.label("TradingMemberId"),
                ParticipantDailyTrade.buy_quantity.label("BuyVolume"),
                ParticipantDailyTrade.sell_quantity.label("SellVolume"),
                ParticipantDailyTrade.buy_turnover_value.label("BuyValue"),
                ParticipantDailyTrade.sell_turnover_value.label("SellValue"),
                ParticipantDailyTrade.gross_positive_ltp_value.label("PosContVal"),
                ParticipantDailyTrade.gross_negative_ltp_value.label("NegContVal"),
            )

            df = pd.read_sql(q_clnt.statement, db.bind)
            if not df.empty:
                pos = df["PosContVal"].astype(float).fillna(0.0)
                neg = df["NegContVal"].astype(float).fillna(0.0)
                df["PosContVal"] = pos
                df["NegContVal"] = neg
                df["LTPContribution"] = pos - neg
                df["CounterpartyPAN"] = "UNKNOWN"
                return df
        except Exception as e:
            logger.error(f"DB trades load error: {e}")
        finally:
            if db:
                db.close()
        return None

    def _load_db_pairs(self) -> Optional[pd.DataFrame]:
        """Loads genuine bilateral counterparty trades directly from counterparty_trade_pairs."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import CounterpartyTradePair

            db = SessionLocal()
            q_pair = db.query(
                CounterpartyTradePair.symbol.label("symbol"),
                CounterpartyTradePair.trade_date.label("trade_date"),
                CounterpartyTradePair.buyer_pan.label("buyer_pan"),
                CounterpartyTradePair.buyer_legal_name.label("buyer_legal_name"),
                CounterpartyTradePair.seller_pan.label("seller_pan"),
                CounterpartyTradePair.seller_legal_name.label("seller_legal_name"),
                CounterpartyTradePair.buyer_tm_id.label("buyer_tm_id"),
                CounterpartyTradePair.seller_tm_id.label("seller_tm_id"),
                CounterpartyTradePair.matched_quantity.label("matched_quantity"),
                CounterpartyTradePair.matched_turnover_value.label("matched_turnover_value"),
                CounterpartyTradePair.pairwise_ltp_push_value.label("pairwise_ltp_push_value"),
                CounterpartyTradePair.pairwise_ltp_push_value_logic_2.label("pairwise_ltp_push_value_logic_2"),
                CounterpartyTradePair.reverse_matched_quantity.label("reverse_matched_quantity"),
                CounterpartyTradePair.is_same_broker_wash.label("is_same_broker_wash"),
            )

            df = pd.read_sql(q_pair.statement, db.bind)
            if not df.empty:
                return df
        except Exception as e:
            logger.error(f"DB pairs load error: {e}")
        finally:
            if db:
                db.close()
        return None



    def _invalidate_caches(self, clear_dates: bool = False) -> None:
        """Clears in-memory and persistent disk summary caches (and optionally trading date cache)."""
        if hasattr(self, "_summary_cache"):
            self._summary_cache.clear()
        if clear_dates:
            self._cached_trading_dates = None
        try:
            if os.path.isdir(CACHE_DIR):
                for fname in os.listdir(CACHE_DIR):
                    if fname.endswith(".json"):
                        os.remove(os.path.join(CACHE_DIR, fname))
        except Exception as e:
            logger.warning(f"Failed to clear disk cache: {e}")

    def update_weights(self, weights: Dict[str, float], threshold: Optional[float] = None) -> SurveillanceConfig:
        """Dynamically updates scoring weights w1..w5 and risk score threshold, persisting to disk."""
        for k, v in weights.items():
            if k in self.config.weights:
                self.config.weights[k] = float(v)
        if threshold is not None:
            self.config.threshold = float(threshold)
        self._save_persisted_config()
        self.engine = SurveillanceEngine(self.config)
        self._invalidate_caches(clear_dates=False)
        return self.config

    def get_available_trading_dates(self) -> List[str]:
        """Returns sorted list of distinct, valid OPEN market trading dates (YYYY-MM-DD)."""
        if hasattr(self, "_cached_trading_dates") and self._cached_trading_dates is not None:
            return self._cached_trading_dates

        dates: List[Any] = []
        if hasattr(self, "current_df") and self.current_df is not None and not self.current_df.empty:
            dates = self.current_df["Date"].unique().tolist()
        else:
            db = None
            try:
                from backend.db.database import SessionLocal
                from backend.db.models import DailyMarketEod
                db = SessionLocal()
                dates = [r[0] for r in db.query(DailyMarketEod.trade_date).distinct().order_by(DailyMarketEod.trade_date.desc()).all()]
            except Exception as e:
                logger.error(f"DB dates error: {e}")
                dates = []
            finally:
                if db:
                    db.close()

        if not dates:
            return []
        
        # Get raw dates from the data presence
        formatted_dates = []
        for d in dates:
            if isinstance(d, (datetime, pd.Timestamp)):
                formatted_dates.append(d.strftime("%Y-%m-%d"))
            elif hasattr(d, "isoformat"):
                formatted_dates.append(d.isoformat())
            else:
                formatted_dates.append(str(d)[:10])
                
        # Use authoritative calendar to only yield OPEN sessions
        valid_trading_days = []
        for d in formatted_dates:
            if self.calendar.is_market_open(d, market="NSE"):
                valid_trading_days.append(d)
                
        res = sorted(list(set(valid_trading_days)), reverse=True)
        if res:
            self._cached_trading_dates = res
        return res

    def get_watchlist(self, as_of_date: Optional[str] = None, window_days: int = 15, exchange: str = "ALL") -> List[Dict[str, Any]]:
        """Returns shortlisted scrips violating risk threshold according to Section 3 of PVASF_CORE_SPEC."""
        scrips = self.get_scrips_summary(as_of_date=as_of_date, window_days=window_days, exchange=exchange)
        return [s for s in scrips if s["watchlist"]]

    def _resolve_observation_date(self, as_of_date: Optional[str]) -> Optional[str]:
        """Resolves and clamps/snaps an observation date consistently across list and detail endpoints."""
        avail = self.get_available_trading_dates()
        resolved_date = as_of_date
        if resolved_date:
            try:
                datetime.strptime(resolved_date, "%Y-%m-%d")
                if avail:
                    if resolved_date >= avail[0]:
                        return avail[0]
                    if resolved_date <= avail[-1]:
                        return avail[-1]
                    return next((d for d in avail if d <= resolved_date), avail[0])
                while not self.calendar.is_market_open(resolved_date) and resolved_date > "2020-01-01":
                    dt_obj = datetime.strptime(resolved_date, "%Y-%m-%d")
                    resolved_date = (dt_obj - timedelta(days=1)).strftime("%Y-%m-%d")
                return resolved_date
            except (ValueError, TypeError):
                return avail[0] if avail else None
        return avail[0] if avail else None

    @staticmethod
    def _select_prior_quarter(
        ordered_quarters: List[str],
        filing_dates: Dict[str, Any],
        cutoff_date: Optional[Any] = None,
    ) -> Optional[str]:
        """Selects the prior quarter closest to T-180 days from cutoff or latest filing."""
        if len(ordered_quarters) <= 1:
            return None
        anchor = cutoff_date if cutoff_date is not None else filing_dates.get(ordered_quarters[0])
        candidates = ordered_quarters[1:]
        if anchor is None:
            return candidates[0]
        target_180 = anchor - timedelta(days=180)
        dated = [(q, filing_dates[q]) for q in candidates if filing_dates.get(q) is not None]
        if not dated:
            return candidates[0]
        return min(dated, key=lambda item: abs((item[1] - target_180).days))[0]

    def _risk_and_status(self, score: float) -> tuple[str, str]:
        thresh = self.config.threshold
        if score >= thresh:
            return "High", "Open"
        med_thresh = max(10.0, round(thresh * 0.6))
        if score >= med_thresh:
            return "Medium", "Under review"
        return "Low", "Normal"

    def get_scrips_summary(self, as_of_date: Optional[str] = None, window_days: int = 15, exchange: str = "ALL") -> List[Dict[str, Any]]:
        """Calculates surveillance metrics for all scrips as of a specific EOD observation date."""
        if not hasattr(self, "current_df") or self.current_df is None or self.current_df.empty:
            db_df = self._load_db_eod()
            if db_df is not None and not db_df.empty:
                self.current_df = db_df
                self._ticker_set = set(self.current_df["Ticker"].unique())

        df_source = self.current_df

        # Resolve observation date upfront to enable unified caching across None / "" / exact dates
        resolved_date = self._resolve_observation_date(as_of_date)

        eff_window = max(1, int(window_days or self.config.recent_days))

        # Check in-memory summary cache for instant sub-millisecond repeat responses
        weights_tuple = tuple(sorted(self.config.weights.items()))
        cache_key = f"{CACHE_VERSION}_{resolved_date}_{eff_window}_{exchange}_{self.config.threshold}_{weights_tuple}"
        if hasattr(self, "_summary_cache") and cache_key in self._summary_cache:
            self._summary_cache.move_to_end(cache_key)
            return self._summary_cache[cache_key]

        # Check persistent disk cache for instant sub-millisecond cold hits
        disk_cache_file: Optional[str] = None
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            key_hash = hashlib.md5(cache_key.encode("utf-8")).hexdigest()
            disk_cache_file = os.path.join(CACHE_DIR, f"{key_hash}.json")
            if os.path.exists(disk_cache_file):
                with open(disk_cache_file, "r") as f:
                    cached_results = json.load(f)
                if isinstance(cached_results, list) and len(cached_results) > 0:
                    if hasattr(self, "_summary_cache"):
                        self._summary_cache[cache_key] = cached_results
                    return cached_results
        except Exception:
            disk_cache_file = None

        if resolved_date:
            if "DateStr" not in df_source.columns:
                df_source["DateStr"] = df_source["Date"].astype(str).str[:10]
            df_source = df_source[df_source["DateStr"] <= resolved_date]

        # Pre-group by ticker once into a dictionary for O(1) instant access (10x faster)
        # Note: df_source is pre-sorted by (symbol, trade_date) from SQLite load, so df_raw is strictly chronological
        grouped_tickers = dict(tuple(df_source.groupby("Ticker", sort=False)))
        dilutions = self._load_all_dilution_factors(resolved_date)
        min_required = eff_window + 5
        results = []

        for ticker, df_raw in grouped_tickers.items():
            if len(df_raw) < min_required:
                continue
                
            try:
                dilution_mult = dilutions.get(ticker, 1.0)
                metrics: MarketMetricsResult = self.engine.calculate_core_metrics(
                    ticker, df_raw, dilution_multiplier=dilution_mult, recent_days=eff_window
                )
                t180_idx = max(0, len(df_raw) - min(181, len(df_raw)))
                start_p = float(df_raw["Close"].iloc[t180_idx])
                safe_start_p = start_p * dilution_mult if start_p > 0 else 0.0
                end_p = float(df_raw["Close"].iloc[-1])
                change_pct = float(((end_p - safe_start_p) / safe_start_p) * 100) if safe_start_p > 0 else 0.0
                
                company_name = str(df_raw["CompanyName"].iloc[-1]) if "CompanyName" in df_raw.columns and pd.notna(df_raw["CompanyName"].iloc[-1]) and str(df_raw["CompanyName"].iloc[-1]).strip() != "" else f"{ticker} Ltd"
                isin_code = str(df_raw["ISIN"].iloc[-1]) if "ISIN" in df_raw.columns and pd.notna(df_raw["ISIN"].iloc[-1]) and str(df_raw["ISIN"].iloc[-1]).strip() != "" else "—"
                risk, status = self._risk_and_status(metrics.final_score)

                # Determine exchange-adjusted metrics directly from calibrated engine
                effective_score = metrics.final_score
                effective_vol_z = metrics.volume_z
                effective_price_z = metrics.price_z
                effective_price_rise = metrics.price_rise_pct
                effective_band_hits = metrics.band_hit_days
                effective_high_days = metrics.new_high_days

                venue_trigger = None

                # 2. Data Quality / Feed Issue Detection
                data_quality_flags = []
                if resolved_date:
                    latest_available = df_raw["DateStr"].iloc[-1] if not df_raw.empty else None
                    if latest_available != resolved_date:
                        # Data missing for this session date
                        if exchange == "ALL":
                            data_quality_flags.append("CONSOLIDATED_FEED_MISSING")
                        elif exchange == "NSE":
                            data_quality_flags.append("NSE_FEED_MISSING")
                        elif exchange == "BSE":
                            data_quality_flags.append("BSE_FEED_MISSING")

                results.append({
                    "ticker": ticker,
                    "symbol": ticker,
                    "company": company_name,
                    "company_name": company_name,
                    "isin": isin_code,
                    "latest_close": round(end_p, 2),
                    "price_change_pct": round(change_pct, 2),
                    "risk_score": round(effective_score, 2),
                    "score": round(effective_score, 2),
                    "price_rise_pct": round(effective_price_rise, 2),
                    "price_z": round(effective_price_z, 2),
                    "volume_z": round(effective_vol_z, 2),
                    "band_hit_days": effective_band_hits,
                    "new_high_days": effective_high_days,
                    "watchlist": effective_score >= self.config.threshold,
                    "threshold": self.config.threshold,
                    "risk": risk,
                    "status": status,
                    "exchange_scope": exchange,
                    "data_quality": data_quality_flags,
                    "venue_trigger": venue_trigger
                })
            except Exception as e:
                logger.debug(f"[skip] {ticker}: {e}")
                
        results.sort(key=lambda x: x["risk_score"], reverse=True)
        if hasattr(self, "_summary_cache"):
            if cache_key in self._summary_cache:
                self._summary_cache.move_to_end(cache_key)
            self._summary_cache[cache_key] = results
            if len(self._summary_cache) > 64:
                self._summary_cache.popitem(last=False)
        if disk_cache_file:
            try:
                with open(disk_cache_file, "w") as f:
                    json.dump(results, f)
                self._prune_disk_cache()
            except Exception:
                pass
        return results

    @staticmethod
    def _prune_disk_cache(max_files: int = 150) -> None:
        """Limits disk cache directory size to prevent unbounded disk growth."""
        try:
            if os.path.isdir(CACHE_DIR):
                files = [os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR) if f.endswith(".json")]
                if len(files) > max_files:
                    files.sort(key=os.path.getmtime)
                    for f in files[: len(files) - max_files]:
                        try:
                            os.remove(f)
                        except OSError:
                            pass
        except Exception as e:
            logger.warning(f"Disk cache pruning notice: {e}")

    def get_scrip_detail(self, ticker: str, as_of_date: Optional[str] = None, window_days: int = 15, exchange: str = "ALL") -> Dict[str, Any]:
        """Returns scrip EOD OHLCV price/volume history and calculated core PV metrics as of observation date."""
        ticker_known = hasattr(self, "_ticker_set") and ticker in self._ticker_set
        if not ticker_known and hasattr(self, "current_df") and self.current_df is not None and not self.current_df.empty:
            ticker_known = ticker in self.current_df["Ticker"].values
            if ticker_known:
                if not hasattr(self, "_ticker_set"):
                    self._ticker_set = set()
                self._ticker_set.add(ticker)

        if ticker_known:
            df_t = cast(pd.DataFrame, self.current_df[self.current_df["Ticker"] == ticker]).sort_values(by="Date").reset_index(drop=True)
        else:
            df_single = self._load_single_ticker_eod(ticker)
            if df_single is not None and not df_single.empty:
                df_t = df_single.sort_values(by="Date").reset_index(drop=True)
            else:
                raise ValueError(f"Scrip {ticker} not found in current EOD dataset")

        if df_t.empty:
            raise ValueError(f"Scrip {ticker} not found in current EOD dataset")
            
        eff_window = max(1, int(window_days or self.config.recent_days))
        effective_date = None
        if as_of_date:
            target_date = self._resolve_observation_date(as_of_date) or as_of_date

            df_t["DateStr"] = df_t["Date"].apply(lambda d: d.strftime("%Y-%m-%d") if isinstance(d, (datetime, pd.Timestamp)) else str(d)[:10])
            df_t = cast(pd.DataFrame, df_t[df_t["DateStr"] <= target_date]).sort_values(by="Date").reset_index(drop=True)
            if df_t.empty:
                raise ValueError(f"No price data for {ticker} on or before {target_date}")
            effective_date = target_date
        else:
            last_d: Any = df_t["Date"].iloc[-1]
            effective_date = last_d.strftime("%Y-%m-%d") if isinstance(last_d, (datetime, pd.Timestamp)) or hasattr(last_d, "strftime") else str(last_d)[:10]

        dilution_mult = self._get_dilution_multiplier(ticker, effective_date)
        metrics: MarketMetricsResult = self.engine.calculate_core_metrics(
            ticker, df_t, dilution_multiplier=dilution_mult, recent_days=eff_window
        )
        
        # Pre-compute MA20, MA50, and canonical daily event flags across full historical dataset
        df_t["MA20"] = df_t["Close"].rolling(20).mean().round(2)
        df_t["MA50"] = df_t["Close"].rolling(50).mean().round(2)
        is_band_hit_s, is_new_high_s, resolved_band = self.engine.compute_daily_event_flags(
            df_t, recent_days=eff_window
        )
        df_t["IsBandHit"] = is_band_hit_s
        df_t["IsNewHigh"] = is_new_high_s

        history = []
        # Include 181 trading days so item 0 is the exact T-180 baseline price
        for _, row in df_t.tail(181).iterrows():
            d_val: Any = row["Date"]
            deliv_q = row["DeliveryQuantity"] if "DeliveryQuantity" in row and pd.notna(row["DeliveryQuantity"]) else None
            vol_val = int(row["Volume"]) if pd.notna(row["Volume"]) else 0
            deliv_pct = round((float(deliv_q) / float(vol_val)) * 100, 1) if deliv_q is not None and vol_val > 0 else None
            history.append({
                "date": d_val.strftime("%Y-%m-%d") if hasattr(d_val, "strftime") else str(d_val)[:10],
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": vol_val,
                "delivery_pct": deliv_pct,
                "ma20": float(row["MA20"]) if bool(pd.notna(row["MA20"])) else None,
                "ma50": float(row["MA50"]) if bool(pd.notna(row["MA50"])) else None,
                "is_band_hit": bool(row["IsBandHit"]),
                "is_new_high": bool(row["IsNewHigh"]),
            })
            
        risk, status = self._risk_and_status(metrics.final_score)
        price_band_val = float(resolved_band)

        company_val = str(df_t["CompanyName"].iloc[-1]) if "CompanyName" in df_t.columns and pd.notna(df_t["CompanyName"].iloc[-1]) and str(df_t["CompanyName"].iloc[-1]).strip() != "" else f"{ticker} Ltd"
        isin_val = str(df_t["ISIN"].iloc[-1]) if "ISIN" in df_t.columns and pd.notna(df_t["ISIN"].iloc[-1]) and str(df_t["ISIN"].iloc[-1]).strip() != "" else "—"

        start_raw = float(df_t["Close"].iloc[max(0, len(df_t) - 181)])
        safe_start_p = start_raw * dilution_mult if start_raw > 0 else 0.0
        latest_close_val = float(df_t["Close"].iloc[-1])
        price_change_val = ((latest_close_val - safe_start_p) / safe_start_p) * 100 if safe_start_p > 0 else 0.0

        return {
            "ticker": ticker,
            "symbol": ticker,
            "company": company_val,
            "isin": isin_val,
            "risk": risk,
            "status": status,
            "score": round(metrics.final_score, 2),
            "risk_score": round(metrics.final_score, 2),
            "threshold": self.config.threshold,
            "watchlist": metrics.final_score >= self.config.threshold,
            "price_band": price_band_val,
            "exchange_scope": exchange,
            "metrics": metrics.as_dict(),
            "score_breakdown": [
                {"label": "Price Rise",     "score": metrics.price_rise_score, "weight": self.config.weights.get("price_rise", 0.0),      "contribution": round((metrics.price_rise_score / 5.0) * self.config.weights.get("price_rise", 0.0), 3)},
                {"label": "Price Z",        "score": metrics.price_z_score,    "weight": self.config.weights.get("price_z", 0.0),           "contribution": round((metrics.price_z_score    / 5.0) * self.config.weights.get("price_z", 0.0), 3)},
                {"label": "Volume Z",       "score": metrics.volume_z_score,   "weight": self.config.weights.get("volume_z", 0.0),          "contribution": round((metrics.volume_z_score   / 5.0) * self.config.weights.get("volume_z", 0.0), 3)},
                {"label": "Band Persistence","score": metrics.band_score,      "weight": self.config.weights.get("band_persistence", 0.0),  "contribution": round((metrics.band_score       / 5.0) * self.config.weights.get("band_persistence", 0.0), 3)},
                {"label": "180 Day New High","score": metrics.new_high_score,  "weight": self.config.weights.get("new_high", 0.0),          "contribution": round((metrics.new_high_score   / 5.0) * self.config.weights.get("new_high", 0.0), 3)}
            ],
            "history": history,
            "summary": {
                "start_price": round(safe_start_p, 2),
                "latest_close": round(latest_close_val, 2),
                "price_change_pct": round(float(price_change_val), 2),
                "avg_15d_volume": int(df_t["Volume"].tail(eff_window).mean())
            },
            "shareholders": self._calculate_shareholder_stats(ticker, df_t, as_of_date=effective_date, window_days=eff_window),
            "announcements": self._get_announcements(ticker, as_of_date=effective_date),
            "corporate_actions": self.get_scrip_corporate_actions(ticker, as_of_date=effective_date)
        }

    def _calculate_shareholder_stats(self, ticker: str, df_t: pd.DataFrame, as_of_date: Optional[str] = None, window_days: int = 15) -> Dict[str, Any]:
        """Calculates dynamic participant demographics & shareholding statistics directly from Database."""
        unique_pans_holding_t = None
        unique_pans_holding_180 = None
        avg_trading_pans_15d = None
        avg_trading_pans_180d = None
        top_1pct_concentration = None
        promoter_pct = None
        public_pct = None
        has_live_feed = False
        cutoff = self._parse_cutoff_date(as_of_date)

        db = None
        try:
            from sqlalchemy import func
            from backend.db.database import SessionLocal
            from backend.db.models import ShareholdingSummary, ParticipantDailyTrade
            db = SessionLocal()

            # Query shareholding filings sorted by filing_date desc, bounded by observation date
            sh_q = db.query(ShareholdingSummary).filter(ShareholdingSummary.symbol == ticker)
            if cutoff is not None:
                sh_q = sh_q.filter(ShareholdingSummary.filing_date <= cutoff)
            sh_records = sh_q.order_by(ShareholdingSummary.filing_date.desc()).all()

            if sh_records:
                has_live_feed = True
                quarter_map: Dict[str, List[Any]] = {}
                for sh in sh_records:
                    quarter_map.setdefault(sh.quarter_code, []).append(sh)

                quarters_ordered = list(quarter_map.keys())
                latest_q = quarters_ordered[0]
                latest_records = quarter_map[latest_q]

                p_recs = [r for r in latest_records if "PROMOTER" in (r.category_type or "").upper()]
                t1_recs = [r for r in latest_records if "TOP_1_PCT" in (r.category_type or "").upper()]
                pub_recs = [r for r in latest_records if "PUBLIC" in (r.category_type or "").upper() or "FLOAT" in (r.category_type or "").upper()]

                if p_recs:
                    promoter_pct = round(sum(float(r.holding_percentage or 0.0) for r in p_recs), 2)
                if t1_recs:
                    top_1pct_concentration = round(sum(float(r.holding_percentage or 0.0) for r in t1_recs), 2)
                if pub_recs:
                    public_pct = round(sum(float(r.holding_percentage or 0.0) for r in pub_recs), 2)
                elif promoter_pct is not None:
                    public_pct = round(max(0.0, 100.0 - promoter_pct), 2)

                # Total unique holding PANs for latest filing across categories
                pans_t_sum = sum(r.unique_holding_pans or 0 for r in latest_records)
                unique_pans_holding_t = pans_t_sum if pans_t_sum > 0 else None

                # Baseline filing (~180 days prior)
                quarter_dates = {
                    q: recs[0].filing_date
                    for q, recs in quarter_map.items()
                    if recs and recs[0].filing_date is not None
                }
                prior_q = self._select_prior_quarter(quarters_ordered, quarter_dates, cutoff)
                if prior_q:
                    prior_records = quarter_map[prior_q]
                    pans_180_sum = sum(r.unique_holding_pans or 0 for r in prior_records)
                    unique_pans_holding_180 = pans_180_sum if pans_180_sum > 0 else None
                else:
                    unique_pans_holding_180 = None

            # Calculate real average daily trading PANs directly from participant_daily_trades (bounded by cutoff)
            td_q = db.query(ParticipantDailyTrade.trade_date).filter(ParticipantDailyTrade.symbol == ticker)
            if cutoff is not None:
                td_q = td_q.filter(ParticipantDailyTrade.trade_date <= cutoff)
            trade_dates_records = (
                td_q.group_by(ParticipantDailyTrade.trade_date)
                .order_by(ParticipantDailyTrade.trade_date.desc())
                .all()
            )
            distinct_trade_dates = [r[0] for r in trade_dates_records] if trade_dates_records else []
            eff_win = max(1, int(window_days or self.config.recent_days))

            if distinct_trade_dates:
                # Investigation window dates (up to latest N distinct trade sessions)
                window_15_dates = distinct_trade_dates[:eff_win]
                subq_15 = (
                    db.query(
                        ParticipantDailyTrade.trade_date,
                        func.count(func.distinct(ParticipantDailyTrade.client_pan)).label("daily_pans")
                    )
                    .filter(
                        ParticipantDailyTrade.symbol == ticker,
                        ParticipantDailyTrade.trade_date.in_(window_15_dates)
                    )
                    .group_by(ParticipantDailyTrade.trade_date)
                    .subquery()
                )
                res_15 = db.query(func.avg(subq_15.c.daily_pans)).scalar()
                if res_15 is not None:
                    avg_trading_pans_15d = round(float(res_15), 1)

                # 180D historical baseline requires trade sessions outside/prior to the investigation window.
                # If only the investigation window was ingested (<= eff_win sessions), no historical baseline exists.
                baseline_dates = distinct_trade_dates[eff_win:180]
                if baseline_dates:
                    subq_180 = (
                        db.query(
                            ParticipantDailyTrade.trade_date,
                            func.count(func.distinct(ParticipantDailyTrade.client_pan)).label("daily_pans")
                        )
                        .filter(
                            ParticipantDailyTrade.symbol == ticker,
                            ParticipantDailyTrade.trade_date.in_(baseline_dates)
                        )
                        .group_by(ParticipantDailyTrade.trade_date)
                        .subquery()
                    )
                    res_180 = db.query(func.avg(subq_180.c.daily_pans)).scalar()
                    if res_180 is not None:
                        avg_trading_pans_180d = round(float(res_180), 1)

            # Upstream quarterly filing baseline fallback if real participant trade history prior to 15D is pending
            if avg_trading_pans_180d is None and sh_records:
                for r in sh_records:
                    if r.avg_daily_trading_pans:
                        avg_trading_pans_180d = float(r.avg_daily_trading_pans)
                        break
            if avg_trading_pans_15d is None and sh_records:
                for r in sh_records:
                    if r.avg_daily_trading_pans:
                        avg_trading_pans_15d = float(r.avg_daily_trading_pans)
                        break

        except Exception as e:
            logger.error(f"Shareholding DB lookup error: {e}")
        finally:
            if db:
                db.close()

        return {
            "unique_pans_15d": unique_pans_holding_t,
            "unique_pans_180d": unique_pans_holding_180,
            "unique_pans_holding_t": unique_pans_holding_t,
            "unique_pans_holding_180": unique_pans_holding_180,
            "avg_trading_pans_15d": avg_trading_pans_15d,
            "avg_trading_pans_180d": avg_trading_pans_180d,
            "top_1pct_concentration": top_1pct_concentration,
            "promoter_percent": promoter_pct,
            "public_percent": public_pct,
            "has_live_feed": has_live_feed
        }

    def _get_announcements(self, ticker: str, as_of_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieves official corporate announcements from Database for the given ticker, bounded by observation date."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import CorporateEventsFeed
            db = SessionLocal()
            q = db.query(CorporateEventsFeed).filter(CorporateEventsFeed.symbol == ticker)
            cutoff = self._parse_cutoff_date(as_of_date)
            if cutoff is not None:
                q = q.filter(CorporateEventsFeed.announcement_date <= cutoff)
            ann_list = q.order_by(CorporateEventsFeed.announcement_date.desc()).all()
            if ann_list:
                return [
                    {
                        "date": a.announcement_date.strftime("%Y-%m-%d") if hasattr(a.announcement_date, "strftime") else str(a.announcement_date),
                        "category": a.action_category or "General",
                        "title": a.announcement_purpose or f"Corporate Action — {a.action_category}",
                        "status": "Verified"
                    }
                    for a in ann_list
                ]
        except Exception as e:
            logger.error(f"Announcements DB lookup error: {e}")
        finally:
            if db:
                db.close()

        return []

    def get_scrip_participants(self, ticker: str, as_of_date: Optional[str] = None, window_days: int = 15) -> Dict[str, Any]:
        """Serves participant-level analytical breakdown per Section 4 of PVASF_CORE_SPEC."""
        eff_window = max(1, int(window_days or self.config.recent_days))
        if hasattr(self, "current_df") and self.current_df is not None and not self.current_df.empty and ticker in self.current_df["Ticker"].values:
            df_t = cast(pd.DataFrame, self.current_df[self.current_df["Ticker"] == ticker]).sort_values(by="Date").reset_index(drop=True)
        else:
            df_single = self._load_single_ticker_eod(ticker)
            if df_single is not None and not df_single.empty:
                df_t = df_single.sort_values(by="Date").reset_index(drop=True)
            else:
                df_t = pd.DataFrame()
        target_date = None
        if not df_t.empty:
            df_t["DateStr"] = df_t["Date"].apply(lambda d: d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10])
            if as_of_date:
                target_date = self._resolve_observation_date(as_of_date) or as_of_date
                df_t = cast(pd.DataFrame, df_t[df_t["DateStr"] <= target_date]).sort_values(by="Date").reset_index(drop=True)
        elif as_of_date:
            target_date = self._resolve_observation_date(as_of_date) or as_of_date

        final_close = float(df_t["Close"].iloc[-1]) if not df_t.empty else 100.0
        if not df_t.empty:
            total_vol = float(df_t["Volume"].tail(eff_window).sum())
        elif hasattr(self, "current_trades_df") and self.current_trades_df is not None and not self.current_trades_df.empty:
            t_sub = self.current_trades_df[self.current_trades_df["Ticker"] == ticker] if "Ticker" in self.current_trades_df.columns else pd.DataFrame()
            total_vol = float(t_sub["BuyVolume"].sum()) if not t_sub.empty and "BuyVolume" in t_sub.columns else 0.0
        else:
            total_vol = 0.0
        
        # Actual window Net Stock Price Movement (Close_T - Close_{T-window_days}) per PVASF_CORE_SPEC 4.1
        if len(df_t) >= (eff_window + 1):
            scrip_15d_price_change = abs(float(df_t["Close"].iloc[-1]) - float(df_t["Close"].iloc[-(eff_window + 1)]))
        elif len(df_t) >= 2:
            scrip_15d_price_change = abs(float(df_t["Close"].iloc[-1]) - float(df_t["Close"].iloc[0]))
        else:
            scrip_15d_price_change = 1.0
        scrip_15d_price_change = max(scrip_15d_price_change, 1e-4)

        window_dates = list(df_t["DateStr"].tail(eff_window)) if (not df_t.empty and "DateStr" in df_t.columns) else []

        trades_slice = self.current_trades_df if getattr(self, "current_trades_df", None) is not None else pd.DataFrame()
        if not trades_slice.empty and "Date" in trades_slice.columns:
            trades_date_strs = trades_slice["Date"].apply(lambda d: d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10])
            if window_dates:
                trades_slice = cast(pd.DataFrame, trades_slice[trades_date_strs.isin(window_dates)])
            elif target_date:
                trades_slice = cast(pd.DataFrame, trades_slice[trades_date_strs <= target_date])

        pairs_slice = getattr(self, "current_pairs_df", None)
        if pairs_slice is not None and not pairs_slice.empty and "trade_date" in pairs_slice.columns:
            pair_date_strs = pairs_slice["trade_date"].apply(lambda d: d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10])
            if window_dates:
                pairs_slice = cast(pd.DataFrame, pairs_slice[pair_date_strs.isin(window_dates)])
            elif target_date:
                pairs_slice = cast(pd.DataFrame, pairs_slice[pair_date_strs <= target_date])

        part_res: ParticipantAuditResult = self.engine.analyze_participants(
            ticker, trades_slice, final_close, total_vol, pairs_df=pairs_slice
        )
        
        # Total positive & negative LTP contributions across all participants or net price movement (PVASF Spec 4.1)
        ticker_trades = cast(pd.DataFrame, trades_slice[trades_slice["Ticker"] == ticker]) if not trades_slice.empty else pd.DataFrame()
        if not ticker_trades.empty and "PosContVal" in ticker_trades.columns and float(ticker_trades["PosContVal"].sum()) > 0:
            tot_pos_ltp = float(ticker_trades["PosContVal"].sum())
        elif not ticker_trades.empty and "LTPContribution" in ticker_trades.columns:
            pos_vals = ticker_trades[ticker_trades["LTPContribution"] > 0]["LTPContribution"].sum()
            tot_pos_ltp = float(pos_vals) if pos_vals > 0 else scrip_15d_price_change
        else:
            tot_pos_ltp = scrip_15d_price_change
        tot_pos_ltp = max(tot_pos_ltp, 1e-4)

        if not ticker_trades.empty and "NegContVal" in ticker_trades.columns and float(ticker_trades["NegContVal"].sum()) > 0:
            tot_neg_ltp = float(ticker_trades["NegContVal"].sum())
        elif not ticker_trades.empty and "LTPContribution" in ticker_trades.columns:
            neg_vals = abs(ticker_trades[ticker_trades["LTPContribution"] < 0]["LTPContribution"].sum())
            tot_neg_ltp = float(neg_vals) if neg_vals > 0 else scrip_15d_price_change
        else:
            tot_neg_ltp = scrip_15d_price_change
        tot_neg_ltp = max(tot_neg_ltp, 1e-4)

        # Resolve legal entity / individual names from ClientIdentityMaster
        pan_names: Dict[str, str] = {}
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import ClientIdentityMaster
            db = SessionLocal()
            
            cp_pans = []
            for row in part_res.counterparty_pairs:
                pair_str = row.get("Pair", "")
                if " <-> " in pair_str:
                    cp_pans.extend([p.strip() for p in pair_str.split(" <-> ") if p.strip()])

            pans_to_lookup = set(
                [row["PAN"] for row in part_res.ltp_contributors if "PAN" in row] +
                [row["PAN"] for row in getattr(part_res, "pos_ltp_contributors", []) if "PAN" in row] +
                [row["PAN"] for row in getattr(part_res, "neg_ltp_contributors", []) if "PAN" in row] +
                [row["PAN"] for row in part_res.volume_share if "PAN" in row] +
                [row["PAN"] for row in part_res.profit_makers if "PAN" in row] +
                [row.get("PAN1") for row in part_res.reversal_pairs if row.get("PAN1")] +
                [row.get("PAN2") for row in part_res.reversal_pairs if row.get("PAN2")] +
                [node for row in part_res.circular_loops for node in row.get("Nodes", [])] +
                cp_pans
            )
            if pans_to_lookup:
                matches = db.query(ClientIdentityMaster.client_pan, ClientIdentityMaster.client_legal_name).filter(
                    ClientIdentityMaster.client_pan.in_(pans_to_lookup)
                ).all()
                for pan_code, full_name in matches:
                    if pan_code and full_name:
                        pan_names[pan_code] = full_name
        except Exception as e:
            logger.error(f"PAN name lookup error: {e}")
        finally:
            if db:
                db.close()

        return {
            "ticker": ticker,
            "scrip_15d_price_change": round(float(scrip_15d_price_change), 2),
            "total_market_pos_ltp": round(float(tot_pos_ltp), 2),
            "total_market_neg_ltp": round(float(tot_neg_ltp), 2),
            "total_trades_count": int(len(ticker_trades)) if not ticker_trades.empty else 0,
            "ltp_contributors": [
                {
                    "participant": row["PAN"],
                    "name": pan_names.get(row["PAN"], row.get("Name", "Unknown Entity")),
                    "contribution": round((row["LTPContribution"] / (tot_pos_ltp if float(row.get("LTPContribution", 0)) >= 0 else tot_neg_ltp)) * 100, 2),
                    "scrip_movement_contribution_pct": round((float(row.get("LTPContribution", 0)) / scrip_15d_price_change) * 100, 2) if scrip_15d_price_change > 0.05 else None,
                    "net_val": round(float(row.get("LTPContribution", 0)), 2),
                    "pos_val": round(float(row.get("PosContVal", max(0.0, float(row.get("LTPContribution", 0))))), 2),
                    "neg_val": round(float(row.get("NegContVal", abs(min(0.0, float(row.get("LTPContribution", 0)))))), 2),
                    "effect": row.get("Effect", "POSITIVE" if float(row.get("LTPContribution", 0)) > 0 else "NEGATIVE" if float(row.get("LTPContribution", 0)) < 0 else "NEUTRAL")
                }
                for row in part_res.ltp_contributors
            ],
            "pos_ltp_contributors": [
                {
                    "participant": row["PAN"],
                    "name": pan_names.get(row["PAN"], row.get("Name", "Unknown Entity")),
                    "contribution": round((float(row.get("PosContVal", max(0.0, float(row.get("LTPContribution", 0))))) / tot_pos_ltp) * 100, 2),
                    "scrip_movement_contribution_pct": round((float(row.get("PosContVal", max(0.0, float(row.get("LTPContribution", 0))))) / scrip_15d_price_change) * 100, 2) if scrip_15d_price_change > 0.05 else None,
                    "net_val": round(float(row.get("LTPContribution", 0)), 2),
                    "pos_val": round(float(row.get("PosContVal", max(0.0, float(row.get("LTPContribution", 0))))), 2),
                    "neg_val": round(float(row.get("NegContVal", abs(min(0.0, float(row.get("LTPContribution", 0)))))), 2),
                    "effect": "POSITIVE"
                }
                for row in getattr(part_res, "pos_ltp_contributors", [])
            ],
            "neg_ltp_contributors": [
                {
                    "participant": row["PAN"],
                    "name": pan_names.get(row["PAN"], row.get("Name", "Unknown Entity")),
                    "contribution": round((float(row.get("NegContVal", abs(float(row.get("LTPContribution", 0))))) / tot_neg_ltp) * 100, 2),
                    "scrip_movement_contribution_pct": round((float(row.get("NegContVal", abs(float(row.get("LTPContribution", 0))))) / scrip_15d_price_change) * 100, 2) if scrip_15d_price_change > 0.05 else None,
                    "net_val": round(float(row.get("LTPContribution", 0)), 2),
                    "pos_val": round(float(row.get("PosContVal", max(0.0, float(row.get("LTPContribution", 0))))), 2),
                    "neg_val": round(float(row.get("NegContVal", abs(min(0.0, float(row.get("LTPContribution", 0)))))), 2),
                    "effect": "NEGATIVE"
                }
                for row in getattr(part_res, "neg_ltp_contributors", [])
            ],
            "volume_share": [
                {
                    "participant": row["PAN"],
                    "name": pan_names.get(row["PAN"], row.get("Name", "Unknown Entity")),
                    "volume": row["PANVolume"],
                    "share_pct": round(row["VolumeSharePercent"], 2)
                }
                for row in part_res.volume_share
            ],
            "counterparty_pairs": [
                {
                    "pair": row["Pair"],
                    "pan1": row["Pair"].split(" <-> ")[0] if " <-> " in row["Pair"] else row["Pair"],
                    "pan2": row["Pair"].split(" <-> ")[1] if " <-> " in row["Pair"] else "",
                    "name1": pan_names.get(row["Pair"].split(" <-> ")[0] if " <-> " in row["Pair"] else "", "Unknown Entity"),
                    "name2": pan_names.get(row["Pair"].split(" <-> ")[1] if " <-> " in row["Pair"] else "", "Unknown Entity"),
                    "volume": row["Volume"],
                    "share_pct": round(row["SharePercent"], 2)
                }
                for row in part_res.counterparty_pairs
            ],
            "reversal_pairs": [
                {
                    "pair": row["Pair"],
                    "pan1": row.get("PAN1", row["Pair"].split(" <-> ")[0] if " <-> " in row["Pair"] else ""),
                    "pan2": row.get("PAN2", row["Pair"].split(" <-> ")[1] if " <-> " in row["Pair"] else ""),
                    "name1": pan_names.get(row.get("PAN1", row["Pair"].split(" <-> ")[0] if " <-> " in row["Pair"] else ""), ""),
                    "name2": pan_names.get(row.get("PAN2", row["Pair"].split(" <-> ")[1] if " <-> " in row["Pair"] else ""), ""),
                    "volume": row["GrossVolume"],
                    "vol_a_to_b": row.get("Vol_A_to_B", 0.0),
                    "vol_b_to_a": row.get("Vol_B_to_A", 0.0),
                    "reversal_ratio": row["ReversalRatio"]
                }
                for row in part_res.reversal_pairs
            ],
            "circular_loops": [
                {
                    "loop": row["Cycle"],
                    "nodes": row.get("Nodes", [n.strip() for n in row["Cycle"].split(" -> ")[:-1]]),
                    "length": row.get("Length", len(row.get("Nodes", []))),
                    "volume": row["RotatedVolume"],
                    "gross_volume": row["GrossVolume"],
                    "efficiency_pct": row.get("EfficiencyPercent", round((row["RotatedVolume"] / max(1.0, row["GrossVolume"])) * 100.0, 1))
                }
                for row in part_res.circular_loops
            ],
            "profit_makers": [
                {
                    "participant": row["PAN"],
                    "name": pan_names.get(row["PAN"], row.get("Name", "Unknown Entity")),
                    "net_pnl": row["NetPnL"],
                    "buy_volume": row["BuyVolume"],
                    "sell_volume": row["SellVolume"]
                }
                for row in part_res.profit_makers
            ]
        }

    def load_eod_csv(self, file_contents: bytes, filename: str) -> Dict[str, Any]:
        """Ingests structured EOD CSV or Excel file into the surveillance engine."""
        try:
            if filename.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(file_contents))
            elif filename.endswith((".xls", ".xlsx")):
                df = pd.read_excel(io.BytesIO(file_contents))
            else:
                return {"error": "Unsupported file format. Please upload CSV or Excel EOD files."}
                
            clean_df = clean_historical_data(df)
            if not clean_df.empty and "Date" in clean_df.columns:
                clean_df["DateStr"] = clean_df["Date"].astype(str).str[:10]
            self.current_df = clean_df
            self._ticker_set = set(clean_df["Ticker"].unique()) if not clean_df.empty else set()
            self._invalidate_caches(clear_dates=True)
            scrips = self.get_scrips_summary()
            
            return {
                "status": "SUCCESS",
                "filename": filename,
                "total_rows": len(clean_df),
                "total_scrips": len(scrips),
                "scrips": scrips
            }
        except Exception as e:
            return {"error": f"Failed to ingest EOD file: {str(e)}"}

    def get_scrip_shareholding_breakdown(self, ticker: str, as_of_date: Optional[str] = None) -> Dict[str, Any]:
        """Queries quarter-by-quarter shareholding summaries and large shareholder registries."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import ShareholdingSummary, LargeShareholdersRegistry
            db = SessionLocal()
            cutoff = self._parse_cutoff_date(as_of_date)

            sh_q = db.query(ShareholdingSummary).filter(ShareholdingSummary.symbol == ticker)
            if cutoff is not None:
                sh_q = sh_q.filter(ShareholdingSummary.filing_date <= cutoff)
            main_records = sh_q.order_by(ShareholdingSummary.filing_date.desc()).all()

            quarters = {}
            for r in main_records:
                q = r.quarter_code
                if q not in quarters:
                    quarters[q] = {
                        "quarter": q,
                        "date": str(r.filing_date),
                        "promoter_pct": 0.0,
                        "public_pct": 0.0,
                        "pledged_pct": 0.0
                    }
                cat = (r.category_type or "").upper()
                if "PROMOTER" in cat:
                    quarters[q]["promoter_pct"] = round(quarters[q]["promoter_pct"] + float(r.holding_percentage or 0.0), 2)
                    quarters[q]["pledged_pct"] = round(quarters[q]["pledged_pct"] + float(r.pledged_shares_percentage or 0.0), 2)
                elif "PUBLIC" in cat or "FLOAT" in cat:
                    quarters[q]["public_pct"] = round(quarters[q]["public_pct"] + float(r.holding_percentage or 0.0), 2)

            # Preserve chronological filing_date.desc() order rather than sorting quarter strings alphabetically
            quarter_keys = list(quarters.keys())
            quarter_dates = {
                r.quarter_code: r.filing_date
                for r in main_records
                if r.filing_date is not None and r.quarter_code in quarters
            }
            latest_q = quarter_keys[0] if quarter_keys else None
            prior_q = self._select_prior_quarter(quarter_keys, quarter_dates, cutoff)

            prom_q = db.query(LargeShareholdersRegistry).filter(LargeShareholdersRegistry.symbol == ticker)
            if latest_q:
                prom_records = prom_q.filter(LargeShareholdersRegistry.quarter_code == latest_q).all()
            else:
                prom_records = []

            promoters = [
                {
                    "name": p.holder_legal_name,
                    "quarter": p.quarter_code,
                    "shares": p.shares_held,
                    "share_pct": float(p.holding_percentage or 0.0),
                    "pledged_pct": round(float(p.pledged_shares_count or 0) / max(1, p.shares_held) * 100.0, 2)
                }
                for p in prom_records
                if "PROMOTER" in (p.holder_category or "").upper()
            ]

            prom_latest = [r for r in main_records if r.quarter_code == latest_q and "PROMOTER" in (r.category_type or "").upper()] if latest_q else []
            prom_prior = [r for r in main_records if r.quarter_code == prior_q and "PROMOTER" in (r.category_type or "").upper()] if prior_q else []
            promoter_shares_t = sum(p.total_shares_count or 0 for p in prom_latest) if prom_latest else None
            promoter_pct_t = round(sum(float(p.holding_percentage or 0.0) for p in prom_latest), 2) if prom_latest else None
            promoter_shares_180 = sum(p.total_shares_count or 0 for p in prom_prior) if prom_prior else None
            promoter_pct_180 = round(sum(float(p.holding_percentage or 0.0) for p in prom_prior), 2) if prom_prior else None

            top1_latest = [r for r in main_records if r.quarter_code == latest_q and "TOP_1_PCT" in (r.category_type or "").upper()] if latest_q else []
            top1_prior = [r for r in main_records if r.quarter_code == prior_q and "TOP_1_PCT" in (r.category_type or "").upper()] if prior_q else []
            top1_shares_t = sum(p.total_shares_count or 0 for p in top1_latest) if top1_latest else None
            top1_pct_t = round(sum(float(p.holding_percentage or 0.0) for p in top1_latest), 2) if top1_latest else None
            top1_shares_180 = sum(p.total_shares_count or 0 for p in top1_prior) if top1_prior else None
            top1_pct_180 = round(sum(float(p.holding_percentage or 0.0) for p in top1_prior), 2) if top1_prior else None

            major_shareholders = [
                {
                    "pan": p.holder_pan,
                    "name": p.holder_legal_name,
                    "client_name": p.holder_legal_name,
                    "category": p.holder_category,
                    "shares": p.shares_held,
                    "holding_pct": float(p.holding_percentage or 0.0),
                    "pledged_count": p.pledged_shares_count or 0,
                    "is_substantial": float(p.holding_percentage or 0.0) >= 5.0,
                }
                for p in prom_records
            ]

            return {
                "symbol": ticker,
                "quarterly_history": list(quarters.values()),
                "promoter_group": promoters,
                "major_shareholders": major_shareholders,
                "promoter_shares_t": promoter_shares_t,
                "promoter_pct_t": promoter_pct_t,
                "promoter_shares_180": promoter_shares_180,
                "promoter_pct_180": promoter_pct_180,
                "top1_shares_t": top1_shares_t,
                "top1_pct_t": top1_pct_t,
                "top1_shares_180": top1_shares_180,
                "top1_pct_180": top1_pct_180,
            }
        except Exception as e:
            logger.error(f"Shareholding breakdown error: {e}")
            return {
                "symbol": ticker,
                "quarterly_history": [],
                "promoter_group": [],
                "major_shareholders": [],
                "promoter_shares_t": None,
                "promoter_pct_t": None,
                "promoter_shares_180": None,
                "promoter_pct_180": None,
                "top1_shares_t": None,
                "top1_pct_t": None,
                "top1_shares_180": None,
                "top1_pct_180": None,
            }
        finally:
            if db:
                db.close()

    def get_scrip_corporate_actions(self, ticker: str, as_of_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Queries corporate actions & dilution factors from corporate_events_feed and price_dilution_factors."""
        db = None
        try:
            from backend.db.database import SessionLocal
            from backend.db.models import CorporateEventsFeed
            db = SessionLocal()
            cutoff = self._parse_cutoff_date(as_of_date)

            from sqlalchemy import func
            ACTION_CATEGORIES = ["BONUS", "SPLIT", "DIVIDEND", "RIGHTS", "BUYBACK", "CAPITAL_REDUCTION"]

            q = db.query(CorporateEventsFeed).filter(CorporateEventsFeed.symbol == ticker)
            # Filter strictly for corporate capital actions (excluding informational disclosures like board meetings)
            q = q.filter(func.upper(CorporateEventsFeed.action_category).in_(ACTION_CATEGORIES))
            if cutoff is not None:
                q = q.filter(CorporateEventsFeed.announcement_date <= cutoff)
            actions = q.order_by(CorporateEventsFeed.announcement_date.desc()).all()

            fallback_dil = self._get_dilution_multiplier(ticker, as_of_date)

            res = []
            for a in actions:
                catg = a.action_category or "GENERAL"
                purpose = a.announcement_purpose or f"Corporate Action — {catg}"
                ex_date = str(a.ex_date) if a.ex_date else "—"
                rec_date = str(a.record_date) if a.record_date else str(a.announcement_date)
                ratio_val = a.ratio_or_value or "—"
                dil_factor = float(a.dilution_factor or fallback_dil)

                res.append({
                    "id": a.event_id,
                    "symbol": ticker,
                    "category": catg,
                    "purpose": purpose,
                    "record_date": rec_date,
                    "ex_date": ex_date,
                    "ratio_value": ratio_val,
                    "book_closure": None,
                    "dilution_factor": dil_factor
                })
            return res
        except Exception as e:
            logger.error(f"Corporate actions error: {e}")
            return []
        finally:
            if db:
                db.close()

