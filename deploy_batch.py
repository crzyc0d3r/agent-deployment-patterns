"""Batch deployment: the agent as a scheduled bulk job.

The agent runs periodically (cron, Airflow, etc.), connects to its data
source, processes a large volume of requests in one pass, stores the results,
and exits. Optimizes THROUGHPUT over latency — nobody is waiting on an
individual answer.

Run:
    python deploy_batch.py [--records 500]
"""

import argparse
import json
import time
from pathlib import Path

from agent.core import Agent, AgentRequest

OUTPUT = Path("batch_results.jsonl")


def synth_records(n: int):
    """Stand-in for a database/API extract."""
    for i in range(n):
        yield AgentRequest(
            request_id=f"batch-{i:05d}",
            query=f"summarize account {i} activity {i * 7}",
            metadata={"context": "nightly-export"},
        )


def main(records: int) -> None:
    agent = Agent()
    start = time.perf_counter()
    processed = 0

    with OUTPUT.open("w") as sink:
        for req in synth_records(records):
            resp = agent.handle(req)
            sink.write(json.dumps({
                "request_id": resp.request_id,
                "answer": resp.answer,
                "tool": resp.tool_used,
            }) + "\n")
            processed += 1

    elapsed = time.perf_counter() - start
    print(f"[batch] processed {processed} records in {elapsed:.2f}s "
          f"-> {processed / elapsed:.0f} records/s, results in {OUTPUT}")
    print("[batch] optimizes throughput; latency per record is irrelevant.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=int, default=500)
    main(parser.parse_args().records)
