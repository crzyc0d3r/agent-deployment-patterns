# agent-deployment-patterns

One tiny AI agent, deployed four ways: **batch**, **stream**, **real-time**, and **edge**.
A runnable, dependency-free demonstration of the four standard deployment patterns for
agentic systems and what each one optimizes for.

## What this does and why

How you deploy an agent changes its architecture more than what the agent does. The same
retrieve → reason → act loop behaves completely differently depending on whether it runs
as a nightly job, a pipeline consumer, an API endpoint, or an on-device process:

- **Batch** — the agent runs on a schedule like a CLI job: connect to data sources,
  process records in bulk, store results, exit. Optimizes *throughput* over latency; best
  for large volumes where nobody waits on an individual answer.
- **Stream** — the agent lives inside a streaming pipeline, continuously consuming events
  as they arrive and staying resident across multiple concurrent streams, with downstream
  consumers reading its output. Optimizes *continuous processing* and real-time monitoring.
- **Real-time** — the agent sits behind an HTTP API (REST/gRPC), retrieves context,
  reasons, and responds while the user waits; scaled with load balancers and replicas.
  Optimizes *per-request latency* for chatbots and assistants.
- **Edge** — the agent runs entirely on the device with a smaller distilled model; no
  server round-trip, so sensitive data never leaves the device and it works offline.
  Optimizes *privacy and availability* at the cost of model capability.

This repo makes each pattern concrete: a single shared `Agent` (with a deterministic mock
LLM, so no API keys or downloads are needed) is wrapped by four deployment adapters. Each
adapter prints the metric it exists to optimize — records/s for batch, concurrent-stream
liveness for stream, p50 latency for real-time, and a provable zero-network guarantee for
edge (sockets are disabled during the run).

## Code map

| File | Responsibility |
|---|---|
| `agent/core.py` | The deployment-agnostic agent: `MockLLM` (deterministic, simulated inference cost), `ToolBox`, and the `Agent` retrieve→reason→act loop shared by all adapters. |
| `deploy_batch.py` | Scheduled bulk job: synthesizes an export, processes every record, writes `batch_results.jsonl`, reports records/s. |
| `deploy_stream.py` | Long-lived consumer: producer threads emit events onto queues (stand-ins for topic partitions); the resident agent drains them concurrently. |
| `deploy_realtime.py` | stdlib HTTP server exposing `POST /agent`, plus a self-test client that measures p50/max latency. `--serve` runs it as a persistent API. |
| `deploy_edge.py` | On-device pattern: smaller/faster distilled mock model, processes private records inside a `NoNetwork` guard that hard-disables sockets. |
| `demo.py` | Runs all four adapters in sequence and prints the trade-off table. |

How the pieces fit: every `deploy_*.py` file is an *adapter* around the identical
`Agent`. Nothing in `agent/` knows how it is deployed — that separation is the point.

```mermaid
flowchart TB
    subgraph core [shared agent core]
        A[Agent<br/>retrieve - reason - act]
        L[MockLLM] --> A
        T[ToolBox] --> A
    end
    B[deploy_batch.py<br/>cron-style bulk job] --> A
    S[deploy_stream.py<br/>resident pipeline consumer] --> A
    R[deploy_realtime.py<br/>HTTP API + load-balanced replicas] --> A
    E[deploy_edge.py<br/>on-device, offline, distilled model] --> A
    B -.-> O1[(results store)]
    S -.-> O2[(downstream consumers)]
    R -.-> O3[waiting user]
    E -.-> O4[data stays on device]
```

## Run it

```bash
python demo.py                 # all four patterns + trade-off table
```

Or individually:

```bash
python deploy_batch.py --records 500
python deploy_stream.py --streams 3 --events 20
python deploy_realtime.py            # self-test; add --serve for a real server
python deploy_edge.py
```

No dependencies beyond the Python 3.10+ standard library.

## Swapping in a real model

Replace `MockLLM.complete` in `agent/core.py` with a call to your model provider and read
the API key from an environment variable (e.g. `LLM_API_KEY`). The four adapters need no
changes — which is exactly the property this repo is built to demonstrate.

## Trade-off summary

| Pattern | Optimizes | Trigger | Runs on |
|---|---|---|---|
| Batch | Max throughput | Schedule | Job/worker cluster |
| Stream | Continuous processing | Event arrival | Pipeline consumers |
| Real-time | Instant interaction | User request | API replicas + LB |
| Edge | Privacy + offline | On-device event | The device itself |
