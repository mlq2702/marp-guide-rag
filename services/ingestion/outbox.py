import json

from storage import get_pending_events, mark_event_published
from publisher import publish_event


def publish_pending_events():
    published = 0
    failed = 0

    for record in get_pending_events():
        try:
            event = json.loads(record["payload"])

            publish_event(event)

            if mark_event_published(record["event_id"]):
                published += 1
            else:
                failed += 1

        except Exception as error:
            failed += 1
            print(
                f"Failed to publish event {record['event_id']}: "
                f"{type(error).__name__}: {error}"
            )

    return {
        "published": published,
        "failed": failed
    }
