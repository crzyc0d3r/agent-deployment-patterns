"""The agent itself — deliberately tiny and deployment-agnostic.

The same `Agent` instance is wrapped by all four deployment adapters (batch,
stream, real-time, edge). It models the standard agent loop: receive a
request, retrieve context, reason with a language model, optionally call a
tool, and return a structured answer.

The "LLM" is a deterministic mock so the repo runs anywhere with no API keys
or downloads. To wire in a real model, replace `MockLLM.complete` with a call
to your provider and set an API key via an environment variable (e.g.
`LLM_API_KEY`) — never hard-code credentials.
"""

import hashlib
import time
from dataclasses import dataclass, field


@dataclass
class AgentRequest:
    request_id: str
    query: str
    metadata: dict = field(default_factory=dict)


@dataclass
class AgentResponse:
    request_id: str
    answer: str
    tool_used: str
    latency_ms: float


class MockLLM:
    """Deterministic stand-in for a language model.

    `complete` sleeps a few milliseconds to emulate inference cost, so the
    four deployment adapters exhibit realistic relative behavior (throughput
    vs latency trade-offs) without any external dependency.
    """

    def __init__(self, inference_ms: float = 5.0):
        self.inference_ms = inference_ms

    def complete(self, prompt: str) -> str:
        time.sleep(self.inference_ms / 1000.0)
        digest = hashlib.sha256(prompt.encode()).hexdigest()[:8]
        return f"analysis-{digest}"


class ToolBox:
    """Tools the agent may call. Each returns a short string result."""

    @staticmethod
    def calculator(query: str) -> str:
        digits = [int(c) for c in query if c.isdigit()]
        return f"sum_of_digits={sum(digits)}"

    @staticmethod
    def lookup(query: str) -> str:
        return f"kb_entries={len(query.split())}"


class Agent:
    """Retrieve -> reason -> act -> respond. Same loop in every deployment."""

    def __init__(self, llm: MockLLM | None = None):
        self.llm = llm or MockLLM()
        self.tools = ToolBox()

    def handle(self, request: AgentRequest) -> AgentResponse:
        start = time.perf_counter()

        # 1. Retrieve context (mocked as metadata inspection).
        context = request.metadata.get("context", "none")

        # 2. Reason: decide which tool the query needs.
        wants_math = any(c.isdigit() for c in request.query)
        tool_name = "calculator" if wants_math else "lookup"
        tool_result = getattr(self.tools, tool_name)(request.query)

        # 3. Compose the final answer with the (mock) LLM.
        prompt = f"context={context}|tool={tool_result}|q={request.query}"
        answer = self.llm.complete(prompt)

        latency_ms = (time.perf_counter() - start) * 1000.0
        return AgentResponse(
            request_id=request.request_id,
            answer=f"{answer} ({tool_result})",
            tool_used=tool_name,
            latency_ms=latency_ms,
        )
