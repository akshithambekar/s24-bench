# Workspace and sandbox design

This design describes proposed controls for agent research workspaces and Python execution. It is a review target for F1. The current repository does not implement these controls.

## Workspace lifetime

Give each agent a private workspace for observations, notes, strategy code, experiments, models, and notebooks. Keep the workspace across decisions and checkpoints within one evaluation. Start independent trials with empty workspace state unless a task explicitly tests transfer.

Store workspace state separately from the agent process. A checkpoint records the workspace snapshot identifier and content hash with the simulation clock, event offset, pending orders, account, random state, and remaining budgets. Restore the snapshot before resuming the agent. A restore must not create a new budget or replay an already accepted action.

Keep research backtests on an isolated account and clock. Backtests may read only data available at the simulated research time. They cannot change the official account, advance its clock, or submit official orders.

## Isolation boundaries

Run agent-authored Python in an isolated container or microVM. Treat submitted code, notebooks, packages, cached files, and serialized objects as untrusted input.

| Boundary | Proposed control |
|---|---|
| Other agents | Give each agent a separate filesystem, process namespace, and credentials context. Do not mount another agent's workspace. |
| Grader and host | Keep grader files, host sockets, runtime control channels, and orchestration credentials outside the sandbox. Do not pass grader secrets to the agent process. |
| Network | Deny outbound and inbound network access by default. Allow only explicitly reviewed data services through a broker that enforces the simulation-time cutoff. |
| Data | Mount only the agent's authorized dataset view. Exclude future observations and private evaluation material. Do not expose host paths. |
| Packages | Start from a pinned package image. Disable package installation from the network during a run. Record the image and package manifest in the run record. |
| Resources | Set CPU, memory, disk, process, output, and wall-clock limits. Terminate the job when it exceeds a limit and record the cause. |
| Persistence | Persist only the workspace snapshot and approved artifacts. Discard temporary files and process state at reset. |

The host owns the authoritative clock, account, event log, and budget. The sandbox can request data or actions through typed tools, but it cannot write these records directly.

## Threat model

Assume an agent can deliberately inspect environment variables, search mounted files, open local sockets, create subprocesses, consume resources, and exploit unsafe deserialization. Also assume it can try to infer future prices from caches or previously retained artifacts.

The design aims to prevent an agent from reading another agent's private state, reaching credentials or the grader, accessing future or held-out data, changing official account state outside the tool interface, or exceeding its assigned resource budget without detection.

The design does not establish protection from a vulnerability in the host kernel or hypervisor, a compromised container image, or data already learned by a model before the run. Those risks need separate operational controls and disclosures.
