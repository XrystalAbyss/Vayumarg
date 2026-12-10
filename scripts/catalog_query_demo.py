import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parents[1] / "src"))
from vayumarg.catalog import connect, find, search  # noqa: E402

DB = Path(__file__).resolve().parent.parents[1] / "data" / "indexes" / "vayumarg_files.sqlite"
c = connect(DB)
print("rows:", c.execute("SELECT COUNT(*) FROM files").fetchone()[0])
for ds, n in c.execute("SELECT dataset, COUNT(*) AS n FROM files GROUP BY dataset ORDER BY n DESC"):
    print(f"  {ds:12s} {n}")


def bench(label, fn, **kw):
    t = time.perf_counter()
    rows = fn(c, **kw)
    dt = (time.perf_counter() - t) * 1000
    print(f"\n{label}: {len(rows)} hits in {dt:.2f} ms")
    for r in rows[:4]:
        print(f"   {r['dataset']:10s} {r['storm_name'] or '-':8s} {r['rel_path'][:80]}")
    return rows


bench("DANA files", find, storm="DANA")
bench("dataset=insat", find, dataset="insat")
bench("manifests", find, file_type="manifest")
bench("models", find, file_type="model")
bench("FTS kyarr", search, query="kyarr")
bench("FTS p15d", search, query="p15d")
bench("FTS amphan", search, query="amphan")
