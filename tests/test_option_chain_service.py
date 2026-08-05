from backend_v2.layer1_market.option_chain_service import OptionChainService


def test_index_option_chains_build_from_option_segment():
    for symbol in ["NIFTY", "BANKNIFTY", "FINNIFTY"]:
        OptionChainService.invalidate_all()
        chain = OptionChainService.get_chain(symbol, expiry=None)

        assert chain.get("expiry") is not None, (symbol, chain)
        assert chain.get("data"), f"Expected {symbol} chain rows, got: {chain}"
        assert len(chain["data"]) >= 20, (symbol, len(chain["data"]))
