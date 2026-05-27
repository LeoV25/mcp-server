#!/usr/bin/env python3
"""Apply Pydantic schema fixes to src/models.py at Docker build time.

Replaces PR #53's approach (which doesn't work in pydantic 2.13+).

Strategy: change the type annotations of fields where the QC API returns
data that doesn't match the auto-generated schema. We don't care about
strict validation of these fields — we just need to deserialize them.

Fixed fields:
  - LiveForm.notifyInsights / notifyOrderEvents / autoRestart: API returns
    Python booleans, schema expects 'true'/'false' string enums. Change to Optional[bool].
  - Project.parameters: API returns lists (sometimes empty, sometimes with
    items), schema expects ParameterSet1 or dict. Change to Optional[Any].
  - BacktestResult.parameterSet, BacktestSummaryResult.parameterSet,
    OptimizationBacktest.parameterSet: same root issue. Change to Optional[Any].
  - datetime fields: API returns non-ISO strings. Shadow datetime with str.

Reference: https://github.com/QuantConnect/mcp-server/pull/53 (insufficient on its own)
"""
import sys
import re
from pathlib import Path

MODELS = Path(__file__).parent / "src" / "models.py"
src = MODELS.read_text()

# Fix 1: shadow datetime with str (avoids ISO 8601 validation on QC's non-ISO strings)
src = src.replace(
    "from datetime import datetime, time\nfrom enum import Enum",
    "from datetime import datetime, time\n"
    "datetime = str  # QC API returns non-ISO datetime strings\n"
    "from enum import Enum",
)

# Fix 2: in LiveForm, replace the three problem field type annotations.
# Use regex to match the full Annotated[Optional[<EnumName>], Field(...)] block.
for field_name, enum_name in [
    ("notifyInsights", "NotifyInsights"),
    ("notifyOrderEvents", "NotifyOrderEvents"),
    ("autoRestart", "AutoRestart"),
]:
    pattern = re.compile(
        rf"({field_name}: Annotated\[\s*)Optional\[{enum_name}\]",
        re.MULTILINE,
    )
    new_src, n = pattern.subn(r"\1Optional[bool]", src)
    if n != 1:
        print(f"ERROR: expected exactly 1 replacement for {field_name}, got {n}", file=sys.stderr)
        sys.exit(1)
    src = new_src

# Fix 3: relax all parameters/parameterSet field types that reference ParameterSet1 to Any.
# The Union[ParameterSet1, Dict[...]] pattern fails when the API returns a list.
old_union = "Optional[Union[ParameterSet1, Dict[str, Union[str, float, int]]]]"
new_type = "Optional[Any]"
n = src.count(old_union)
if n < 3:
    print(f"ERROR: expected at least 3 ParameterSet1 unions, found {n}", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_union, new_type)
print(f"  Relaxed {n} ParameterSet1 union(s) to Optional[Any]")

# Sanity checks
required = [
    "datetime = str  # QC API returns non-ISO datetime strings",
    "notifyInsights: Annotated[",  # field exists
    "Optional[bool]",  # at least one Optional[bool] now exists (was Optional[NotifyInsights])
]
forbidden = [
    "Optional[NotifyInsights]",
    "Optional[NotifyOrderEvents]",
    "Optional[AutoRestart]",
    "Optional[Union[ParameterSet1, Dict[str, Union[str, float, int]]]]",
]
for r in required:
    if r not in src:
        print(f"ERROR: required marker missing: {r!r}", file=sys.stderr)
        sys.exit(1)
for f in forbidden:
    if f in src:
        print(f"ERROR: forbidden pattern still present: {f!r}", file=sys.stderr)
        sys.exit(1)

MODELS.write_text(src)
print("Schema fix applied successfully to src/models.py")
print("  - datetime shadowed with str")
print("  - LiveForm bool fields use Optional[bool]")
print("  - ParameterSet1 unions relaxed to Optional[Any]")
