import argparse

from storage import get_pending_events
from outbox import publish_pending_events


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--send",
        action="store_true",
        help="Send pending events to RabbitMQ"
    )
    args = parser.parse_args()

    pending = get_pending_events()

    print(f"Events waiting to be sent: {len(pending)}")

    # Don't send anything unless --send is used
    if not args.send:
        print("Nothing sent. Use --send to publish the events.")
        return

    # try sending all events still waiting
    result = publish_pending_events()

    print("Events published:", result["published"])
    print("Events failed:", result["failed"])


if __name__ == "__main__":
    main()