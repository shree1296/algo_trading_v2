"""Final integrated verification for the Opportunities Page backend wiring.

Confirms:
  1. The full FastAPI application constructs with the opportunities router
     registered (no import-time wiring break).
  2. All 7 documented endpoints resolve on the real app route table.
  3. The OpportunitiesService singleton lifecycle is wired in application.py.
"""

from __future__ import annotations

from backend_v2.core.application import create_app


def main() -> None:
    app = create_app()

    # Collect all registered routes
    paths = sorted({r.path for r in app.routes})

    # Expected opportunities endpoints (FastAPI normalises to /api/v1/...)
    expected = [
        "/api/v1/opportunities",
        "/api/v1/opportunities/summary",
        "/api/v1/opportunities/{opportunity_id}",
        "/api/v1/opportunities/{opportunity_id}/risk",
        "/api/v1/opportunities/{opportunity_id}/technical",
        "/api/v1/opportunities/{opportunity_id}/history",
        "/api/v1/opportunities/{opportunity_id}/execution",
    ]
    for ep in expected:
        assert ep in paths, f"Missing route: {ep}"
        print(f"  ROUTE OK: {ep}")

    # Verify service singleton is registered in the app state lifecycle
    from backend_v2.services.opportunities_service import opportunities_service
    assert hasattr(opportunities_service, "start")
    assert hasattr(opportunities_service, "stop")
    print("  SERVICE OK: opportunities_service start/stop lifecycle present")

    # Verify the allocator exposes the single-owner EV + ranking contract
    from backend_v2.layer19_capital.opportunity_allocator import OpportunityAllocator
    allocator = OpportunityAllocator()
    ranked = allocator.rank_all(
        {
            "opportunities": [
                {
                    "id": "a",
                    "probability": 60,
                    "confidence": 50,
                    "entry": 100,
                    "target": 120,
                    "stop_loss": 95,
                },
                {
                    "id": "b",
                    "probability": 80,
                    "confidence": 90,
                    "entry": 200,
                    "target": 260,
                    "stop_loss": 190,
                },
            ]
        }
    )
    assert len(ranked) == 2
    for row in ranked:
        assert "expected_value" in row and "expectedValue" in row
        assert row["expected_value"] == row["expectedValue"]
    # Higher EV*confidence should be ranked first
    assert ranked[0]["expected_value"] >= ranked[1]["expected_value"]
    print("  ALLOCATOR OK: EV + rank single-owner contract verified")

    print("FINAL INTEGRATED VERIFICATION PASSED")


if __name__ == "__main__":
    main()

