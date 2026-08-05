from pathlib import Path
import re

root = Path("backend_v2")

events = [
    "SIGNAL_GENERATED_EVENT",
    "RISK_APPROVED_EVENT",
    "EXECUTION_CREATED_EVENT",
    "ORDER_EXECUTED_EVENT",
]

publish_patterns = [
    "publish_threadsafe",
    "publish_sync",
    "publish_async",
]

subscribe_pattern = "subscribe"

print("="*80)
print("EVENT ARCHITECTURE REPORT")
print("="*80)

for event in events:

    print(f"\n\nEVENT : {event}")
    print("-"*80)

    publishers=[]
    subscribers=[]

    for file in root.rglob("*.py"):

        try:
            lines=file.read_text(encoding="utf8",errors="ignore").splitlines()
        except:
            continue

        for i,line in enumerate(lines,1):

            if event in line:

                context="\n".join(lines[max(0,i-3):min(len(lines),i+3)])

                if any(x in context for x in publish_patterns):
                    publishers.append((file,i))

                if subscribe_pattern in context:
                    subscribers.append((file,i))

    print("\nPublishers")

    if publishers:
        for p in publishers:
            print(" ",p[0],":",p[1])
    else:
        print("  NONE")

    print("\nSubscribers")

    if subscribers:
        for s in subscribers:
            print(" ",s[0],":",s[1])
    else:
        print("  NONE")