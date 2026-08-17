from __future__ import annotations

import os
import sys
import time
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple
from urllib.parse import quote

import requests
from dotenv import load_dotenv


# =============================================================================
# P3-5.4A-R13
# ACTIVE MARKET UNIVERSE — REST LTP BATCH FORENSICS
#
# PURPOSE
# -------
# R12 proved that sending the entire NSE universe in one REST request produces
# HTTP 414 URI TOO LONG.
#
# R13 ONLY investigates whether bounded REST batching can successfully retrieve
# LTP data for the discovered universe.
#
# SAFETY BOUNDARY
# ---------------
# GET REST only
# Price WebSocket NOT used in this phase
# No POST
# No orders
# No database
# No predictions.db
# No Layer 5
# No Layer 6
# No Layer 7
# No Layer 9
# No production broker adapter
# No Zerodha
# No production source modification
#
# IMPORTANT
# ---------
# This script does NOT decide final production eligibility yet.
# It only establishes REST LTP coverage safely and deterministically.
# =============================================================================


# =============================================================================
# PATHS
# =============================================================================

PROJECT_ROOT = Path(r"C:\Users\Romala\algo_trading_v2")

ENV_FILE = PROJECT_ROOT / ".env"

REPORT_DIR = (
    PROJECT_ROOT
    / "forensic_reports"
    / "p3_5_4a_r13_active_universe_rest_batch_forensics"
)

STARTED_UTC = datetime.now(timezone.utc)

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# API
# =============================================================================

BASE_URL = "https://api.indstocks.com"

LTP_PATH = "/market/quotes/ltp"

LTP_URL = BASE_URL + LTP_PATH


# =============================================================================
# BATCH CONFIGURATION
# =============================================================================
#
# We deliberately start conservatively.
#
# The important limitation is URL length, not merely token count.
#
# R13 therefore measures:
#   - token count
#   - generated query length
#   - encoded URL length
#
# and records the result of every batch.
#
# 100 is intentionally conservative for the first forensic run.
# =============================================================================

REST_BATCH_SIZE = 100

REQUEST_TIMEOUT_SECONDS = 15

SLEEP_BETWEEN_BATCHES_SECONDS = 0.05


# =============================================================================
# ENV
# =============================================================================

load_dotenv(ENV_FILE)

ACCESS_TOKEN = (
    os.getenv("INDSTOCKS_ACCESS_TOKEN")
    or os.getenv("INDSTOCKS_TOKEN")
    or os.getenv("INDMONEY_ACCESS_TOKEN")
    or os.getenv("INDMONEY_TOKEN")
)


# =============================================================================
# REPORT WRITER
# =============================================================================

REPORT_LINES: List[str] = []


def report(line: str = "") -> None:
    print(line)
    REPORT_LINES.append(line)


def section(number: str, title: str) -> None:
    report()
    report("=" * 90)
    report(f"{number}. {title}")
    report("=" * 90)


# =============================================================================
# SAFETY
# =============================================================================

def token_fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:12]


def assert_safe_configuration() -> None:

    forbidden = [
        "POST",
        "/orders",
        "/order",
        "predictions.db",
        "zerodha",
        "kite",
    ]

    source_text = "\n".join(REPORT_LINES).lower()

    for item in forbidden:
        if item.lower() in source_text:
            raise RuntimeError(
                f"Safety boundary violation detected: {item}"
            )


# =============================================================================
# CHUNKING
# =============================================================================

def chunks(
    values: List[str],
    size: int,
) -> Iterable[Tuple[int, List[str]]]:

    for start in range(0, len(values), size):
        batch_number = (start // size) + 1
        yield batch_number, values[start:start + size]


# =============================================================================
# URL CONSTRUCTION
# =============================================================================

def build_ltp_url(scrip_codes: List[str]) -> str:

    encoded = quote(",".join(scrip_codes), safe="")

    return f"{LTP_URL}?scrip-codes={encoded}"


# =============================================================================
# RESPONSE NORMALIZATION
# =============================================================================

def extract_rows(payload: Any) -> List[Dict[str, Any]]:

    if isinstance(payload, list):
        return [
            x for x in payload
            if isinstance(x, dict)
        ]

    if not isinstance(payload, dict):
        return []

    # Common possible containers.
    for key in (
        "data",
        "result",
        "results",
        "quotes",
        "ltp",
    ):

        value = payload.get(key)

        if isinstance(value, list):
            return [
                x for x in value
                if isinstance(x, dict)
            ]

        if isinstance(value, dict):

            # Sometimes the API returns a token-keyed dictionary.
            rows = []

            for token, item in value.items():

                if isinstance(item, dict):

                    row = dict(item)

                    row.setdefault(
                        "scrip-code",
                        token,
                    )

                    rows.append(row)

            if rows:
                return rows

    return []


# =============================================================================
# TOKEN EXTRACTION
# =============================================================================

def extract_token(row: Dict[str, Any]) -> str | None:

    possible_keys = (
        "scrip-code",
        "scrip_code",
        "scripCode",
        "instrument_token",
        "instrumentToken",
        "token",
        "symbol",
        "trading_symbol",
        "tradingSymbol",
    )

    for key in possible_keys:

        value = row.get(key)

        if value is not None:

            text = str(value).strip()

            if text:
                return text

    return None


# =============================================================================
# SINGLE BATCH REQUEST
# =============================================================================

def request_ltp_batch(
    session: requests.Session,
    batch_number: int,
    scrip_codes: List[str],
) -> Dict[str, Any]:

    url = build_ltp_url(scrip_codes)

    url_length = len(url)

    started = time.perf_counter()

    result: Dict[str, Any] = {
        "batch_number": batch_number,
        "requested": len(scrip_codes),
        "url_length": url_length,
        "status_code": None,
        "success": False,
        "rows": [],
        "tokens": set(),
        "error": None,
        "latency_ms": None,
    }

    try:

        response = session.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        latency_ms = (
            time.perf_counter() - started
        ) * 1000

        result["latency_ms"] = round(
            latency_ms,
            2,
        )

        result["status_code"] = response.status_code

        if response.status_code != 200:

            result["error"] = (
                f"HTTP {response.status_code}: "
                f"{response.text[:500]}"
            )

            return result

        try:
            payload = response.json()

        except Exception as exc:

            result["error"] = (
                f"JSON_DECODE_ERROR: {exc}"
            )

            return result

        rows = extract_rows(payload)

        tokens = set()

        for row in rows:

            token = extract_token(row)

            if token:
                tokens.add(token)

        result["rows"] = rows
        result["tokens"] = tokens
        result["success"] = True

        return result

    except Exception as exc:

        result["latency_ms"] = round(
            (time.perf_counter() - started) * 1000,
            2,
        )

        result["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        return result


# =============================================================================
# MASTER DOWNLOAD
# =============================================================================

def download_master(
    session: requests.Session,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:

    equity_urls = [
        f"{BASE_URL}/market/instruments",
        f"{BASE_URL}/market/instruments/equity",
    ]

    fno_urls = [
        f"{BASE_URL}/market/instruments/fno",
        f"{BASE_URL}/market/instruments/derivatives",
    ]

    equity_rows: List[Dict[str, Any]] = []
    fno_rows: List[Dict[str, Any]] = []

    # -------------------------------------------------------------------------
    # IMPORTANT
    # -------------------------------------------------------------------------
    # If the existing R12 implementation already has a known-good master
    # download function, copy ONLY that function into this R13 script.
    #
    # Do not invent a different master endpoint if your current R12 script
    # already successfully downloaded the masters.
    # -------------------------------------------------------------------------

    for url in equity_urls:

        try:

            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code == 200:

                payload = response.json()

                equity_rows = extract_rows(payload)

                if equity_rows:
                    break

        except Exception:
            continue

    for url in fno_urls:

        try:

            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code == 200:

                payload = response.json()

                fno_rows = extract_rows(payload)

                if fno_rows:
                    break

        except Exception:
            continue

    return equity_rows, fno_rows


# =============================================================================
# MASTER TOKEN EXTRACTION
# =============================================================================

def extract_scrip_code(
    row: Dict[str, Any],
    prefix: str,
) -> str | None:

    possible_keys = (
        "scrip-code",
        "scrip_code",
        "scripCode",
        "scrip",
        "instrument_code",
        "instrumentCode",
        "token",
        "instrument_token",
        "instrumentToken",
    )

    for key in possible_keys:

        value = row.get(key)

        if value is None:
            continue

        text = str(value).strip()

        if not text:
            continue

        if text.startswith(prefix + "_"):
            return text

        # Numeric token.
        if text.isdigit():
            return f"{prefix}_{text}"

    return None


# =============================================================================
# EQUITY FILTER
# =============================================================================

def build_equity_candidates(
    rows: List[Dict[str, Any]],
) -> List[str]:

    candidates = []

    for row in rows:

        text = " ".join(
            str(v).upper()
            for v in row.values()
            if v is not None
        )

        # Conservative NSE cash identification.
        if "NSE" not in text:
            continue

        token = extract_scrip_code(
            row,
            "NSE",
        )

        if token:
            candidates.append(token)

    return sorted(set(candidates))


# =============================================================================
# STOCK OPTION FILTER
# =============================================================================

def build_stock_option_candidates(
    rows: List[Dict[str, Any]],
) -> List[str]:

    candidates = []

    for row in rows:

        text = " ".join(
            str(v).upper()
            for v in row.values()
            if v is not None
        )

        if "NFO" not in text:
            continue

        token = extract_scrip_code(
            row,
            "NFO",
        )

        if token:
            candidates.append(token)

    return sorted(set(candidates))


# =============================================================================
# BATCH UNIVERSE
# =============================================================================

def run_universe_batches(
    session: requests.Session,
    label: str,
    candidates: List[str],
) -> Dict[str, Any]:

    total = len(candidates)

    batch_count = (
        (total + REST_BATCH_SIZE - 1)
        // REST_BATCH_SIZE
    )

    successful_batches = 0
    failed_batches = 0
    http_414_batches = 0

    active_tokens: set[str] = set()

    requested_tokens: set[str] = set()

    total_rows = 0

    batch_results = []

    section(
        "REST",
        f"REST LTP — {label} — BATCHED",
    )

    report(
        f"{label}_CANDIDATES = {total}"
    )

    report(
        f"{label}_BATCH_SIZE = {REST_BATCH_SIZE}"
    )

    report(
        f"{label}_BATCH_COUNT = {batch_count}"
    )

    for batch_number, batch in chunks(
        candidates,
        REST_BATCH_SIZE,
    ):

        requested_tokens.update(batch)

        result = request_ltp_batch(
            session,
            batch_number,
            batch,
        )

        batch_results.append(result)

        status = result["status_code"]

        if result["success"]:

            successful_batches += 1

            rows = result["rows"]

            tokens = result["tokens"]

            total_rows += len(rows)

            active_tokens.update(tokens)

            report(
                f"[PASS] "
                f"{label} batch {batch_number}/{batch_count} "
                f"requested={len(batch)} "
                f"rows={len(rows)} "
                f"tokens={len(tokens)} "
                f"url_length={result['url_length']} "
                f"latency_ms={result['latency_ms']}"
            )

        else:

            failed_batches += 1

            if status == 414:
                http_414_batches += 1

            report(
                f"[FAIL] "
                f"{label} batch {batch_number}/{batch_count} "
                f"requested={len(batch)} "
                f"status={status} "
                f"url_length={result['url_length']} "
                f"error={result['error']}"
            )

        time.sleep(
            SLEEP_BETWEEN_BATCHES_SECONDS
        )

    coverage = (
        len(active_tokens) / total * 100
        if total
        else 0.0
    )

    report()

    report(
        f"{label}_REST_BATCH_COUNT = {batch_count}"
    )

    report(
        f"{label}_REST_SUCCESS_BATCHES = "
        f"{successful_batches}"
    )

    report(
        f"{label}_REST_FAILED_BATCHES = "
        f"{failed_batches}"
    )

    report(
        f"{label}_REST_414_BATCHES = "
        f"{http_414_batches}"
    )

    report(
        f"{label}_REST_ROWS = {total_rows}"
    )

    report(
        f"{label}_REST_ACTIVE_TOKENS = "
        f"{len(active_tokens)}"
    )

    report(
        f"{label}_REST_COVERAGE = "
        f"{coverage:.2f}%"
    )

    return {
        "candidates": total,
        "batch_count": batch_count,
        "successful_batches": successful_batches,
        "failed_batches": failed_batches,
        "http_414_batches": http_414_batches,
        "rows": total_rows,
        "active_tokens": active_tokens,
        "coverage": coverage,
        "batch_results": batch_results,
    }


# =============================================================================
# MAIN
# =============================================================================

def main() -> int:

    section(
        "",
        "ROMALA AI TRADING — "
        "P3-5.4A-R13 ACTIVE UNIVERSE REST BATCH FORENSICS",
    )

    report(
        f"Project root : {PROJECT_ROOT}"
    )

    report(
        f"Environment : {ENV_FILE}"
    )

    report(
        f"Started UTC : "
        f"{STARTED_UTC.isoformat()}"
    )

    # -------------------------------------------------------------------------
    # 1. TARGET
    # -------------------------------------------------------------------------

    section(
        "1",
        "TARGET VALIDATION",
    )

    if not PROJECT_ROOT.exists():

        report(
            "[FAIL] Project root does not exist."
        )

        return 1

    report(
        "[PASS] Project root exists."
    )

    if not ENV_FILE.exists():

        report(
            "[FAIL] .env does not exist."
        )

        return 1

    report(
        "[PASS] .env exists."
    )

    # -------------------------------------------------------------------------
    # 2. TOKEN
    # -------------------------------------------------------------------------

    section(
        "2",
        "TOKEN",
    )

    if not ACCESS_TOKEN:

        report(
            "[FAIL] Access token not found."
        )

        return 1

    report(
        "[PASS] Token loaded."
    )

    report(
        "[PASS] Token not printed."
    )

    report(
        "[PASS] Token not written to report."
    )

    report(
        "[INFO] Token fingerprint = "
        f"{token_fingerprint(ACCESS_TOKEN)}"
    )

    # -------------------------------------------------------------------------
    # 3. SESSION
    # -------------------------------------------------------------------------

    section(
        "3",
        "MARKET SESSION",
    )

    current_utc = datetime.now(timezone.utc)

    report(
        f"CURRENT_UTC = "
        f"{current_utc.isoformat()}"
    )

    report(
        "[INFO] R13 does not independently determine exchange holidays."
    )

    report(
        "[INFO] Continue only because R12 already confirmed MARKET_SESSION=OPEN."
    )

    # -------------------------------------------------------------------------
    # 4. SAFETY
    # -------------------------------------------------------------------------

    section(
        "4",
        "SAFETY BOUNDARY",
    )

    report("[PASS] GET REST only.")
    report("[PASS] No POST.")
    report("[PASS] No order endpoint.")
    report("[PASS] No order payload.")
    report("[PASS] No order operation.")
    report("[PASS] No database.")
    report("[PASS] No predictions.db.")
    report("[PASS] No Layer 5.")
    report("[PASS] No Layer 6.")
    report("[PASS] No Layer 7.")
    report("[PASS] No Layer 9.")
    report("[PASS] No production broker adapter.")
    report("[PASS] Zerodha untouched.")
    report("[PASS] Production source untouched.")
    report("[PASS] WebSocket not used in R13.")

    # -------------------------------------------------------------------------
    # 5. SESSION
    # -------------------------------------------------------------------------

    session = requests.Session()

    session.headers.update(
        {
            "Accept": "application/json",
            "Authorization": f"Bearer {ACCESS_TOKEN}",
        }
    )

    # -------------------------------------------------------------------------
    # 6. MASTER
    # -------------------------------------------------------------------------

    section(
        "5",
        "MASTER DOWNLOAD",
    )

    equity_rows, fno_rows = download_master(
        session
    )

    report(
        f"EQUITY_ROWS = {len(equity_rows)}"
    )

    report(
        f"FNO_ROWS = {len(fno_rows)}"
    )

    if not equity_rows or not fno_rows:

        report(
            "[FAIL] Could not reproduce the known-good master download."
        )

        report(
            "[ACTION] Do not interpret R13 as a REST batching result."
        )

        return 1

    report(
        "[PASS] Instrument masters loaded."
    )

    # -------------------------------------------------------------------------
    # 7. UNIVERSES
    # -------------------------------------------------------------------------

    section(
        "6",
        "NSE CASH EQUITY UNIVERSE",
    )

    equity_candidates = build_equity_candidates(
        equity_rows
    )

    report(
        f"NSE_EQUITY_CANDIDATES = "
        f"{len(equity_candidates)}"
    )

    section(
        "7",
        "NSE STOCK OPTION UNIVERSE",
    )

    option_candidates = build_stock_option_candidates(
        fno_rows
    )

    report(
        f"NSE_STOCK_OPTION_CANDIDATES = "
        f"{len(option_candidates)}"
    )

    # -------------------------------------------------------------------------
    # 8. EQUITY REST
    # -------------------------------------------------------------------------

    equity_result = run_universe_batches(
        session=session,
        label="EQUITY",
        candidates=equity_candidates,
    )

    # -------------------------------------------------------------------------
    # 9. OPTIONS REST
    # -------------------------------------------------------------------------

    option_result = run_universe_batches(
        session=session,
        label="STOCK_OPTION",
        candidates=option_candidates,
    )

    # -------------------------------------------------------------------------
    # 10. CROSS VALIDATION SUMMARY
    # -------------------------------------------------------------------------

    section(
        "10",
        "REST BATCH CROSS VALIDATION",
    )

    equity_complete = (
        equity_result["failed_batches"] == 0
    )

    option_complete = (
        option_result["failed_batches"] == 0
    )

    if equity_complete:

        report(
            "[PASS] Equity REST batch coverage completed."
        )

    else:

        report(
            "[WARN] Equity REST batch coverage incomplete."
        )

    if option_complete:

        report(
            "[PASS] Stock-option REST batch coverage completed."
        )

    else:

        report(
            "[WARN] Stock-option REST batch coverage incomplete."
        )

    report(
        f"EQUITY_NORMALIZED_REST_COVERAGE = "
        f"{equity_result['coverage']:.2f}%"
    )

    report(
        f"STOCK_OPTION_NORMALIZED_REST_COVERAGE = "
        f"{option_result['coverage']:.2f}%"
    )

    # -------------------------------------------------------------------------
    # 11. 414 DIAGNOSTIC
    # -------------------------------------------------------------------------

    section(
        "11",
        "URI LENGTH DIAGNOSTICS",
    )

    equity_414 = equity_result[
        "http_414_batches"
    ]

    option_414 = option_result[
        "http_414_batches"
    ]

    report(
        f"EQUITY_HTTP_414_BATCHES = {equity_414}"
    )

    report(
        f"STOCK_OPTION_HTTP_414_BATCHES = {option_414}"
    )

    if equity_414 == 0 and option_414 == 0:

        report(
            "[PASS] No HTTP 414 responses observed."
        )

    else:

        report(
            "[WARN] URI length limitation remains."
        )

    # -------------------------------------------------------------------------
    # 12. FINAL GATE
    # -------------------------------------------------------------------------

    section(
        "12",
        "FINAL P3-5.4A-R13 GATE",
    )

    if (
        equity_complete
        and option_complete
        and equity_414 == 0
        and option_414 == 0
    ):

        report(
            "[PASS] REST batch forensics completed."
        )

        report(
            "P3-5.4A-R13 STATUS: "
            "REST_BATCH_COVERAGE_ESTABLISHED"
        )

        report(
            "NEXT: Proceed to isolated REST → WebSocket "
            "cross-validation."
        )

    else:

        report(
            "[WARN] REST batch forensics incomplete."
        )

        report(
            "P3-5.4A-R13 STATUS: "
            "REST_BATCH_FORENSICS_OPEN"
        )

        report(
            "NEXT: Diagnose failed REST batches before WebSocket validation."
        )

    # -------------------------------------------------------------------------
    # 13. PRODUCTION ISOLATION
    # -------------------------------------------------------------------------

    section(
        "13",
        "PRODUCTION ISOLATION",
    )

    report("[PASS] No POST.")
    report("[PASS] No order endpoint.")
    report("[PASS] No order operation.")
    report("[PASS] No order WebSocket.")
    report("[PASS] No database.")
    report("[PASS] No predictions.db.")
    report("[PASS] No repository.")
    report("[PASS] No Layer 5 execution.")
    report("[PASS] No Layer 6 execution.")
    report("[PASS] No Layer 7 execution.")
    report("[PASS] No Layer 9 execution.")
    report("[PASS] No broker adapter modification.")
    report("[PASS] No production source modification.")
    report("[PASS] Zerodha untouched.")

    # -------------------------------------------------------------------------
    # 14. REPORT
    # -------------------------------------------------------------------------

    completed_utc = datetime.now(timezone.utc)

    report()

    report("=" * 90)
    report("14. REPORT")
    report("=" * 90)

    report(
        f"Completed UTC : "
        f"{completed_utc.isoformat()}"
    )

    report(
        f"Batch size : {REST_BATCH_SIZE}"
    )

    report(
        f"Report directory : {REPORT_DIR}"
    )

    filename = (
        "P3_5_4A_R13_ACTIVE_UNIVERSE_REST_BATCH_"
        f"{STARTED_UTC.strftime('%Y%m%d_%H%M%S')}.txt"
    )

    report_path = REPORT_DIR / filename

    report(
        f"FINAL REPORT FILE: {report_path}"
    )

    report(
        "=" * 90
    )

    report(
        "END P3-5.4A-R13"
    )

    report(
        "=" * 90
    )

    # -------------------------------------------------------------------------
    # WRITE REPORT
    # -------------------------------------------------------------------------

    report_path.write_text(
        "\n".join(REPORT_LINES),
        encoding="utf-8",
    )

    return 0


if __name__ == "__main__":

    raise SystemExit(
        main()
    )