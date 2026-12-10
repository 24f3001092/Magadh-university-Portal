"""Real network load test against a running server.

Start the app first, then run:
    BASE_URL=http://127.0.0.1:5000 python scripts/loadtest.py
Uses only stdlib. Reports measured numbers only; never extrapolate.
"""
import argparse
import http.client
import statistics
import threading
import time
from urllib.parse import urlparse

PATHS = ["/", "/colleges?district=Gaya", "/colleges/atri-degree-college", "/api/v1/colleges"]


def fetch(base_host, base_port, path, timeout=10):
    conn = http.client.HTTPConnection(base_host, base_port, timeout=timeout)
    t0 = time.perf_counter()
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        resp.read()
        status = resp.status
    finally:
        elapsed = time.perf_counter() - t0
        conn.close()
    return status, elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--seconds", type=float, default=10.0)
    args = parser.parse_args()

    parsed = urlparse(args.base_url)
    host, port = parsed.hostname, parsed.port or 80

    latencies = []
    errors = []
    lock = threading.Lock()
    stop_at = time.perf_counter() + args.seconds

    def worker(idx):
        path = PATHS[idx % len(PATHS)]
        local = []
        local_errors = 0
        while time.perf_counter() < stop_at:
            try:
                status, elapsed = fetch(host, port, path)
                if status != 200:
                    local_errors += 1
                local.append(elapsed)
            except Exception:
                local_errors += 1
        with lock:
            latencies.extend(local)
            errors.append(local_errors)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(args.threads)]
    t0 = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    wall = time.perf_counter() - t0

    latencies.sort()
    n = len(latencies)
    if n == 0:
        print("No successful requests — is the server running?")
        return
    print(f"target={args.base_url} threads={args.threads} duration={wall:.1f}s")
    print(f"requests={n} errors={sum(errors)}")
    print(f"throughput={n / wall:.0f} req/s")
    print(f"latency p50={latencies[n // 2] * 1000:.1f}ms "
          f"p95={latencies[int(n * 0.95)] * 1000:.1f}ms "
          f"p99={latencies[int(n * 0.99)] * 1000:.1f}ms "
          f"max={latencies[-1] * 1000:.1f}ms")


if __name__ == "__main__":
    main()
