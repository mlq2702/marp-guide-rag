import logging
from threading import Event, Thread

from health import create_health_server
from messaging import start_consumer


def main():
    ready = Event()

    with create_health_server(ready) as server:
        health_thread = Thread(
            target=server.serve_forever,
            daemon=True,
            name="health-server"
        )

        health_thread.start()

        try:
            start_consumer(ready)
        finally:
            ready.clear()
            server.shutdown()
            health_thread.join()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    main()
