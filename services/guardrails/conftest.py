"""Make `shared` (repo root) and `app` (service root) importable in tests,
mirroring the container's PYTHONPATH=/app layout."""

import os
import sys

_SERVICE_ROOT = os.path.dirname(__file__)
_REPO_ROOT = os.path.abspath(os.path.join(_SERVICE_ROOT, "..", ".."))

for path in (_REPO_ROOT, _SERVICE_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)
