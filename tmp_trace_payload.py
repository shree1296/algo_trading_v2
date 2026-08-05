import sys
from pprint import pprint

sys.path.insert(0, '.')
from backend_v2.core.current_decision_service import current_decision_service
from backend_v2.core.event_bus import event_bus
import backend_v2.core.bot_log_events as e

current_decision_service.start()
current_decision_service.reset()
event_bus.publish_sync(e.PROBABILITY_UPDATED_EVENT, {'probability':0.82,'confidence':0.8,'symbol':'NIFTY','instrument':{'symbol':'NIFTY'}})
event_bus.publish_sync(e.SIGNAL_GENERATED_EVENT, {'action':'BUY','symbol':'NIFTY','probability':0.82,'confidence':0.8,'instrument':{'symbol':'NIFTY'}})
print('internal state', current_decision_service._state, current_decision_service._action, current_decision_service._probability, current_decision_service._confidence)
print('public payload')
pprint(current_decision_service.get_current())
