import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parents[1] / "src"))
from vayumarg.catalog import connect, find, search  # noqa: E402

DB = Path(__file__).resolve().parent.parents[1] / "data" / "indexes" / "vayumarg_files.sqlite"
c = connect(DB)


def bench(label, **kw):
    t = time.perf_counter()
    rows = find(c, **kw)
    dt = (time.perf_counter() - t) * 1000
    print(f"{label:46s} {len(rows):4d} hits  {dt:6.2f} ms")
    return rows


def fts(label, q):
    t = time.perf_counter()
    rows = search(c, q)
    dt = (time.perf_counter() - t) * 1000
    print(f"{label:46s} {len(rows):4d} hits  {dt:6.2f} ms")
    return rows


print("=== required retrieval workflows ===")
bench("all qualified images of DANA", storm="DANA", quality="VALID_FOUR_CHANNEL_LABELED")
bench("all DANA observations", storm="DANA")
bench("INSAT qualified observations", dataset="insat3dr", quality="VALID_FOUR_CHANNEL_LABELED")
bench("observations >= 90 kt", min_wind_kt=90.0)
bench("CNN checkpoint", model="satellite_cnn_best")
bench("GRU checkpoint", model="track_gru_best")
bench("all Kyarr files", storm="KYARR")
bench("rejected / partial", dataset="insat3dr", quality="PARTIAL_CHANNEL")
fts("P1.5D-A qualification report", "p15d_a")
fts("latest demo release", "demo")
fts("model evaluation artifacts", "metrics")
fts("night TIR1", "TIR")

print("\n=== sample: qualified DANA observations ===")
for r in bench("DANA qualified (sample)", storm="DANA", quality="VALID_FOUR_CHANNEL_LABELED", limit=5):
    print(f"   {r['acquisition_utc']}  {r['imd_wind_kt']} kt  {r['partition']}")
print("\n=== sample: >= 90 kt ===")
for r in bench(">=90kt (sample)", min_wind_kt=90.0, limit=5):
    print(f"   {r['storm_name']:10s} {r['imd_wind_kt']} kt  {r['quality']}")
