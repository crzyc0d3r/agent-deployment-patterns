"""Run all four deployment patterns back to back and print the trade-off table.

Run:
    python demo.py
"""

import subprocess
import sys

PATTERNS = ["deploy_batch.py", "deploy_stream.py", "deploy_realtime.py", "deploy_edge.py"]

TRADEOFFS = """
pattern     optimizes for            typical trigger        where it runs
---------   ----------------------   --------------------   -------------------
batch       throughput               schedule (cron/DAG)    worker/job cluster
stream      continuous processing    event arrival          pipeline consumers
real-time   per-request latency      user request (API)     replicas + LB
edge        privacy + offline        on-device event        the device itself
"""


def main() -> None:
    for script in PATTERNS:
        print(f"\n=== {script} ===")
        result = subprocess.run([sys.executable, script])
        if result.returncode != 0:
            sys.exit(f"{script} failed")
    print(TRADEOFFS)


if __name__ == "__main__":
    main()
