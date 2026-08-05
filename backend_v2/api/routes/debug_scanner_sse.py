from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from backend_v2.core.dependencies import get_scanner_manager

router = APIRouter()


def _to_table_row(candidate: dict[str, Any]) -> dict[str, Any]:
    # Normalize to the frontend Opportunity shape (LiveScanner.tsx).
    # This is best-effort because scanner_manager.get_candidates() may not contain all fields.
    symbol = candidate.get("symbol") or candidate.get("metadata", {}).get("symbol") or "UNKNOWN"
    metadata = candidate.get("metadata") if isinstance(candidate.get("metadata"), dict) else {}

    expiry = metadata.get("expiry") or candidate.get("expiry") or "—"
    entry = candidate.get("entry") or metadata.get("entry") or 0
    current = candidate.get("current") or metadata.get("current") or 0
    target = candidate.get("target") or metadata.get("target") or 0
    sl = candidate.get("sl") or metadata.get("sl") or metadata.get("stoploss") or 0

    # trend: infer from transaction_type/signal if present
    raw_signal = candidate.get("signal") or metadata.get("signal") or candidate.get("transaction_type") or metadata.get("transaction_type")
    trend = raw_signal or ("BUY_CALL" if str(symbol).endswith("CE") else "BUY_PUT" if str(symbol).endswith("PE") else "WATCH")

    brain_score = candidate.get("brain_score") or metadata.get("brain_score") or candidate.get("score") or metadata.get("score") or 0
    winrate = candidate.get("winrate") or metadata.get("winrate") or candidate.get("probability") or metadata.get("probability") or 0

    lot_size = (
        candidate.get("lot_size")
        or metadata.get("lot_size")
        or candidate.get("contract", {}).get("lot_size")
        or metadata.get("contract", {}).get("lot_size")
        or 1
    )

    def _num(x: Any) -> float:
        try:
            return float(x)
        except Exception:
            return 0.0

    return {
        "symbol": str(symbol),
        "expiry": str(expiry),
        "signal": str(trend),
        "transaction_type": str(trend),
        "entry": _num(entry),
        "current": _num(current),
        "target": _num(target),
        "sl": _num(sl),
        "brain_score": _num(brain_score),
        "winrate": _num(winrate),
        "lot_size": _num(lot_size),
    }


@router.get("/debug/scanner")
async def debug_scanner_stream(scanner_manager=Depends(get_scanner_manager)) -> StreamingResponse:
    async def event_generator():
        # Basic SSE format:
        #   event: message
        #   data: <json>
        #   
        # We periodically snapshot candidates and emit a compact payload.
        poll_interval_sec = 0.75

        while True:
            try:
                candidates = []
                if scanner_manager is not None and hasattr(scanner_manager, "get_candidates"):
                    candidates = scanner_manager.get_candidates() or []

                # Keep payload compact: top N by winrate if present
                def _score(c: dict[str, Any]) -> float:
                    try:
                        w = c.get("winrate")
                        if w is None and isinstance(c.get("metadata"), dict):
                            w = c["metadata"].get("winrate")
                        return float(w or 0)
                    except Exception:
                        return 0.0

                if isinstance(candidates, list) and candidates:
                    candidates_sorted = sorted(candidates, key=_score, reverse=True)[:50]
                else:
                    candidates_sorted = []

                rows = [_to_table_row(c) if isinstance(c, dict) else {"symbol": "UNKNOWN", "expiry": "—"} for c in candidates_sorted]

                payload = {
                    "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "event_type": "SCANNER_SSE_CANDIDATES",
                    "rows": rows,
                }

                yield "event: message\n"
                yield f"data: {json.dumps(payload, default=str)}\n\n"

            except asyncio.CancelledError:
                break
            except Exception:
                # On errors, emit an error message event so frontend can ignore gracefully.
                payload = {
                    "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "event_type": "SCANNER_SSE_ERROR",
                    "rows": [],
                }
                yield "event: message\n"
                yield f"data: {json.dumps(payload, default=str)}\n\n"

            await asyncio.sleep(poll_interval_sec)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

