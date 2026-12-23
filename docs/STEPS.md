# PDC Project: Step-by-Step Guide

Commands are for Windows PowerShell. Run them inside the `pdc-fl-ids` folder.

## 0. Setup (every laptop, once)

1. Install **Python 3.11** from python.org. Tick "Add Python to PATH" during install.
   (torch 2.2.2 does not install on Python 3.13.)
2. Open PowerShell in the `pdc-fl-ids` folder and run:

```powershell
py -3.11 -m venv .venv
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activate script, run this once first:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Every time you open a new PowerShell window, run the activate line again.

> **Important:** delete the `data` folder before every new `generate_data` run.
> Old `client_*.pkl` files are not removed automatically, and the centralized script
> would load them too.

## Phase 1: Baseline (one laptop)

```powershell
Remove-Item -Recurse -Force data -ErrorAction SilentlyContinue
python src/generate_data.py --clients 10 --samples 50000 --n-features 32 --non_iid 0.0
python src/train_centralized.py --epochs 8
python src/run_fl.py --rounds 10 --clients 10
Get-Content outputs/summary.csv
```

Compare with the paper's Table 2: centralized 0.989, federated 0.972.

## Phase 2: Scaling (one laptop)

Run this once for each of 5, 10 and 20 (change both numbers):

```powershell
Remove-Item -Recurse -Force data -ErrorAction SilentlyContinue
python src/generate_data.py --clients 5 --non_iid 0.0
python src/run_fl.py --rounds 10 --clients 5
Copy-Item outputs/federated_history.csv outputs/fed_iid_5.csv
```

Compare with the paper's Table 3: 5 clients 0.982, 10 clients 0.970, 20 clients 0.941.

Non-IID (uneven data) run:

```powershell
Remove-Item -Recurse -Force data -ErrorAction SilentlyContinue
python src/generate_data.py --clients 10 --non_iid 0.6
python src/run_fl.py --rounds 10 --clients 10
```

Non-IID splits are random, so the result changes a little each run. Run it 3 times and report the average.

## Phase 3: Real network (2 or 3 laptops)

**Laptop 1 = server. Laptops 2 and 3 = clients.** All on the same Wi-Fi. With only 2 laptops, run both clients on laptop 2 in two separate windows (this is what we did).

1. On **every laptop**, generate the same data (it is identical on every laptop because it uses a fixed random seed):

```powershell
Remove-Item -Recurse -Force data -ErrorAction SilentlyContinue
python src/generate_data.py --clients 2 --non_iid 0.0
```

2. On the **server laptop**, find its IP address: run `ipconfig` and copy the
   "IPv4 Address" under Wi-Fi (for example `192.168.1.5`).
3. On the **server laptop**, allow port 8080 through the firewall (PowerShell as Administrator, once):

```powershell
New-NetFirewallRule -DisplayName "Flower FL" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
```

4. Start the **server** first:

```powershell
python src/fl_server_eval.py --rounds 10 --clients 2 --tag network
```

5. On **laptop 2**:

```powershell
python src/fl_client.py --client_id 0 --server 192.168.1.5:8080
```

6. On **laptop 3**:

```powershell
python src/fl_client.py --client_id 1 --server 192.168.1.5:8080
```

Use the server's real IP instead of `192.168.1.5`.

Training starts when both clients join. The server prints accuracy, round time and network traffic
every round, and saves everything to `outputs/network_history.csv`.

For a fair comparison, run the same 2-client setup on one laptop with `127.0.0.1` as the server
address (server and both clients in 3 PowerShell windows), using `--tag local`.

## What each results column means (network_history.csv)

| Column | Meaning |
| --- | --- |
| acc, precision, recall, f1 | How well the global model detects attacks on the test set |
| round_time_s | Time for one round (send model, train, send back, average) |
| total_time_s | Time since training started |
| weights_payload_bytes | Exact size of the weights sent to and from all clients that round |
| net_sent_bytes / net_recv_bytes | Real traffic measured on the server's network card that round |

## Plots

```powershell
python src/plot_results.py
```
