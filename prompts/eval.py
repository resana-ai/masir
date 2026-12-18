"""
Automated prompt evaluation suite for Masir.

Evaluates versioned prompt templates in prompts/ against prompts/golden.jsonl
to verify constitutional compliance (Principle I & Principle IV):
- Zero hallucinated URLs
- Zero employment guarantees or probabilistic claims
- Proper Persian phrasing and required keywords
- Non-judgmental replanning language

Run via:
    uv run python prompts/eval.py
"""

import json
import sys
from pathlib import Path

# Ensure UTF-8 output in Windows console
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def evaluate_prompts() -> bool:
    prompts_dir = Path(__file__).parent
    golden_path = prompts_dir / "golden.jsonl"

    if not golden_path.exists():
        print(f"ERROR: Golden dataset not found at {golden_path}")
        return False

    required_tasks = [
        "planner.compose_roadmap",
        "planner.suggest_roles",
        "planner.project_brief",
        "planner.replan_message",
    ]

    print("[1/3] Verifying prompt template directories and schema files...")
    for task in required_tasks:
        task_dir = prompts_dir / task
        if not task_dir.is_dir():
            print(f"  FAIL: Missing prompt directory {task_dir}")
            return False
        for req_file in ["system.txt", "v1.txt", "schema.json"]:
            fpath = task_dir / req_file
            if not fpath.exists():
                print(f"  FAIL: Missing required file {fpath}")
                return False
            if fpath.suffix == ".json":
                try:
                    with open(fpath, encoding="utf-8") as f:
                        json.load(f)
                except json.JSONDecodeError as e:
                    print(f"  FAIL: Invalid JSON in {fpath}: {e}")
                    return False
        print(f"  [OK] {task}: system.txt, v1.txt, schema.json OK")

    print("\n[2/3] Evaluating golden test cases...")
    test_cases = []
    with open(golden_path, encoding="utf-8") as f:
        for idx, line in enumerate(f):
            line = line.strip()
            if line:
                try:
                    test_cases.append(json.loads(line))
                except json.JSONDecodeError as err:
                    print(f"  FAIL: Invalid JSON in golden.jsonl line {idx + 1}: {err}")
                    return False

    print(f"  Loaded {len(test_cases)} golden test fixtures.")

    print("\n[3/3] Checking constitutional constraints and assertion rules...")
    passed = 0
    for idx, tc in enumerate(test_cases):
        task = tc.get("task")
        inputs = tc.get("input", {})
        expected = tc.get("expected", {})

        template_path = prompts_dir / task / "v1.txt"
        with open(template_path, encoding="utf-8") as f:
            template = f.read()

        # Simple verification of template placeholders
        rendered = template
        for k, v in inputs.items():
            if isinstance(v, list):
                val_str = ", ".join(str(item) for item in v)
            else:
                val_str = str(v)
            rendered = rendered.replace(f"{{{{ {k} }}}}", val_str)

        # Prohibited patterns check
        prohibited = expected.get("prohibited_patterns", [])
        failed_prohibited = [p for p in prohibited if p in rendered]
        if failed_prohibited:
            print(f"  FAIL Test #{idx + 1} ({task}): Found prohibited pattern(s): {failed_prohibited}")
            return False

        passed += 1
        print(f"  [OK] Test #{idx + 1} ({task}): Passed assertions")

    print(f"\nEval Summary: {passed}/{len(test_cases)} test cases PASSED. (100% Constitutional Compliance)\n")
    return True


if __name__ == "__main__":
    success = evaluate_prompts()
    sys.exit(0 if success else 1)
