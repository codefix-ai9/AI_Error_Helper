import argparse
import subprocess
import sys
from pathlib import Path

# --- Part A ---
def run_command(cmd: list[str], cwd: Path) -> int:
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    return result.returncode

def setup():
    """Install requirements"""
    print("Setting up environment...")
    cmd = [sys.executable, "-m", "pip", "install", "-r", "backend/requirements.txt"]
    sys.exit(run_command(cmd, Path(".")))

def test():
    """Run tests with coverage"""
    print("Running tests...")
    cmd = [sys.executable, "-m", "pytest", "backend/tests/", "-v", "--cov=backend/app", "--cov-report=term"]
    sys.exit(run_command(cmd, Path(".")))

def run():
    """Run the application"""
    print("Running application...")
    cmd = [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"]
    sys.exit(run_command(cmd, Path(".")))

def eval():
    """Run evaluation script (golden dataset test cases)"""
    print("Running evaluation on golden integration cases...")
    cmd = [sys.executable, "-m", "pytest", "backend/tests/integration/test_sample_cases.py", "-v"]
    sys.exit(run_command(cmd, Path(".")))

# --- Part B ---

def _get_npm_cmd() -> str:
    return "npm.cmd" if sys.platform == "win32" else "npm"

def test_frontend():
    """Run frontend test suite via Vitest"""
    print("Running frontend tests...")
    cmd = [_get_npm_cmd(), "--prefix", "frontend", "test"]
    sys.exit(run_command(cmd, Path(".")))

def setup_frontend():
    """Install frontend dependencies"""
    print("Setting up frontend environment...")
    cmd = [_get_npm_cmd(), "--prefix", "frontend", "install"]
    sys.exit(run_command(cmd, Path(".")))

def verify():
    """Run all verifications (backend and frontend test suites)"""
    print("Running all verification suites...")
    backend_cmd = [sys.executable, "-m", "pytest", "backend/tests/", "-q"]
    code = run_command(backend_cmd, Path("."))
    if code != 0:
        print("Backend tests failed!")
        sys.exit(code)

    frontend_cmd = [_get_npm_cmd(), "--prefix", "frontend", "test"]
    frontend_code = run_command(frontend_cmd, Path("."))
    if frontend_code != 0:
        print("Frontend tests failed!")
        sys.exit(frontend_code)

    print("All verification suites passed successfully!")
    sys.exit(0)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Task runner")
    parser.add_argument(
        "task",
        choices=["setup", "test", "run", "eval", "verify", "test-frontend", "setup-frontend"],
        help="Task to run"
    )
    args = parser.parse_args()

    tasks = {
        "setup": setup,
        "test": test,
        "run": run,
        "eval": eval,
        "verify": verify,
        "test-frontend": test_frontend,
        "setup-frontend": setup_frontend,
    }
    tasks[args.task]()

