"""Consolidate OptionChainManager.refresh() -> AnalyticsService.refresh_symbol()."""
import pathlib

# ---- Step 1: Add refresh_symbol() to analytics_service.py ----
path = pathlib.Path("backend_v2/layer3_optionchain/analytics_service.py")
txt = path.read_text(encoding="utf-8")

refresh_method = '''
    def refresh_symbol(self, symbol: str, spot: float | None = None, chain: list[dict[str, Any]] | None = None, expiry: str | None = None) -> bool:
        """Single-source-of-truth for option chain rebuild.

        Builds the chain (if not provided), validates non-zero LTP,
        builds the snapshot, updates all caches, persists to disk,
        and publishes OPTION_CHAIN_UPDATED_EVENT.

        Args:
            symbol: Index symbol (NIFTY / BANKNIFTY).
            spot: Current spot price. If None, resolved from LIVE_QUOTES.
            chain: Pre-built chain list. If None, built from live quotes.
            expiry: Target expiry date string.

        Returns:
            True if the cache was updated, False if skipped (no data).
        """
        now = time.time()

        # Resolve spot if not provided
        if spot is None:
            with MARKET_STATE_LOCK:
                live_keys = ["NIFTY 50Let me write the fix script as a file and then execute it:

<create_file>
<path>c:/Users/Romala/algo_trading_v2/scripts/consolidate.py</path>
<content>"""Consolidate OptionChainManager.refresh() -> AnalyticsService.refresh_symbol()"""
import pathlib

# 1. Add refresh_symbol() to analytics_service.py
path = pathlib.Path("backend_v2/layer3_optionchain/analytics_service.py")
txt = path.read_text(encoding="utf-8")

refresh_method = """    def refresh_symbol(self, symbol: str, spot: float | None = None, chain: list[dict[str, Any]] | None = None, expiry: str | None = None) -> bool:
        """Single-source-of-truth for option chain rebuild.

        Builds the chain (if not provided), validates non-zero LTP,
        builds the snapshot, updates all caches, persists to disk,
        and publishes OPTION_CHAIN_UPDATED_EVENT.

        Args:
            symbol: Index symbol (NIFTY / BANKNIFTY).
            spot: Current spot price. If None, resolved from LIVE_QUOTES.
            chain: Pre-built chain list. If None, built from live quotes.
            expiry: Target expiry date string.

        Returns:
            True if the cache was updated, False if skipped (no data).
        """"
        now = time.time()

        # Resolve spot if not provided
        if spot is None:
            with MARKET_STATE_LOCK:
                live_keys = ["NIFTY 50", "NIFTY"] if symbol == "NIFTY" else ["NIFTY BANK", "BANKNIFTY"]
                index_quote = {}
                for key in live_keys:
                    index_quote = LIVE_QUOTES.get(key, {})
                    if index_quote and isinstance(index_quote, dict) and (index_quote.get("ltp") or index_quote.get("last_price")):
                        break
                if not index_quote or not isinstance(index_quote, dict):
                    index_quote = LAST_KNOWN_QUOTES.get(symbol, {})
            spot = index_quote.get("ltp")

        if spot is None:
            return False

        # Build chain from live quotes if not provided
        if not chain:
            chain = self._build_chain_from_live_quotes(symbol, expiry)

        # CRITICAL: Do NOT overwrite cache with all-zero data
        if not self._has_non_zero_ltp(chain) and symbol in self.option_chain_cache:
            self.option_chain_cache[symbol]["spot"] = float(spot)
            if self.latest_snapshot is not None:
                self.latest_snapshot["spot"] = float(spot)
            return False

        snapshot = self.chain_builder.build_snapshot(symbol, chain, float(spot), expiry)
        self.latest_snapshot = snapshot
        self.option_chain_cache[symbol] = snapshot
        self.chain_analytics_cache[symbol] = {
            "pcr": snapshot.get("pcr"),
            "max_pain": snapshot.get("max_pain"),
            "flow_bias": snapshot.get("flow_bias"),
            "expiry_state": snapshot.get("expiry_state"),
            "quality": snapshot.get("chain_quality", {}).get("quality"),
        }
        self.expiry_cache[symbol] = self.expiry_manager.get_available_expiries(symbol)

        # Persist to disk
        option_chain_snapshot_service.save(symbol, snapshot)

        # Publish event
        self.bus.publish_sync("OPTION_CHAIN_UPDATED_EVENT", snapshot)
        return True

"""

if "def handle_tick" in txt:
    # Insert refresh_symbol BEFORE handle_tick
    txt = txt.replace(
        "    def handle_tick(self, payload: dict[str, Any] | None = None, **kwargs) -> None:",
        refresh_method + "    def handle_tick(self, payload: dict[str, Any] | None = None, **kwargs) -> None:"
    )
    path.write_text(txt, encoding="utf-8")
    print("1. Added refresh_symbol() to analytics_service.py")
else:
    print("1. ERROR: handle_tick not found in analytics_service.py")

# 2. Read again and simplify handle_tick body
txt = path.read_text(encoding="utf-8")

old_body_start = """            # If spot is still None after fallbacks, skip rebuild (no data available yet)
            if spot is None:
                return

            # If no chain provided, build from live quotes
            if not chain:
                chain = self._build_chain_from_live_quotes(symbol, expiry)

            # CRITICAL: If the built chain has no non-zero LTP, do NOT overwrite
            # the cached snapshot. This prevents the cache from being corrupted
            # with all-zero data when LIVE_QUOTES is stale/empty (market closed,
            # WebSocket disconnected, cleanup_stale_quotes ran).
            if not self._has_non_zero_ltp(chain) and symbol in self.option_chain_cache:
                # Only update spot in the existing cache for accurate display
                self.option_chain_cache[symbol]["spot"] = float(spot) if spot is not None else self.option_chain_cache[symbol].get("spot", 0)
                if self.latest_snapshot is not None:
                    self.latest_snapshot["spot"] = float(spot) if spot is not None else self.latest_snapshot.get("spot", 0)
                return

            # Record rebuild time AFTER successful data check
            self._last_rebuild_time[symbol] = now

            snapshot = self.chain_builder.build_snapshot(symbol, chain, float(spot), expiry)
            self.latest_snapshot = snapshot
            self.option_chain_cache[symbol] = snapshot
            self.chain_analytics_cache[symbol] = {
                "pcr": snapshot.get("pcr"),
                "max_pain": snapshot.get("max_pain"),
                "flow_bias": snapshot.get("flow_bias"),
                "expiry_state": snapshot.get("expiry_state"),
                "quality": snapshot.get("chain_quality", {}).get("quality"),
            }
            self.expiry_cache[symbol] = self.expiry_manager.get_available_expiries(symbol)

            # Persist the valid snapshot to disk so it survives restarts
            option_chain_snapshot_service.save(symbol, snapshot)

            self.bus.publish_sync("OPTION_CHAIN_UPDATED_EVENT", snapshot)"""

new_body = """            # If spot is still None after fallbacks, skip rebuild (no data available yet)
            if spot is None:
                return

            # Delegate to refresh_symbol for the unified rebuild pipeline
            if self.refresh_symbol(symbol, spot=spot, chain=chain, expiry=expiry):
                # Record rebuild time only if cache was actually updated
                self._last_rebuild_time[symbol] = now"""

if old_body_start in txt:
    txt = txt.replace(old_body_start, new_body)
    path.write_text(txt, encoding="utf-8")
    print("2. Simplified handle_tick body to use refresh_symbol()")
else:
    print("2. WARNING: handle_tick old body not found - checking for whitespace differences")
    # Try with different indentation
    import re
    matches = list(re.finditer(r"# If spot is still None after fallbacks", txt))
    print(f"   Found {len(matches)} matches for the marker text")

# 3. Simplify OptionChainManager.refresh()
path2 = pathlib.Path("backend_v2/layer3_optionchain/option_chain_manager.py")
txt2 = path2.read_text(encoding="utf-8")

old_refresh = """    def refresh(self) -> None:
        """Refresh option chain by triggering analytics re-computation.
        Called by SchedulerRuntime during prediction cycles.

        CRITICAL: Only overwrites the cache if the rebuilt chain has non-zero
        LTP data. Prevents the dashboard from showing zeros when LIVE_QUOTES
        is stale/empty (market closed, WebSocket disconnected).
        """"
        if self.analytics_service:
            for symbol in ["NIFTY", "BANKNIFTY"]:
                try:
                    chain = self.analytics_service._build_chain_from_live_quotes(symbol)
                    if chain:
                        from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
                        spot_tokens = {"NIFTY": 256265, "BANKNIFTY": 260105}
                        spot_token = spot_tokens.get(symbol)
                        with MARKET_STATE_LOCK:
                            spot_quote = LIVE_QUOTES.get(spot_token, {})
                        spot = spot_quote.get("ltp", 0.0)

                        # CRITICAL: Only overwrite cache if chain has non-zero data
                        if not self.analytics_service._has_non_zero_ltp(chain):
                            if symbol in self.analytics_service.option_chain_cache:
                                self.analytics_service.option_chain_cache[symbol]["spot"] = float(spot) if spot else self.analytics_service.option_chain_cache[symbol].get("spot", 0)
                            if self.analytics_service.latest_snapshot is not None:
                                self.analytics_service.latest_snapshot["spot"] = float(spot) if spot else self.analytics_service.latest_snapshot.get("spot", 0)
                            continue

                        snapshot = self.analytics_service.chain_builder.build_snapshot(symbol, chain, float(spot))
                        self.analytics_service.latest_snapshot = snapshot
                        self.analytics_service.option_chain_cache[symbol] = snapshot
                except Exception:
                    logger.exception("Option-chain refresh failed for %s", symbol)"""

new_refresh = """    def refresh(self) -> None:
        """Refresh option chain by triggering analytics re-computation.
        Called by SchedulerRuntime during prediction cycles.

        Delegates to AnalyticsService.refresh_symbol() which is the
        single-source-of-truth for option chain rebuild. Prevents
        duplicated logic between refresh() and handle_tick().
        """"
        if not self.analytics_service:
            return
        for symbol in ["NIFTY", "BANKNIFTY"]:
            try:
                self.analytics_service.refresh_symbol(symbol)
            except Exception as exc:
                logger.exception("Option-chain refresh failed for %s: %s", symbol, exc)"""

if old_refresh in txt2:
    txt2 = txt2.replace(old_refresh, new_refresh)
    path2.write_text(txt2, encoding="utf-8")
    print("3. Simplified OptionChainManager.refresh() to delegate to refresh_symbol()")
else:
    print("3. WARNING: OptionChainManager.refresh() old body not found - manual verification needed")
    # Find the refresh method
    import re
    matches = list(re.finditer(r"def refresh\(self\)", txt2))
    print(f"   Found {len(matches)} matches for 'def refresh(self)'")

print("\nConsolidation complete!")
</parameter>
</invoke>
</create_file>
