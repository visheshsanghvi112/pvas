from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Query, UploadFile, File, HTTPException, Depends, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from backend.services.surveillance_service import EODSurveillanceService
from backend.services.excel_exporter import build_surveillance_dossier_excel
from backend.security import get_current_user, require_admin
from backend.db.models import SysUser
from backend.db.database import get_db
from backend.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/surveillance", tags=["EOD Price-Volume Surveillance"])
service = EODSurveillanceService()


@router.get("/health")
def health_check():
    return {
        "status": "ONLINE",
        "system": "Price-Volume (PV) Alert Surveillance Framework",
        "spec": "PVASF_CORE_SPEC.md (5 Core Statistical Metrics & Surveillance Engine)"
    }


@router.get("/dates")
def get_available_dates(current_user: SysUser = Depends(get_current_user)):
    """Returns sorted list of distinct market trading dates available in the warehouse."""
    return service.get_available_trading_dates()


@router.get("/watchlist")
def get_watchlist(
    response: Response,
    search: str = Query("", description="Search ticker symbol"),
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    window_days: int = Query(15, description="Analysis window length in trading days"),
    exchange: str = Query("ALL", description="Exchange scope: ALL, NSE, BSE"),
    page: Optional[int] = Query(None, ge=1, description="Page number (1-based)"),
    page_size: Optional[int] = Query(None, ge=1, le=500, description="Items per page"),
    sort_by: Optional[str] = Query(None, description="Field to sort by"),
    order: Optional[str] = Query("desc", description="Sort direction ('asc' or 'desc')"),
    current_user: SysUser = Depends(get_current_user)
):
    return get_scrips(
        response=response,
        search=search,
        watchlist=True,
        as_of_date=as_of_date,
        window_days=window_days,
        exchange=exchange,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order,
        current_user=current_user
    )


@router.get("/scrips")
def get_scrips(
    response: Response,
    search: str = Query("", description="Search ticker symbol"),
    watchlist: Optional[bool] = Query(None, description="Filter for watchlist-shortlisted scrips"),
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    window_days: int = Query(15, description="Analysis window length in trading days"),
    exchange: str = Query("ALL", description="Exchange scope: ALL, NSE, BSE"),
    page: Optional[int] = Query(None, ge=1, description="Page number (1-based)"),
    page_size: Optional[int] = Query(None, ge=1, le=500, description="Items per page"),
    sort_by: Optional[str] = Query(None, description="Field to sort by"),
    order: Optional[str] = Query("desc", description="Sort direction ('asc' or 'desc')"),
    current_user: SysUser = Depends(get_current_user)
):
    if watchlist:
        scrips = service.get_watchlist(as_of_date=as_of_date, window_days=window_days, exchange=exchange)
    else:
        scrips = service.get_scrips_summary(as_of_date=as_of_date, window_days=window_days, exchange=exchange)
    if search:
        s_lower = search.lower()
        scrips = [s for s in scrips if s_lower in s["ticker"].lower() or s_lower in (s.get("company") or "").lower()]

    if sort_by:
        reverse = (order.lower() == "desc") if order else True
        def sort_val(x):
            v = x.get(sort_by)
            return v if v is not None else (-1e18 if reverse else 1e18)
        try:
            scrips = sorted(scrips, key=sort_val, reverse=reverse)
        except TypeError:
            scrips = sorted(scrips, key=lambda x: str(x.get(sort_by) or ""), reverse=reverse)

    response.headers["X-Total-Count"] = str(len(scrips))

    if page is not None and page_size is not None:
        start = (page - 1) * page_size
        return scrips[start:start + page_size]

    return scrips


@router.get("/scrip/{scrip_id}")
def get_scrip_detail(
    scrip_id: str,
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    window_days: int = Query(15, description="Analysis window length in trading days"),
    exchange: str = Query("ALL", description="Exchange scope: ALL, NSE, BSE"),
    current_user: SysUser = Depends(get_current_user)
):
    try:
        return service.get_scrip_detail(scrip_id.upper(), as_of_date=as_of_date, window_days=window_days, exchange=exchange)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/scrip/{scrip_id}/participants")
def get_scrip_participants(
    scrip_id: str,
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    window_days: int = Query(15, description="Analysis window length in trading days"),
    current_user: SysUser = Depends(get_current_user)
):
    try:
        return service.get_scrip_participants(
            scrip_id.upper(),
            as_of_date=as_of_date,
            window_days=window_days
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/scrip/{scrip_id}/shareholding-breakdown")
def get_scrip_shareholding_breakdown(
    scrip_id: str,
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    current_user: SysUser = Depends(get_current_user)
):
    return service.get_scrip_shareholding_breakdown(scrip_id.upper(), as_of_date=as_of_date)


@router.get("/scrip/{scrip_id}/corporate-actions")
def get_scrip_corporate_actions(
    scrip_id: str,
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    current_user: SysUser = Depends(get_current_user)
):
    return service.get_scrip_corporate_actions(scrip_id.upper(), as_of_date=as_of_date)


@router.get("/scrip/{scrip_id}/export-excel")
def export_scrip_excel(
    scrip_id: str,
    as_of_date: Optional[str] = Query(None, description="Observation Date YYYY-MM-DD"),
    window_days: int = Query(15, description="Analysis window length in trading days"),
    exchange: str = Query("ALL", description="Exchange scope: ALL, NSE, BSE"),
    current_user: SysUser = Depends(get_current_user)
):
    try:
        sym = scrip_id.upper()
        detail = service.get_scrip_detail(sym, as_of_date=as_of_date, window_days=window_days, exchange=exchange)
        try:
            participants = service.get_scrip_participants(
                sym,
                as_of_date=as_of_date,
                window_days=window_days
            )
        except Exception:
            participants = None
        try:
            sh_breakdown = service.get_scrip_shareholding_breakdown(sym, as_of_date=as_of_date)
        except Exception:
            sh_breakdown = None
        try:
            corp_actions = service.get_scrip_corporate_actions(sym, as_of_date=as_of_date)
        except Exception:
            corp_actions = []

        resolved_date = (
            (detail.get("history") or [{}])[-1].get("date")
            or as_of_date
            or ""
        )

        excel_buf = build_surveillance_dossier_excel(
            detail=detail,
            participants=participants,
            sh_breakdown=sh_breakdown,
            corp_actions=corp_actions,
            selected_date=resolved_date,
            window_days=window_days,
            exchange=exchange
        )

        filename = f"PVASF_Surveillance_{sym}_{resolved_date or 'EOD'}.xlsx"
        return StreamingResponse(
            excel_buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate Excel dossier: {str(e)}")



@router.get("/weights")
def get_weights(current_user: SysUser = Depends(get_current_user)):
    return {
        "status": "SUCCESS",
        "weights": service.config.weights,
        "threshold": service.config.threshold
    }


@router.post("/weights")
def update_weights(
    payload: Dict[str, Any],
    admin_user: SysUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    weights = payload.get("weights", {})
    threshold = payload.get("threshold", None)

    if weights:
        valid_keys = {"price_rise", "price_z", "volume_z", "band_persistence", "new_high"}
        merged = dict(service.config.weights)
        for k, v in weights.items():
            if k in valid_keys:
                try:
                    val = float(v)
                    if val < 0:
                        raise HTTPException(status_code=400, detail=f"Weight '{k}' cannot be negative.")
                    merged[k] = val
                except (ValueError, TypeError):
                    raise HTTPException(status_code=400, detail=f"Weight '{k}' must be a valid number.")
        total_w = sum(merged.values())
        if abs(total_w - 100.0) > 0.01:
            raise HTTPException(status_code=400, detail=f"Model weights must sum to exactly 100%. Provided sum: {total_w}%.")

    if threshold is not None:
        try:
            thresh_val = float(threshold)
            if thresh_val < 0 or thresh_val > 100:
                raise HTTPException(status_code=400, detail="Threshold must be between 0 and 100.")
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Threshold must be a valid number.")

    config = service.update_weights(weights, threshold)
    
    # Security Audit Trail logging
    auth_svc = AuthService(db)
    auth_svc.log_audit(
        username=admin_user.username,
        role=admin_user.role,
        action="UPDATE_MODEL_WEIGHTS",
        target="SURVEILLANCE_MODEL_CONFIG",
        details=f"Updated alert thresholds ({threshold}) and model weights ({weights})"
    )

    return {
        "status": "SUCCESS",
        "weights": config.weights,
        "threshold": config.threshold
    }


MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = (".csv", ".xlsx", ".xls")


@router.post("/upload-eod")
async def upload_eod(
    file: UploadFile = File(...),
    admin_user: SysUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    filename = (file.filename or "upload.csv").strip()
    if not any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file format '{filename}'. Permitted formats: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Read with hard size ceiling to protect server memory against DoS
    contents = await file.read(MAX_UPLOAD_SIZE + 1024)
    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed upload size of {MAX_UPLOAD_SIZE // (1024 * 1024)} MB."
        )

    res = service.load_eod_csv(contents, filename)
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    
    # Security Audit Trail logging
    auth_svc = AuthService(db)
    auth_svc.log_audit(
        username=admin_user.username,
        role=admin_user.role,
        action="UPLOAD_EOD_DATA",
        target=filename,
        details=f"Uploaded EOD trade file containing {res.get('processed_records', 0)} records"
    )

    return res
