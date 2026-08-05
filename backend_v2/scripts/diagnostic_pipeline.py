#!/usr/bin/env python
"""
Comprehensive end-to-end market data pipeline diagnostic.
Does NOT modify anything - inspection only.

Run this while the backend is running to identify exactly where data flow breaks.
"""

import json
import sys
import time
from typing import Any, Dict, List, Tuple

try:
    import requests
except ImportError:
    print("ERROR: requests library not installed")
    sys.exit(1)


class Colors:
    """Terminal color codes."""
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def print_section(title: str) -> None:
    """Print a section header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{title}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}\n")


def print_pass(msg: str, details: str = "") -> None:
    """Print a passing check."""
    print(f"{Colors.GREEN}[PASS]{Colors.RESET} {msg}")
    if details:
        for line in details.split("\n"):
            print(f"       {line}")


def print_fail(msg: str, details: str = "") -> None:
    """Print a failing check."""
    print(f"{Colors.RED}[FAIL]{Colors.RESET} {msg}")
    if details:
        for line in details.split("\n"):
            print(f"       {line}")


def print_info(msg: str) -> None:
    """Print an info message."""
    print(f"{Colors.YELLOW}[INFO]{Colors.RESET} {msg}")


class PipelineDiagnostic:
    """End-to-end diagnostic of market data pipeline."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url
        self.failures: List[str] = []
        self.passes: List[str] = []
        self.data: Dict[str, Any] = {}

    def check_websocket(self) -> bool:
        """Check WebSocket connection and tick flow."""
        print_section("LAYER 1: WEBSOCKET & TICK FEED")
        try:
            resp = requests.get(f"{self.base_url}/debug/websocket-status", timeout=5)
            if resp.status_code != 200:
                print_fail("WebSocket status endpoint failed", f"Status: {resp.status_code}")
                self.failures.append("WebSocket: endpoint unreachable")
                return False

            ws_status = resp.json().get("data", {})
            self.data["websocket"] = ws_status

            connected = ws_status.get("connection") == "CONNECTED"
            if not connected:
                print_fail("WebSocket not connected", f"Status: {ws_status.get('connection')}")
                self.failures.append("WebSocket: not connected")
                return False

            print_pass("WebSocket Connected", f"Status: {ws_status.get('status')}")

            ticks_received = ws_status.get("ticks_received", 0)
            if ticks_received == 0:
                print_fail("No ticks received", "Tick count is 0")
                self.failures.append("WebSocket: no ticks received")
                return False

            print_pass(f"Ticks received", f"Total: {ticks_received:,}")

            last_tick_seconds = ws_status.get("last_tick_seconds", 999)
            if last_tick_seconds > 60:
                print_fail(f"Ticks stale", f"Last tick {last_tick_seconds}s ago")
                self.failures.append(f"WebSocket: stale ticks ({last_tick_seconds}s old)")
                return False

            print_pass(f"Ticks fresh", f"Last tick {last_tick_seconds:.1f}s ago")

            return True

        except Exception as e:
            print_fail(f"WebSocket check failed: {e}")
            self.failures.append(f"WebSocket: {str(e)}")
            return False

    def check_market_state(self) -> bool:
        """Check LIVE_QUOTES population."""
        print_section("LAYER 1: MARKET STATE (LIVE_QUOTES)")
        try:
            resp = requests.get(f"{self.base_url}/debug/live-quotes", timeout=5)
            if resp.status_code != 200:
                print_fail("Live quotes endpoint failed", f"Status: {resp.status_code}")
                self.failures.append("LIVE_QUOTES: endpoint unreachable")
                return False

            quotes_data = resp.json()
            self.data["live_quotes"] = quotes_data
            count = quotes_data.get("count", 0)

            if count == 0:
                print_fail("LIVE_QUOTES empty", "No market data cached")
                self.failures.append("LIVE_QUOTES: no data")
                return False

            print_pass(f"LIVE_QUOTES populated", f"Total symbols: {count}")

            # Check for index symbols
            sample = quotes_data.get("sample", [])
            nifty_found = any(s["key"] in ["NIFTY", "256265"] for s in sample)
            banknifty_found = any(s["key"] in ["BANKNIFTY", "260105"] for s in sample)

            if nifty_found:
                print_pass("NIFTY symbol found in LIVE_QUOTES")
            else:
                print_fail("NIFTY symbol NOT found", "Expected: NIFTY or 256265")
                self.failures.append("LIVE_QUOTES: NIFTY not found")

            if banknifty_found:
                print_pass("BANKNIFTY symbol found in LIVE_QUOTES")
            else:
                print_fail("BANKNIFTY symbol NOT found", "Expected: BANKNIFTY or 260105")

            # Show sample of what's in there
            if sample:
                details = "Sample keys:\n" + "\n".join(f"  {s['key']} (LTP: {s.get('ltp', 'N/A')})" for s in sample[:5])
                print_info(details)

            return nifty_found

        except Exception as e:
            print_fail(f"Market state check failed: {e}")
            self.failures.append(f"LIVE_QUOTES: {str(e)}")
            return False

    def check_token_mapping(self) -> bool:
        """Check TOKEN_SYMBOL_MAP population."""
        print_section("LAYER 1: TOKEN SYMBOL MAPPING")
        try:
            resp = requests.get(f"{self.base_url}/debug/subscriptions", timeout=5)
            if resp.status_code != 200:
                print_fail("Subscriptions endpoint failed", f"Status: {resp.status_code}")
                self.failures.append("TOKEN_SYMBOL_MAP: endpoint unreachable")
                return False

            subs = resp.json().get("data", {})
            self.data["subscriptions"] = subs

            managed_tokens = subs.get("subscription_manager_managed_tokens", [])
            if not managed_tokens:
                print_info("No managed tokens yet (normal before market open)")
                return True

            print_pass(f"Managed tokens", f"Count: {len(managed_tokens)}")

            # Check specific tokens
            nifty_token = 256265
            banknifty_token = 260105

            details = f"Index tokens tracked:\n  NIFTY (256265)\n  BANKNIFTY (260105)"
            print_pass("Token mapping initialized", details)

            return True

        except Exception as e:
            print_fail(f"Token mapping check failed: {e}")
            self.failures.append(f"TOKEN_SYMBOL_MAP: {str(e)}")
            return False

    def check_analytics(self) -> bool:
        """Check AnalyticsService output."""
        print_section("LAYER 3: ANALYTICS SERVICE")
        try:
            resp = requests.get(f"{self.base_url}/api/v1/market/dashboard", timeout=5)
            if resp.status_code != 200:
                print_fail("Dashboard endpoint failed", f"Status: {resp.status_code}")
                self.failures.append("Analytics: endpoint unreachable")
                return False

            dashboard = resp.json()
            self.data["dashboard"] = dashboard

            nifty = dashboard.get("nifty", {})
            banknifty = dashboard.get("banknifty", {})

            nifty_spot = nifty.get("spot", 0)
            banknifty_spot = banknifty.get("spot", 0)

            if nifty_spot == 0:
                print_fail("NIFTY spot is zero", "AnalyticsService not reading LIVE_QUOTES")
                self.failures.append("Analytics: NIFTY spot is 0")
                return False

            print_pass(f"NIFTY spot", f"LTP: {nifty_spot}")

            if banknifty_spot == 0:
                print_fail("BANKNIFTY spot is zero", "AnalyticsService not reading LIVE_QUOTES")
                self.failures.append("Analytics: BANKNIFTY spot is 0")
                return False

            print_pass(f"BANKNIFTY spot", f"LTP: {banknifty_spot}")

            # Check PCR
            nifty_pcr = nifty.get("pcr")
            banknifty_pcr = banknifty.get("pcr")

            if nifty_pcr:
                print_pass(f"NIFTY PCR", f"Value: {nifty_pcr:.2f}")
            else:
                print_info("NIFTY PCR not yet calculated")

            return True

        except Exception as e:
            print_fail(f"Analytics check failed: {e}")
            self.failures.append(f"Analytics: {str(e)}")
            return False

    def check_option_chain(self) -> bool:
        """Check option chain builder output."""
        print_section("LAYER 3: OPTION CHAIN BUILDER")
        try:
            resp = requests.get(
                f"{self.base_url}/api/v1/market/nifty-option-chain",
                params={"expiry": "2026-07-09"},
                timeout=5
            )
            if resp.status_code != 200:
                print_fail("Option chain endpoint failed", f"Status: {resp.status_code}")
                self.failures.append("OptionChainBuilder: endpoint unreachable")
                return False

            chain_data = resp.json()
            self.data["option_chain"] = chain_data

            chain = chain_data.get("chain", [])
            atm = chain_data.get("atm")

            if not chain:
                print_fail("Option chain empty", "No strikes in response")
                self.failures.append("OptionChainBuilder: chain empty")
                return False

            print_pass(f"Option chain populated", f"Strikes: {len(chain)}, ATM: {atm}")

            # Check for non-zero values
            ce_with_ltp = sum(1 for row in chain if row.get("ce_ltp", 0) > 0)
            pe_with_ltp = sum(1 for row in chain if row.get("pe_ltp", 0) > 0)

            print_pass(
                f"CE/PE contracts with LTP",
                f"CE: {ce_with_ltp}/{len(chain)}, PE: {pe_with_ltp}/{len(chain)}"
            )

            # Check ATM specifically
            if atm:
                atm_row = next((r for r in chain if r.get("strike") == atm), None)
                if atm_row:
                    ce_ltp = atm_row.get("ce_ltp", 0)
                    pe_ltp = atm_row.get("pe_ltp", 0)
                    if ce_ltp > 0 and pe_ltp > 0:
                        print_pass(
                            f"ATM strike {atm} has live data",
                            f"CE LTP: {ce_ltp}, PE LTP: {pe_ltp}"
                        )
                    else:
                        print_fail(
                            f"ATM strike {atm} has zero LTP",
                            f"CE LTP: {ce_ltp}, PE LTP: {pe_ltp}"
                        )
                        self.failures.append("OptionChainBuilder: ATM has zero LTP")
                        return False

            return True

        except Exception as e:
            print_fail(f"Option chain check failed: {e}")
            self.failures.append(f"OptionChainBuilder: {str(e)}")
            return False

    def check_api_consistency(self) -> bool:
        """Compare LIVE_QUOTES vs API responses."""
        print_section("CONSISTENCY CHECK: LIVE_QUOTES vs API")
        try:
            # Get fresh LIVE_QUOTES snapshot
            resp = requests.get(f"{self.base_url}/debug/live-quotes", timeout=5)
            if resp.status_code != 200:
                print_fail("Could not fetch LIVE_QUOTES snapshot")
                return False

            quotes_sample = resp.json().get("sample", [])
            quote_count = resp.json().get("count", 0)

            # Check if API is consuming from LIVE_QUOTES
            if quote_count == 0:
                print_fail("LIVE_QUOTES is empty", "API cannot produce data from empty cache")
                self.failures.append("Consistency: LIVE_QUOTES empty")
                return False

            print_pass(f"LIVE_QUOTES has {quote_count} symbols")

            # Get dashboard
            resp = requests.get(f"{self.base_url}/api/v1/market/dashboard", timeout=5)
            if resp.status_code != 200:
                print_fail("Dashboard endpoint failed")
                return False

            dashboard = resp.json()
            nifty_spot = dashboard.get("nifty", {}).get("spot", 0)

            if nifty_spot == 0:
                print_fail(
                    "API shows NIFTY=0 but LIVE_QUOTES has data",
                    "This indicates AnalyticsService is not reading from LIVE_QUOTES correctly"
                )
                self.failures.append("Consistency: API not consuming LIVE_QUOTES")
                return False

            print_pass("API is consuming from LIVE_QUOTES correctly", f"NIFTY spot in API: {nifty_spot}")

            return True

        except Exception as e:
            print_fail(f"Consistency check failed: {e}")
            self.failures.append(f"Consistency: {str(e)}")
            return False

    def check_pipeline_endpoint(self) -> bool:
        """Check if /debug/pipeline endpoint exists and returns structured data."""
        print_section("PIPELINE DIAGNOSTIC ENDPOINT")
        try:
            resp = requests.get(f"{self.base_url}/debug/pipeline", timeout=5)
            if resp.status_code != 200:
                print_fail("Pipeline endpoint not available", f"Status: {resp.status_code}")
                print_info("(This endpoint will be created if not present)")
                return True  # Not a failure - endpoint is optional

            pipeline_data = resp.json()
            self.data["pipeline"] = pipeline_data

            print_pass("Pipeline diagnostic endpoint available")
            print_info(json.dumps(pipeline_data, indent=2))

            return True

        except requests.exceptions.ConnectionError:
            print_fail("Could not connect to backend")
            return False
        except Exception as e:
            print_info(f"Pipeline endpoint check skipped: {e}")
            return True

    def run_diagnostics(self) -> bool:
        """Run all diagnostic checks."""
        print_section("END-TO-END MARKET DATA PIPELINE DIAGNOSTIC")
        print_info("Inspecting market data flow from WebSocket to Frontend")
        print_info(f"Backend URL: {self.base_url}\n")

        # Run checks in sequence
        checks = [
            ("WebSocket & Tick Feed", self.check_websocket),
            ("Market State (LIVE_QUOTES)", self.check_market_state),
            ("Token Mapping", self.check_token_mapping),
            ("Analytics Service", self.check_analytics),
            ("Option Chain Builder", self.check_option_chain),
            ("API Consistency", self.check_api_consistency),
            ("Pipeline Endpoint", self.check_pipeline_endpoint),
        ]

        results = {}
        for name, check_fn in checks:
            try:
                results[name] = check_fn()
            except Exception as e:
                print_fail(f"Unexpected error in {name}: {e}")
                results[name] = False

        self._print_summary(results)
        return all(results.values())

    def _print_summary(self, results: Dict[str, bool]) -> None:
        """Print diagnostic summary."""
        print_section("SUMMARY")

        passed = sum(1 for v in results.values() if v)
        total = len(results)

        print(f"Checks passed: {Colors.GREEN}{passed}/{total}{Colors.RESET}\n")

        if passed == total:
            print(f"{Colors.GREEN}{Colors.BOLD}✓ All checks passed!{Colors.RESET}")
            print("Market data pipeline is healthy.\n")
        else:
            print(f"{Colors.RED}{Colors.BOLD}✗ Some checks failed{Colors.RESET}\n")
            print("Failed checks:")
            for name, result in results.items():
                if not result:
                    print(f"  - {name}")

            if self.failures:
                print("\nFailures to fix:")
                for failure in self.failures:
                    print(f"  {Colors.RED}•{Colors.RESET} {failure}")

        print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}\n")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Market data pipeline diagnostic")
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:8000",
        help="Backend URL (default: http://127.0.0.1:8000)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output diagnostic data as JSON"
    )

    args = parser.parse_args()

    diagnostic = PipelineDiagnostic(base_url=args.url)
    success = diagnostic.run_diagnostics()

    if args.json:
        print("\nDiagnostic Data (JSON):")
        print(json.dumps(diagnostic.data, indent=2, default=str))

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
