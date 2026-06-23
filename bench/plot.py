"""Read bench/results/bench_r*.json and plot throughput vs latency."""
import json
import glob
import pathlib
import sys

try:
    import matplotlib.pyplot as plt
except ImportError:
    sys.exit("pip install matplotlib")

results = []
for path in sorted(glob.glob("bench/results/bench_r*.json")):
    with open(path) as f:
        d = json.load(f)
    rate = int(pathlib.Path(path).stem.split("r")[1])
    results.append({
        "rate":        rate,
        "throughput":  d.get("output_throughput", 0),
        "p99_ttft_ms": d.get("p99_ttft_ms", d.get("p99_e2el_ms", 0)),
        "p99_e2el_ms": d.get("p99_e2el_ms", 0),
    })

results.sort(key=lambda r: r["rate"])
rates  = [r["rate"]        for r in results]
tput   = [r["throughput"]  for r in results]
ttft   = [r["p99_ttft_ms"] for r in results]
e2el   = [r["p99_e2el_ms"] for r in results]

fig, ax1 = plt.subplots(figsize=(9, 4))
ax1.plot(rates, tput, "b-o", label="Output throughput (tok/s)")
ax1.set_xlabel("Request rate (req/s)")
ax1.set_ylabel("Throughput (tok/s)", color="b")
ax1.tick_params(axis="y", labelcolor="b")

ax2 = ax1.twinx()
ax2.plot(rates, ttft, "r--s",  label="p99 TTFT (ms)")
ax2.plot(rates, e2el, "m:^",   label="p99 E2E (ms)")
ax2.set_ylabel("Latency (ms)", color="darkred")
ax2.tick_params(axis="y", labelcolor="darkred")

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

plt.title("vLLM throughput vs latency sweep")
fig.tight_layout()
out = "bench/results/throughput_vs_latency.png"
plt.savefig(out, dpi=120)
print(f"Saved {out}")
