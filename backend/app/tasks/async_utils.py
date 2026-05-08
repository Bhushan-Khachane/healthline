import asyncio
import concurrent.futures


def run_async(coro):
    """Run an async coroutine safely from synchronous code.

    Works correctly in:
    - Celery worker threads (no running loop)
    - pytest-asyncio tests (running loop exists)
    - Plain Python scripts
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        # No event loop is running in this thread — safe to use asyncio.run
        return asyncio.run(coro)

    # An event loop is already running in this thread (e.g. pytest-asyncio).
    # asyncio.run and loop.run_until_complete would raise RuntimeError here,
    # so we offload execution to a worker thread where a fresh loop can start.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(asyncio.run, coro)
        return future.result()
