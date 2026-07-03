"""Stream deployment: the agent embedded in a continuous data pipeline.

The agent stays alive, consuming events as they flow in (think Kafka topic or
Kinesis shard), handling several concurrent streams, and emitting results that
downstream consumers pick up. Optimizes CONTINUOUS PROCESSING — the pipeline
never "finishes"; here it stops after a fixed number of events per stream so
the demo terminates.

Run:
    python deploy_stream.py [--streams 3] [--events 20]
"""

import argparse
import queue
import random
import threading
import time

from agent.core import Agent, AgentRequest


def event_source(stream_id: int, events: int, out: queue.Queue) -> None:
    """Simulated upstream producer (one per stream/partition)."""
    for i in range(events):
        time.sleep(random.uniform(0.001, 0.01))  # events trickle in
        out.put(AgentRequest(
            request_id=f"s{stream_id}-e{i:04d}",
            query=f"classify sensor reading {random.randint(0, 999)}",
            metadata={"context": f"stream-{stream_id}"},
        ))
    out.put(None)  # end-of-stream marker


def consume(agent: Agent, inbox: queue.Queue, results: list) -> None:
    """The agent as a long-lived stream consumer."""
    while True:
        req = inbox.get()
        if req is None:
            break
        results.append(agent.handle(req))


def main(streams: int, events: int) -> None:
    agent = Agent()  # one agent instance shared across concurrent streams
    results: list = []
    threads = []
    start = time.perf_counter()

    for sid in range(streams):
        inbox: queue.Queue = queue.Queue()
        threads.append(threading.Thread(target=event_source, args=(sid, events, inbox)))
        threads.append(threading.Thread(target=consume, args=(agent, inbox, results)))

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    elapsed = time.perf_counter() - start
    print(f"[stream] {len(results)} events across {streams} concurrent streams "
          f"in {elapsed:.2f}s (agent stayed resident the whole time)")
    print("[stream] optimizes continuous processing and real-time monitoring.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--streams", type=int, default=3)
    parser.add_argument("--events", type=int, default=20)
    args = parser.parse_args()
    main(args.streams, args.events)
