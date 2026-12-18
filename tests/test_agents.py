import unittest
from decimal import Decimal

from s24bench.agents import NativeAdapter, OpenAICompatibleAdapter, ProviderExhausted, scripted
from s24bench.contracts import Account, Action


class AgentTests(unittest.TestCase):
    def test_scripted_uses_history_length_for_continuous_decisions(self):
        decide = scripted([Action("hold"), Action("buy", Decimal("1"))])
        self.assertEqual(decide(1, [], Account()).side, "hold")
        self.assertEqual(decide(2, [object()], Account()).side, "buy")
        with self.assertRaises(StopIteration):
            decide(3, [1, 2], Account())

    def test_offline_provider_adapters_replay_identically(self):
        fixture = [({"tool": "history"}, {"bars": []})]
        for adapter_type in (NativeAdapter, OpenAICompatibleAdapter):
            adapter = adapter_type(fixture)
            self.assertEqual(adapter.exchange({"tool": "history"}), {"bars": []})
            with self.assertRaises(ProviderExhausted):
                adapter.exchange({"tool": "history"})

    def test_provider_call_shapes_dispatch_with_budget(self):
        tools = {"get_market_history": lambda asset: [asset]}
        cases = [
            (NativeAdapter, '{"name":"get_market_history","input":{"asset":"SOL"}}'),
            (OpenAICompatibleAdapter,
             '{"function":{"name":"get_market_history","arguments":"{\\"asset\\":\\"SOL\\"}"}}'),
        ]
        for adapter_type, payload in cases:
            adapter = adapter_type([])
            self.assertEqual(adapter.dispatch(payload, tools, remaining_calls=1), ["SOL"])
            with self.assertRaises(ProviderExhausted):
                adapter.dispatch(payload, tools, remaining_calls=0)


if __name__ == "__main__":
    unittest.main()
