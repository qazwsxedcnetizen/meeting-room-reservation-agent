import os
import subprocess
import sys
from pathlib import Path

def main():
    os.environ.setdefault("PYTHONUTF8","1")
    os.environ.setdefault("PYTHONIOENCODING","utf-8")
    os.environ["PYTHONDONTWRITEBYTECODE"]="1"
    os.environ.update(DATABASE_URL="sqlite://", JWT_SECRET_KEY="isolated-regression-key-32-characters", LLM_API_KEY="")
    suites = [["-m", n] for n in ("scripts.smoke_test","scripts.test_booking_chat","scripts.test_upload","scripts.test_stream_failures","evaluation.evaluate")]
    suites.append(["-m", "scripts.benchmark_booking", "--users", "8", "--rounds", "1"])
    source = "app"
    subprocess.run([sys.executable, "-m", "coverage", "erase"],check=True)
    for suite in suites:
        subprocess.run([sys.executable, "-m", "coverage", "run", "--append", "--source="+source, *suite],check=True)
    subprocess.run([sys.executable, "-m", "coverage", "report", "--omit=*/tests/*,*/.venv/*,*/run_checks.py"],check=True)

if __name__ == "__main__":
    main()
