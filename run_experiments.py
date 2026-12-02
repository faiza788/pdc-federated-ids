# Runs Phase 1, Phase 2 and the local (single-laptop) Phase 3 baseline in one go.
# Results: outputs/results_summary.csv  (one row per experiment)
import subprocess, sys, time, shutil, csv, platform, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
DATA = ROOT / "data"
rows = []

def run(args, label):
    t = time.perf_counter()
    r = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True)
    dt = time.perf_counter() - t
    if r.returncode != 0:
        print(f"!! {label} FAILED\n{r.stderr[-2000:]}", flush=True)
        raise SystemExit(1)
    return dt

def fresh_data(clients, non_iid):
    shutil.rmtree(DATA, ignore_errors=True)
    run(["src/generate_data.py", "--clients", str(clients), "--samples", "50000",
         "--n-features", "32", "--non_iid", str(non_iid)], "generate")

def last(csv_path, col):
    with open(csv_path) as f:
        return float(list(csv.DictReader(f))[-1][col])

def record(phase, name, clients, split, acc, f1, secs, paper=""):
    rows.append({"phase": phase, "experiment": name, "clients": clients, "split": split,
                 "accuracy": round(acc, 4), "f1": round(f1, 4), "time_s": round(secs, 2), "paper_accuracy": paper})
    print(f"{phase:8} {name:28} clients={clients:<3} {split:8} acc={acc:.4f}  f1={f1:.4f}  time={secs:.1f}s  paper={paper}", flush=True)

print(f"Machine: {platform.processor()} | {os.cpu_count()} logical CPUs | Python {platform.python_version()}", flush=True)

# ---------- Phase 1: baseline ----------
fresh_data(10, 0.0)
t = run(["src/train_centralized.py", "--test_size", "0.2", "--hidden", "64", "--epochs", "8", "--batch", "256", "--lr", "1e-3"], "centralized")
h = OUT / "centralized_history.csv"
record("Phase 1", "Centralized", "-", "-", last(h, "acc"), last(h, "f1"), t, "0.989")
t = run(["src/run_fl.py", "--rounds", "10", "--clients", "10"], "fl10")
shutil.copy(OUT / "federated_history.csv", OUT / "fed_iid_10.csv")
h = OUT / "fed_iid_10.csv"
record("Phase 1", "Federated (FedAvg)", 10, "IID", last(h, "acc"), last(h, "f1"), t, "0.972")

# ---------- Phase 2: scaling ----------
paper = {5: "0.982", 10: "0.970", 20: "0.941"}
for n in (5, 20):
    fresh_data(n, 0.0)
    t = run(["src/run_fl.py", "--rounds", "10", "--clients", str(n)], f"fl{n}")
    shutil.copy(OUT / "federated_history.csv", OUT / f"fed_iid_{n}.csv")
    h = OUT / f"fed_iid_{n}.csv"
    record("Phase 2", "Federated scaling", n, "IID", last(h, "acc"), last(h, "f1"), t, paper[n])

accs = []
for k in (1, 2, 3):
    fresh_data(10, 0.6)
    t = run(["src/run_fl.py", "--rounds", "10", "--clients", "10"], "noniid")
    shutil.copy(OUT / "federated_history.csv", OUT / f"fed_noniid_10_run{k}.csv")
    h = OUT / f"fed_noniid_10_run{k}.csv"
    accs.append(last(h, "acc"))
    record("Phase 2", f"Federated non-IID run {k}", 10, "non-IID", last(h, "acc"), last(h, "f1"), t)
print(f"Non-IID average accuracy over 3 runs: {sum(accs)/3:.4f}", flush=True)

# ---------- Phase 3 baseline: server + 2 clients on THIS laptop ----------
fresh_data(2, 0.0)
srv = subprocess.Popen([PY, "src/fl_server_eval.py", "--rounds", "10", "--clients", "2", "--tag", "local"],
                       cwd=ROOT, stdout=open(OUT / "local_server_log.txt", "w"), stderr=subprocess.STDOUT)
time.sleep(8)
cl = [subprocess.Popen([PY, "src/fl_client.py", "--client_id", str(i), "--server", "127.0.0.1:8080"],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in (0, 1)]
srv.wait(timeout=600)
for c in cl: c.wait(timeout=60)
h = OUT / "local_history.csv"
record("Phase 3", "Server + 2 clients, 1 laptop", 2, "IID", last(h, "acc"), last(h, "f1"), last(h, "total_time_s"))

with open(OUT / "results_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("ALL_DONE  results saved to outputs/results_summary.csv", flush=True)
