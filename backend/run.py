"""Start from any working directory with this environment's Python interpreter."""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main():
    import uvicorn
    parser = argparse.ArgumentParser(description="Start the StringLab FastAPI demo")
    parser.add_argument("--host", default=os.getenv("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    uvicorn.run("backend.main:app", host=args.host, port=args.port, reload=args.reload, reload_dirs=[str(Path(__file__).resolve().parent)] if args.reload else None)


if __name__ == "__main__":
    main()
