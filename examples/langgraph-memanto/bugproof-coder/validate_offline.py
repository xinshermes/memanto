"""
Offline validation script — runs without API key.
Verifies the demo works end-to-end.
"""

import subprocess
import sys
from pathlib import Path


def main() -> int:
    demo_dir = Path(__file__).resolve().parent
    demo_script = demo_dir / "run_demo.py"

    print("🔍 Validating BugProof Coder (offline mode)...")
    result = subprocess.run(
        [sys.executable, str(demo_script), "--backend", "offline", "--reset-offline"],
        capture_output=True,
        text=True,
        cwd=str(demo_dir),
    )

    if result.returncode != 0:
        print("❌ Validation FAILED")
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        return 1

    output = result.stdout + result.stderr

    # Required checks
    checks = [
        ("Cross-session recall VERIFIED", "Agent demonstrated cross-session recall"),
        ("BUGGY", "Session 1 produced buggy code"),
        ("SAFE", "Session 2 produced safe code"),
        ("stored", "Bugs were stored in Memanto"),
    ]

    all_pass = True
    for pattern, description in checks:
        if pattern in output:
            print(f"  ✅ {description}: '{pattern}' found")
        else:
            print(f"  ❌ {description}: '{pattern}' NOT found")
            all_pass = False

    if all_pass:
        print("\n🎉 All validation checks passed!")
        return 0
    else:
        print("\n❌ Some checks failed")
        print("\n--- Full output ---")
        print(output)
        return 1


if __name__ == "__main__":
    sys.exit(main())
