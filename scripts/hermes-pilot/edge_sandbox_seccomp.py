"""Generate the dedicated Edge policy from the Docker runtime's resolved seccomp profile."""

import json
from pathlib import Path
import sys

_NAMESPACE_MASK = 0x7E020000
_EDGE_NAMESPACE_COMBINATIONS = tuple(bits << 28 for bits in range(1, 8))


def edge_profile(baseline: dict) -> dict:
    """Retain the active baseline and allow the combinations Edge uses to sandbox."""
    if baseline.get("defaultAction") != "SCMP_ACT_ERRNO":
        raise ValueError("Expected a deny-by-default Docker seccomp policy")

    rules = baseline["syscalls"]
    if not isinstance(rules, list) or not rules:
        raise ValueError("Expected the resolved Docker syscall rules")

    allowed = [
        {
            "names": [syscall],
            "action": "SCMP_ACT_ALLOW",
            "args": [
                {
                    "index": 0,
                    "value": _NAMESPACE_MASK,
                    "valueTwo": namespaces,
                    "op": "SCMP_CMP_MASKED_EQ",
                }
            ],
        }
        for syscall in ("clone", "unshare")
        for namespaces in _EDGE_NAMESPACE_COMBINATIONS
    ]
    allowed.append({"names": ["chroot"], "action": "SCMP_ACT_ALLOW"})
    return {**baseline, "syscalls": [*rules, *allowed]}


if __name__ == "__main__":
    baseline = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(edge_profile(baseline), indent=2))
