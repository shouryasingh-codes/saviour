from __future__ import annotations

import argparse
import importlib.util
import os


def _has_fastapi_runtime() -> bool:
    return bool(importlib.util.find_spec("fastapi") and importlib.util.find_spec("uvicorn"))


def main() -> None:
    if not _has_fastapi_runtime():
        from saviour.web import main as stdlib_main

        stdlib_main()
        return

    parser = argparse.ArgumentParser(description="Run the SAVIOUR FastAPI app.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--db", default="")
    args = parser.parse_args()

    if args.db:
        os.environ["SAVIOUR_DB"] = args.db

    import uvicorn

    from app.main import api

    if api is None:
        raise RuntimeError("FastAPI app could not be built. Check requirements.txt installation.")

    uvicorn.run(api, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
