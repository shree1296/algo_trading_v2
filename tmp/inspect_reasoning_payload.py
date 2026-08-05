from fastapi import Response

from backend_v2.api.ai_reasoning_router import ai_reasoning
from backend_v2.core.current_decision_service import current_decision_service
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.layer16_explainability.explainability_engine import ExplainabilityEngine

container = DependencyContainer()
container.register('explainability_engine', ExplainabilityEngine())
set_dependency_container(container)

original_get_current = current_decision_service.get_current
current_decision_service.get_current = lambda: {
    'state': 'ACTIVE',
    'action': 'BUY',
    'probability': 72.5,
    'confidence': 68.2,
    'risk': 'PASS',
    'institutionalReasons': [],
    'scannerScore': 74.0,
    'brainScore': 71.0,
    'lastUpdated': '2026-08-01T00:00:00Z',
}

try:
    response = Response()
    result = ai_reasoning(response, explainability_engine=ExplainabilityEngine())
    print('STATUS', response.status_code)
    print('KEYS', sorted(result.keys()))
    print('STRATEGY', result.get('strategy'))
    print('PATTERN', result.get('pattern'))
    print('REGIME', result.get('regime'))
    print('RECOMMENDATION', result.get('recommendation'))
    print('HISTORICAL_ACCURACY', result.get('historical_accuracy'))
    print('STRATEGY_STATISTICS', result.get('strategy_statistics'))
    print('CONFIDENCE_DRIVERS', result.get('confidence_drivers'))
finally:
    current_decision_service.get_current = original_get_current
