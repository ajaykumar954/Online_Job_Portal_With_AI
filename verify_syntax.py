import os
import ast
from pathlib import Path

root_dir = Path(__file__).resolve().parent

python_files = []
for r, d, files in os.walk(root_dir):
    if any(skip in r for skip in ["venv", ".venv", "__pycache__", "node_modules"]):
        continue
    for f in files:
        if f.endswith(".py"):
            python_files.append(Path(r) / f)

print(f"Checking syntax for {len(python_files)} Python files...")
errors = 0
for pf in python_files:
    try:
        with open(pf, "r", encoding="utf-8") as file:
            content = file.read()
        ast.parse(content, filename=str(pf))
        print(f"  [OK] {pf.relative_to(root_dir)}")
    except Exception as e:
        print(f"  [FAIL] {pf.relative_to(root_dir)}: {e}")
        errors += 1

if errors == 0:
    print("\nALL PYTHON FILES PASSED SYNTAX & AST VALIDATION.")
else:
    print(f"\n{errors} file(s) failed AST validation.")
    exit(1)
