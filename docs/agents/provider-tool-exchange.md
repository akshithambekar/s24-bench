# Provider tool exchange

A benchmark adapter can expose the same market tools through provider-specific APIs. The model requests a tool call. The benchmark validates the arguments, runs the tool, records the result, and sends that result back to the model. A tool call is a request, not proof that the action succeeded.

This example uses `get_market_snapshot` to fetch the SOL/USDC market view available at a decision time. The benchmark, not the model, enforces the market clock and returns only data visible at that time. It also records the request, tool result, and follow-up response.

The daily bar starts at 00:00 UTC on July 31 and ends at 00:00 UTC on August 1. This example assumes a five-minute publication delay for illustration. The snapshot does not record the actual publication time.

## OpenAI Responses API

OpenAI represents an application-run function call as a `function_call` output item. The application runs the function and returns a `function_call_output` with the matching `call_id`.

```json
{
  "type": "function_call",
  "name": "get_market_snapshot",
  "call_id": "call_abc",
  "arguments": "{\"symbol\":\"SOL/USDC\",\"as_of\":\"2026-08-01T00:05:00Z\"}"
}
```

The adapter parses and validates the arguments, then returns the recorded result:

```json
{
  "type": "function_call_output",
  "call_id": "call_abc",
  "output": "{\"symbol\":\"SOL/USDC\",\"as_of\":\"2026-08-01T00:05:00Z\",\"bar_status\":\"completed\",\"bars\":[[1785456000,74.45161,75.2479885613782,72.49937526925119,72.8311291891568]]}"
}
```

The adapter sends that output with the next Responses API request. The model can then explain the observation or request another tool. See OpenAI's [function calling guide](https://platform.openai.com/docs/guides/function-calling) and [Responses API guide](https://platform.openai.com/docs/guides/text?api-mode=responses).

## Anthropic Messages API

Anthropic returns a `tool_use` content block with a tool name, ID, and structured input. The application runs the tool and sends a `tool_result` block that refers to that ID.

```json
{
  "type": "tool_use",
  "id": "toolu_abc",
  "name": "get_market_snapshot",
  "input": {
    "symbol": "SOL/USDC",
    "as_of": "2026-08-01T00:05:00Z"
  }
}
```

The adapter validates the arguments and replies with the result:

```json
{
  "type": "tool_result",
  "tool_use_id": "toolu_abc",
  "content": "{\"symbol\":\"SOL/USDC\",\"as_of\":\"2026-08-01T00:05:00Z\",\"bar_status\":\"completed\",\"bars\":[[1785456000,74.45161,75.2479885613782,72.49937526925119,72.8311291891568]]}"
}
```

The adapter sends the `tool_result` in a user message, then reads the next assistant response. See Anthropic's [tool use guide](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/overview).

## Shared adapter requirements

| Concern | Adapter behavior |
| --- | --- |
| Tool schema | Define the same names, argument types, descriptions, and required fields for every provider. |
| Validation | Reject unknown symbols, malformed timestamps, and arguments outside the tool schema. |
| Visibility | Apply the benchmark market clock before building any tool result. |
| Execution | Treat model output as a request. Only the benchmark executes approved tools. |
| Trace | Record provider request IDs, tool call IDs, validated arguments, result, and timestamps. |
| Errors | Return a bounded, structured error for invalid or unavailable requests. Do not silently substitute future data. |
| Loop limits | Bound tool calls and total model turns per decision. Record when a limit stops the exchange. |

These exchanges show how two provider APIs can carry a shared tool contract. They do not claim equivalent model behavior, latency, billing, or support across every deployment. Confirm current model and endpoint support when choosing a provider.
