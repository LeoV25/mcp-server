#!/usr/bin/env python3
"""Apply the PR #53 fix to src/models.py at Docker build time.

Reference: https://github.com/QuantConnect/mcp-server/pull/53

Fixes three bugs in the auto-generated models.py:
  1. liveForm boolean fields (notifyInsights, notifyOrderEvents, autoRestart)
     are returned as Python booleans by the QC API but the schema expects
     string enums 'true'/'false'.
  2. datetime fields return non-ISO format strings from QC; relax to plain str.
  3. ParameterSet1 should be a RootModel, not a BaseModel.
"""
import sys
from pathlib import Path

MODELS = Path(__file__).parent / "src" / "models.py"
src = MODELS.read_text()

# Fix 1: shadow datetime with str after the import (avoids ISO 8601 validation)
src = src.replace(
    "from datetime import datetime, time\nfrom enum import Enum",
    "from datetime import datetime, time\n"
    "datetime = str  # QC API returns non-ISO datetime strings\n"
    "from enum import Enum",
)

# Fix 2: inject BooleanStringEnum base class right before the first Enum class
bool_enum = '''class BooleanStringEnum(Enum):
    """Enum base that coerces Python booleans to 'true'/'false' string members."""
    @classmethod
    def _missing_(cls, value):
        if isinstance(value, bool):
            return cls('true') if value else cls('false')
        if isinstance(value, str):
            lower = value.strip().lower()
            if lower in ('true', 'false'):
                return cls(lower)
        return None


class Language(Enum):'''
src = src.replace("class Language(Enum):", bool_enum)

# Fix 3: change the three boolean enums to inherit from BooleanStringEnum
for name in ("NotifyInsights", "NotifyOrderEvents", "AutoRestart"):
    src = src.replace(
        f"class {name}(Enum):",
        f"class {name}(BooleanStringEnum):",
    )

# Fix 4: ParameterSet1 should be a RootModel
src = src.replace(
    "class ParameterSet1(BaseModel):\n    RootModel: Annotated[List, Field(max_items=0)]",
    "class ParameterSet1(RootModel):\n    root: Any = None",
)

# Sanity checks - fail the Docker build loudly if anything didn't apply
required = [
    "datetime = str  # QC API returns non-ISO datetime strings",
    "class BooleanStringEnum(Enum):",
    "class NotifyInsights(BooleanStringEnum):",
    "class NotifyOrderEvents(BooleanStringEnum):",
    "class AutoRestart(BooleanStringEnum):",
    "class ParameterSet1(RootModel):",
]
missing = [r for r in required if r not in src]
if missing:
    print("ERROR: PR #53 patch did not apply cleanly. Missing:", file=sys.stderr)
    for m in missing:
        print(f"  - {m}", file=sys.stderr)
    sys.exit(1)

MODELS.write_text(src)
print("PR #53 fix applied successfully to src/models.py")
