"""In-process throughput benchmark.

IMPORTANT HONESTY NOTE: this measures the Flask app through its WSGI test client
inside one process. It is NOT a network load test and says nothing about real
capacity behind gunicorn/nginx/Postgres. Use it only to catch gross regressions.
"""
import statistics
import time

from app import create_app
from app.config import DevConfig


def bench(fn, seconds=5.0):
    latencies = []
    deadline = time.perf_counter() + seconds
    count = 0
    while time.perf_counter() < deadline:
        t0 = time.perf_counter()
        fn()
        latencies.append(time.perf_counter() - t0)
        count += 1
    rps = count / seconds
    p50 = statistics.median(latencies) * 1000
    p95 = sorted(latencies)[int(len(latencies) * 0.95)] * 1000
    return rps, p50, p95


def main():
    app = create_app()
    with app.app_context():
        client = app.test_client()

        def home():
            assert client.get("/").status_code == 200

        def colleges():
            assert client.get("/colleges?district=Gaya").status_code == 200

        def detail():
            assert client.get("/colleges/atri-degree-college").status_code == 200

        def api_list():
            assert client.get("/api/v1/colleges").status_code == 200

        for name, fn in (("home", home), ("colleges directory (filtered)", colleges),
                         ("college profile", detail), ("API /colleges", api_list)):
            rps, p50, p95 = bench(fn)
            print(f"{name:35s} {rps:8.0f} req/s   p50 {p50:5.1f} ms   p95 {p95:5.1f} ms  (in-process)")


if __name__ == "__main__":
    main()
