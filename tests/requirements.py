"""Print the packages that Home Assistant would install for the integrations used in the tests."""

import json
from pathlib import Path

import homeassistant.components as components

found, packages, pending = set(), set(), ["frontend", "ollama", "wyoming"]
while pending:
    if (name := pending.pop()) in found:
        continue
    found.add(name)
    path = Path(components.__path__[0]) / name / "manifest.json"
    if path.exists():
        manifest = json.loads(path.read_text())
        packages.update(manifest.get("requirements", []))
        pending += manifest.get("dependencies", [])
# These two only process sound of microphones and need a compiler. conftest.py replaces them.
print("\n".join(sorted(p for p in packages if not p.startswith(("pymicro-vad", "pyspeex-noise")))))
