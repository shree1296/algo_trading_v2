import asyncio
from backend_v2.services.market_intelligence_service import market_intelligence_service
from backend_v2.api.market_intelligence_router import market_summary, market_breadth, market_regime


if __name__ == '__main__':
    market_intelligence_service.start()
    print('runtime', market_intelligence_service.get_runtime())
    print('summary', asyncio.run(market_summary()))
    print('breadth', asyncio.run(market_breadth()))
    print('regime', asyncio.run(market_regime()))
