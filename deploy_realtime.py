"""Real-time deployment: the agent behind an HTTP API.

The agent serves interactive traffic — a request arrives, the agent retrieves
context, reasons, and answers immediately. Optimizes LATENCY: users are
waiting. In production this sits behind a load balancer with multiple
replicas; here it's a stdlib HTTP server plus a self-test client so the demo
is dependency-free.

Run (self-test: starts the server, fires requests, reports latency, exits):
    python deploy_realtime.py

Run as a server only:
    python deploy_realtime.py --serve   # then POST {"query": "..."} to /agent
"""

import argparse
import json
import statistics
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agent.core import Agent, AgentRequest

AGENT = Agent()
PORT = 8123


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/agent":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        req = AgentRequest(
            request_id=payload.get("request_id", "rt"),
            query=payload.get("query", ""),
            metadata={"context": "interactive-session"},
        )
        resp = AGENT.handle(req)
        body = json.dumps({
            "request_id": resp.request_id,
            "answer": resp.answer,
            "latency_ms": round(resp.latency_ms, 2),
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep demo output clean
        pass


def self_test(n: int = 30) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    time.sleep(0.2)

    latencies = []
    for i in range(n):
        data = json.dumps({"request_id": f"rt-{i:03d}",
                           "query": f"book a table for {i} people"}).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/agent", data=data,
            headers={"Content-Type": "application/json"})
        t0 = time.perf_counter()
        with urllib.request.urlopen(req) as r:
            json.loads(r.read())
        latencies.append((time.perf_counter() - t0) * 1000.0)

    server.shutdown()
    print(f"[real-time] {n} requests | p50 {statistics.median(latencies):.1f} ms | "
          f"max {max(latencies):.1f} ms")
    print("[real-time] optimizes per-request latency for interactive users.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true",
                        help="run as a persistent server instead of the self-test")
    if parser.parse_args().serve:
        print(f"[real-time] serving on http://127.0.0.1:{PORT}/agent (Ctrl+C to stop)")
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    else:
        self_test()
