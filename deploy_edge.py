"""Edge deployment: the agent running fully on-device.

No server round-trip: a distilled/quantized model runs locally, so sensitive
data never leaves the device and the agent works offline. Optimizes PRIVACY
and availability at the cost of model capability.

The trade-off is made tangible here: the edge agent uses a smaller, faster
"distilled" mock model, and the demo proves no network is touched by
disabling sockets for the duration of the run.

Run:
    python deploy_edge.py
"""

import socket
import time

from agent.core import Agent, AgentRequest, MockLLM


class NoNetwork:
    """Context manager that hard-disables sockets — offline guarantee."""

    def __enter__(self):
        self._real_socket = socket.socket

        def blocked(*args, **kwargs):
            raise RuntimeError("edge agent attempted network access!")

        socket.socket = blocked  # type: ignore[assignment]
        return self

    def __exit__(self, *exc):
        socket.socket = self._real_socket
        return False


def main() -> None:
    # Distilled on-device model: faster, smaller, slightly less capable.
    edge_agent = Agent(llm=MockLLM(inference_ms=1.0))

    private_records = [
        "heart rate 72 bpm at 07:00",
        "medication reminder 8am dose 2",
        "location home wifi connected",
    ]

    with NoNetwork():
        start = time.perf_counter()
        for i, record in enumerate(private_records):
            resp = edge_agent.handle(AgentRequest(
                request_id=f"edge-{i}",
                query=record,
                metadata={"context": "on-device-store"},
            ))
            print(f"[edge] processed locally: {resp.request_id} -> {resp.answer}")
        elapsed = (time.perf_counter() - start) * 1000.0

    print(f"[edge] {len(private_records)} private records in {elapsed:.1f} ms, "
          f"zero bytes left the device (sockets were disabled).")
    print("[edge] optimizes privacy and offline availability.")


if __name__ == "__main__":
    main()
