"""Small agent interfaces and offline provider adapters for the pilot."""
from collections.abc import Callable, Mapping, Sequence
import json

from s24bench.contracts import Action


def scripted(actions: Sequence[Action]) -> Callable:
    """Return a fixed action policy, indexed by completed history length."""
    actions = tuple(actions)

    def decide(time, history, account):
        index = len(history)
        if index >= len(actions):
            raise StopIteration("scripted agent exhausted")
        return actions[index]

    return decide


class ProviderExhausted(RuntimeError):
    """Provider has no response for the current exchange."""


class OfflineAdapter:
    """Replay a sequence of tool exchanges without external requests."""

    def __init__(self, exchanges: Sequence[Mapping]):
        self._exchanges = tuple(exchanges)
        self.history = []

    def exchange(self, request):
        index = len(self.history)
        if index >= len(self._exchanges):
            raise ProviderExhausted("offline provider exhausted")
        expected, response = self._exchanges[index]
        if request != expected:
            raise ValueError("request differs from recorded exchange")
        self.history.append((request, response))
        return response


class OpenAICompatibleAdapter(OfflineAdapter):
    """Parse and dispatch OpenAI function-call JSON without a network client."""

    def dispatch(self, call_json, tools, *, remaining_calls):
        if remaining_calls <= 0:
            raise ProviderExhausted("tool-call budget exhausted")
        call = json.loads(call_json)
        name = call["function"]["name"]
        arguments = json.loads(call["function"].get("arguments", "{}"))
        if name not in tools:
            raise ValueError("unknown tool")
        return tools[name](**arguments)


class NativeAdapter(OfflineAdapter):
    """Parse and dispatch native tool-use JSON without a network client."""

    def dispatch(self, call_json, tools, *, remaining_calls):
        if remaining_calls <= 0:
            raise ProviderExhausted("tool-call budget exhausted")
        call = json.loads(call_json)
        name = call["name"]
        arguments = call.get("input", {})
        if name not in tools:
            raise ValueError("unknown tool")
        return tools[name](**arguments)
