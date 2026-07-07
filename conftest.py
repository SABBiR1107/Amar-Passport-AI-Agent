# conftest.py — Pytest configuration for Amar Passport AI Agent tests.
# Adds the project root to sys.path so all imports resolve correctly.

import sys
from pathlib import Path

# Insert project root into path
ROOT = Path(__file__).parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
