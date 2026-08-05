from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.storage.portfolio_repository import PortfolioRepository

from .correlation_engine import CorrelationEngine
from .exposure_engine import ExposureEngine
from .hedge_recommender import HedgeRecommender
from .index_risk_engine import IndexRiskEngine
from .portfolio_probability import PortfolioProbability
from .portfolio_summary import PortfolioSummary
from .portfolio_validator import PortfolioValidator
from .sector_risk_engine import SectorRiskEngine


class PortfolioEngine:
    """Coordinate portfolio-level analysis without producing trading signals."""

    def __init__(
        self,
        correlation_engine: CorrelationEngine | None = None,
        exposure_engine: ExposureEngine | None = None,
        sector_risk_engine: SectorRiskEngine | None = None,
        index_risk_engine: IndexRiskEngine | None = None,
        hedge_recommender: HedgeRecommender | None = None,
        portfolio_probability: PortfolioProbability | None = None,
        portfolio_summary: PortfolioSummary | None = None,
        validator: PortfolioValidator | None = None,
        repository: PortfolioRepository | None = None,
    ) -> None:
        self.correlation_engine = correlation_engine or CorrelationEngine()
        self.exposure_engine = exposure_engine or ExposureEngine()
        self.sector_risk_engine = sector_risk_engine or SectorRiskEngine()
        self.index_risk_engine = index_risk_engine or IndexRiskEngine()
        self.hedge_recommender = hedge_recommender or HedgeRecommender()
        self.portfolio_probability = portfolio_probability or PortfolioProbability()
        self.portfolio_summary = portfolio_summary or PortfolioSummary()
        self.validator = validator or PortfolioValidator()
        self.repository = repository or PortfolioRepository()
        self._lock = RLock()

    def analyze(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            if not self.validator.validate(payload):
                return {"valid": False}
            correlation = self.correlation_engine.evaluate(payload)
            exposure = self.exposure_engine.evaluate(payload)
            sector_risk = self.sector_risk_engine.evaluate(payload)
            index_risk = self.index_risk_engine.evaluate(payload)
            hedge = self.hedge_recommender.recommend(payload)
            probability = self.portfolio_probability.calculate(payload)
            summary = self.portfolio_summary.summarize({"positions": payload.get("positions", []), "probability": probability})
            result = {
                "valid": True,
                "correlation": correlation,
                "exposure": exposure,
                "sector_risk": sector_risk,
                "index_risk": index_risk,
                "hedge": hedge,
                "probability": probability,
                "summary": summary,
            }
            self.repository.save("PORTFOLIO_SNAPSHOTS", result)
            self.repository.save("PORTFOLIO_SUMMARY", summary)
            self.repository.save("PORTFOLIO_PROBABILITIES", probability)
            self.repository.save("CORRELATION_MATRICES", correlation)
            self.repository.save("SECTOR_EXPOSURE", sector_risk)
            self.repository.save("INDEX_EXPOSURE", index_risk)
            self.repository.save("HEDGE_HISTORY", hedge)
            self.repository.save("RISK_HISTORY", probability)
            return result
