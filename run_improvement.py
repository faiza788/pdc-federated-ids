# Runs the improvement experiment: FedAvg with fp32 (baseline), fp16 and int8 weight compression.
#   IID with 5, 10 and 20 clients, and non-IID (Dirichlet alpha 0.6) with 10 clients.
#   Every setting is repeated with seeds 1, 2 and 3.
# Results:
#   outputs/compare_*.csv            one file per run, one row per round
#   outputs/improvement_summary.csv  final accuracy, F1 and traffic per run
import subprocess, sys, shutil, csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
MODES = ["fp32", "fp16", "int8"]
SEEDS = [1, 2, 3]
rows = []


def run(args):
    r = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:]); raise SystemExit(1)


def gen(clients, non_iid, seed):
    shutil.rmtree(ROOT / "data", ignore_errors=True)
    run(["src/generate_data.py", "--clients", str(clients), "--non_iid", str(non_iid), "--seed", str(seed)])


for split, clients_list, alpha in [("IID", [5, 10, 20], 0.0), ("non-IID", [10], 0.6)]:
    for clients in clients_list:
        for seed in SEEDS:
            gen(clients, alpha, seed)
            for mode in MODES:
                tag = f"{'iid' if split == 'IID' else 'noniid'}{clients}_{mode}_s{seed}"
                run(["src/run_fl_compare.py", "--clients", str(clients), "--mode", mode, "--seed", str(seed), "--tag", tag])
                with open(OUT / f"compare_{tag}.csv") as f:
                    last = list(csv.DictReader(f))[-1]
                rows.append({"split": split, "clients": clients, "mode": mode, "seed": seed,
                             "accuracy": round(float(last["acc"]), 4), "f1": round(float(last["f1"]), 4),
                             "kb_per_round": round(int(last["wire_bytes"]) / 1024, 1)})
                print(rows[-1], flush=True)

with open(OUT / "improvement_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("DONE  outputs/improvement_summary.csv")
