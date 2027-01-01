"""Mock process tests only: never evidence of native Mathdot correctness."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    fake = base / "fake"
    fake.write_text("""#!/usr/bin/env python3
import os, sys
if '--test' in sys.argv and '--' not in sys.argv:
    if not os.path.isfile('SConstruct') or not os.path.isdir('tests'): sys.exit(8)
    print('[doctest] Status: SUCCESS!')
if '--import' in sys.argv and 'mathdot_meadows' in str(sys.argv): sys.exit(7)
if 'res://classdb.gd' in sys.argv:
    if 'MathdotBreakGraph' in sys.argv: sys.exit(3)
    print('CLASSDB_OK', len(sys.argv)-sys.argv.index('--')-1)
print('mock: no fixture completion')
""")
    fake.chmod(0o755)
    command = [sys.executable, str(HERE/"run.py"), "--engine", str(fake), "--output", str(base/"logs")]
    p = subprocess.run(command, capture_output=True, timeout=90)
    checks = {r["step"]:r for r in json.loads((base/"logs/results.json").read_text())}
    assert p.returncode == 1
    assert checks["engine-tests"]["status"] == "PASS"
    assert checks["destruction-classdb"]["exit"] == 3
    assert checks["destruction-breakaway-fixture"]["status"] == "UNRUN"
    assert checks["meadows-import"]["exit"] == 7
    assert checks["meadows-meadow-fixture"]["status"] == "UNRUN"
    assert checks["windows-windows-fixture"]["status"] == "FAIL" and checks["windows-windows-fixture"]["exit"] == 0
    assert all("--reference" not in r["args"] for r in checks.values())
    assert subprocess.run(command, capture_output=True).returncode != 0 # no stale results overwrite
    fake.write_text("#!/usr/bin/env python3\nimport time\ntime.sleep(10)\n")
    command[-1] = str(base/"timeout")
    p = subprocess.run(command + ["--total-timeout","1"], capture_output=True, timeout=10)
    rows = json.loads((base/"timeout/results.json").read_text())
    assert p.returncode == 1 and rows[0]["status"]=="TIMEOUT" and all(r["status"]=="UNRUN" for r in rows[1:])
    print("PASS: process exit, missing ClassDB, failed import, blocked tests, missing marker, no reference flag, fresh output, deadline; %d planned commands." % len(rows))
