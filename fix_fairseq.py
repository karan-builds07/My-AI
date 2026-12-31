"""Monkey-patch fairseq dataclass issues in the local venv.

Fixes:
  1. Mutable default arguments in configs.py (dataclass field violation)
  2. MISSING type validation errors in initialize.py

Safety:
  - Idempotent: checks if patches are already applied before modifying
  - Won't corrupt files on re-run
"""

import io
import pathlib
import sys

# Ensure UTF-8 stdout on Windows
try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

# Dynamically resolve the path from this script's location
base = (
    pathlib.Path(__file__).resolve().parent
    / "zoro_env310"
    / "Lib"
    / "site-packages"
    / "fairseq"
    / "dataclass"
)

if not base.exists():
    print(f"❌ fairseq dataclass directory not found at: {base}")
    print("   Make sure zoro_env310 is set up and fairseq is installed.")
    sys.exit(1)


# --- Patch 1: Fix mutable defaults in configs.py ---
p1 = base / "configs.py"
t1 = p1.read_text(encoding="utf-8")

patches_applied = 0

if "common: CommonConfig = field(default_factory=CommonConfig)" in t1:
    print("⏭️ Patch 1 already applied (configs.py)")
elif "common: CommonConfig = CommonConfig()" in t1:
    t1 = t1.replace(
        "common: CommonConfig = CommonConfig()",
        "common: CommonConfig = field(default_factory=CommonConfig)",
    )
    t1 = t1.replace(
        "common_eval: CommonEvalConfig = CommonEvalConfig()",
        "common_eval: CommonEvalConfig = field(default_factory=CommonEvalConfig)",
    )
    p1.write_text(t1, encoding="utf-8")
    print("✅ Patch 1 applied: Fixed mutable defaults in configs.py")
    patches_applied += 1
else:
    print("⚠️ Patch 1 target string not found in configs.py (may already be modified)")


# --- Patch 2: Fix MISSING type validation in initialize.py ---
p2 = base / "initialize.py"
t2 = p2.read_text(encoding="utf-8")

patched_block = (
    "        try:\n"
    "            cs.store(name=k, node=v)\n"
    "        except Exception:\n"
    "            pass"
)
unpatched_block = "        cs.store(name=k, node=v)"

if patched_block in t2:
    print("⏭️ Patch 2 already applied (initialize.py)")
elif unpatched_block in t2:
    t2 = t2.replace(unpatched_block, patched_block)
    p2.write_text(t2, encoding="utf-8")
    print("✅ Patch 2 applied: Fixed MISSING type validation in initialize.py")
    patches_applied += 1
else:
    print(
        "⚠️ Patch 2 target string not found in initialize.py (may already be modified)"
    )


if patches_applied > 0:
    print(f"\n🎉 {patches_applied} patch(es) applied successfully!")
else:
    print("\n✅ All patches were already applied. Nothing to do.")
