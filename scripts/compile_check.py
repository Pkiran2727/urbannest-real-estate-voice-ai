from pathlib import Path
import py_compile, sys
root=Path(__file__).resolve().parents[1]
files=list(root.rglob("*.py"))
errors=[]
for f in files:
    if any(x in f.parts for x in (".venv","__pycache__")): continue
    try: py_compile.compile(str(f),doraise=True)
    except Exception as e: errors.append((str(f),str(e)))
print(f"Checked {len(files)} Python files; errors={len(errors)}")
for x in errors: print(x)
sys.exit(bool(errors))
