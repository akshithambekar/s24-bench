"""Fail-closed boundary for isolated research computation."""


class SandboxUnavailable(RuntimeError):
    pass


def run_python(source, *, timeout_seconds=5, memory_bytes=128_000_000):
    """No secure isolated runtime is configured in this offline pilot."""
    if not isinstance(source, str):
        raise TypeError("source must be text")
    if timeout_seconds <= 0 or memory_bytes <= 0:
        raise ValueError("resource limits must be positive")
    raise SandboxUnavailable("isolated Python execution is not configured")
