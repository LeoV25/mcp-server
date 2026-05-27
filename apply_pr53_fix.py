#!/usr/bin/env python3
"""Apply Pydantic schema fixes to src/models.py at Docker build time.

The QC MCP server has Pydantic schema bugs where the API returns data
that doesn't match the auto-generated schema. We don't need strict
validation — we just need to deserialize.

Fixed fields:
  - LiveForm.notifyInsights / notifyOrderEvents / autoRestart: API returns
    Python booleans; schema expects 'true'/'false' string enums. Use Optional[bool].
  - Project.parameters and *.parameterSet: API returns lists; schema
    expects ParameterSet1 or dict. Use Optional[Any].
  - datetime fields: QC returns non-ISO strings. Shadow datetime with str.

Reference: https://github.com/QuantConnect/mcp-server/pull/53
"""
import sys
import re
from pathlib import Path

MODELS = Path(__file__).parent / "src" / "models.py"
src = MODELS.read_text()

# Fix 1: shadow datetime with str
src = src.replace(
    "from datetime import datetime, time\nfrom enum import Enum",
    "from datetime import datetime, time\n"
    "datetime = str  # QC API returns non-ISO datetime strings\n"
    "from enum import Enum",
)

# Fix 2: in LiveForm, replace three field type annotations.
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
        print(f"ERROR: expected 1 replacement for {field_name}, got {n}", file=sys.stderr)
        sys.exit(1)
    src = new_src

# Fix 3: relax all ParameterSet1 unions to Any
old_union = "Optional[Union[ParameterSet1, Dict[str, Union[str, float, int]]]]"
n = src.count(old_union)
if n < 3:
    print(f"ERROR: expected >=3 ParameterSet1 unions, found {n}", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_union, "Optional[Any]")
print(f"  Relaxed {n} ParameterSet1 union(s) to Optional[Any]")

# Verify forbidden patterns are gone
for f in [
    "Optional[NotifyInsights]",
    "Optional[NotifyOrderEvents]",
    "Optional[AutoRestart]",
    "Optional[Union[ParameterSet1, Dict[str, Union[str, float, int]]]]",
]:
    if f in src:
        print(f"ERROR: forbidden pattern still present: {f}", file=sys.stderr)
        sys.exit(1)

MODELS.write_text(src)
print("Schema fix applied successfully to src/models.py")
print("  - datetime shadowed with str")
print("  - LiveForm bool fields use Optional[bool]")
print("  - ParameterSet1 unions relaxed to Optional[Any]")
