# Federated Learning-Based Intrusion Detection for Industrial IoT Networks

**CS-426 Parallel & Distributed Computing | Semester Project**
Department of Computer Science, Air University Islamabad
Instructor: Sir Muhammad Bilal

| Group Member | Registration No. |
| --- | --- |
| Faiza Khadim | 231614 |
| Mishal Saleem | 231626 |
| Jahangir Islam | 231635 |

## Overview

Factory (Industrial IoT) networks are a common target for cyber attacks. An intrusion detection system (IDS) is an AI model that classifies network traffic as **normal** or **attack**.

The usual way to train it is to send all device data to one central server. That exposes private data and loads the network. **Federated learning** fixes this. Each device trains the model on its own data and sends only the model weights to a server. The server averages them (**FedAvg**) and sends the improved model back. This repeats for several rounds. The raw data never leaves the device.

This project **reproduces** a 2026 journal paper on federated intrusion detection and **extends** it with a real multi-laptop network test and network cost measurements.

## Base Paper

G. D. Pecherle, R. Ș. Győrődi and C. A. Győrődi, "Federated Learning-Based Intrusion Detection in Industrial IoT Networks," *Future Internet*, vol. 18, no. 1, art. 2, 2026.

- Paper: https://www.mdpi.com/1999-5903/18/1/2
- DOI: https://doi.org/10.3390/fi18010002
- Original code by the first author: https://github.com/gpecherle/federated-iiot-ids

The code in `src/` is based on the original repository. Our additions are listed below.

## Our Additions

| File | What it does |
| --- | --- |
| `src/fl_server_eval.py` | Flower server for the real network run. Every round it records accuracy, round time, exact weight payload and real network traffic (psutil). Saves `outputs/<tag>_history.csv`. |
| `run_experiments.py` | Runs Phase 1, Phase 2 and the single-laptop Phase 3 baseline in one go. Saves `outputs/results_summary.csv`. |
| `1_setup.bat` | Creates the Python 3.11 environment and installs everything (Windows). |
| `2_run_experiments.bat` | Runs all experiments (Windows). |
| `3_server.bat` / `4_client.bat` | Double-click files for the multi-laptop Wi-Fi run. |
| `src/compression.py` | **Our improvement:** fp16 and int8 weight compression for FedAvg. |
| `src/run_fl_compare.py` | FedAvg simulation with compression, real Flower message sizes and fixed seeds. |
| `run_improvement.py` / `5_run_improvement.bat` | Runs the full improvement experiment (fp32, fp16, int8; 5, 10, 20 clients; IID and non-IID; 3 seeds). |
| `docs/STEPS.md` | Full step-by-step commands. |
| `docs/SUBMISSION_GUIDE.md` | Requirement checklist and demo video script. |

## Setup

- Model: MLP, 2 hidden layers of 64 neurons (ReLU), 2 outputs. Adam, learning rate 0.001, batch 256.
- Data: synthetic (scikit-learn), 50,000 samples, 32 features (20 informative, 4 redundant, 8 noise), about 60% normal and 40% attack, 80/20 train/test split.
- Federated learning: Flower 1.9.0, FedAvg, 10 rounds. IID and non-IID (Dirichlet alpha 0.6) splits.
- Hardware: AMD Ryzen 5 5600H (6 cores, 12 threads), 7.4 GB RAM, Windows, Python 3.11.9, PyTorch 2.2.2 (CPU).

## Results

| Experiment | Clients | Paper | Ours | Time |
| --- | --- | --- | --- | --- |
| Centralized | - | 0.989 | **0.989** | 21.8 s |
| Federated, IID | 10 | 0.972 | **0.969** | 25.6 s |
| Federated, IID | 5 | 0.982 | **0.982** | 23.6 s |
| Federated, IID | 20 | 0.941 | **0.944** | 24.0 s |
| Federated, non-IID (avg of 3 runs) | 10 | - | **0.915** (0.803 to 0.975) | about 23 s each |
| Server + 2 clients as separate processes, 1 laptop | 2 | - | **0.987** | 11.1 s (about 0.9 s per round) |
| Real network: server on laptop 1, 2 clients on laptop 2 (Wi-Fi), fp32 | 2 | - | **0.9877** | about 0.70 s per round, 113.4 KB per round |
| Real network, int8 compression (ours) | 2 | - | **0.9879** | about 0.65 s per round, 35.9 KB per round |

Raw numbers: `results/results_summary.csv`, `results/local_history.csv`, `results/network_fp32_history.csv` and `results/network_int8_history.csv`. Network figures are medians of rounds 2 to 10 (round 1 includes waiting for clients to join). Non-IID splits are random in the original code; we added `--seed` to `generate_data.py` so they can be repeated.

## Findings

1. **Reproduction matches the paper** within 0.3% accuracy.
2. **Non-IID training is unstable.** The same setting gave 0.975 in one run and 0.803 in another. The Dirichlet split is random, so some clients get almost only one class. The paper does not report this variation.
3. **The paper's communication cost proxy undercounts traffic.** It counts the model once per round with 8-byte values, which gives the paper's "below 1 MB" total. Measured from the real Flower messages, 10 rounds with 10 clients transfer 5.03 MB, and with 20 clients 10.06 MB, about 5 and 10 times the estimate.
4. **On a single laptop the network card sees almost no traffic**, because server and clients talk over localhost. On the real two-laptop Wi-Fi run, fp32 used 113.4 KB per round.
5. **int8 compression works on a real network.** It cut measured traffic from 113.4 KB to 35.9 KB per round (68% less) while final accuracy stayed the same (0.9877 vs 0.9879).

## Improvement: Weight Compression

Communication dominates FL rounds on slow links, so we compress the weights in both directions. The server decompresses to float32 before averaging, so FedAvg itself is unchanged.

| Setting | fp32 (paper) | fp16 (ours) | int8 (ours) | Accuracy change |
| --- | --- | --- | --- | --- |
| IID, 5 clients | 257.6 KB/round | 132.5 (-48.6%) | 78.0 (-69.7%) | at most 0.01 pts |
| IID, 10 clients | 515.2 | 265.1 (-48.5%) | 156.0 (-69.7%) | at most 0.01 pts |
| IID, 20 clients | 1030.3 | 530.2 (-48.5%) | 312.0 (-69.7%) | at most 0.02 pts |
| Non-IID, 10 clients | 515.2 | 265.1 (-48.5%) | 156.0 (-69.7%) | at most 0.02 pts |

Mean of seeds 1 to 3. Raw numbers: `results/improvement_summary.csv`. With the real server and two client processes, measured traffic fell from about 105 KB to about 35 KB per round with int8, at 98.4% accuracy both ways.

To use compression on the real network, start the server with `--compress fp16` or `--compress int8` (or pick it when `3_server.bat` asks). Clients follow the server automatically.

## How to Run (Windows)

1. Install Python 3.11.
2. Double-click `1_setup.bat` and wait for `SETUP_DONE` in `setup_log.txt`.
3. Double-click `2_run_experiments.bat`. Results appear in `outputs/results_summary.csv`.

Manual commands:

```bash
python src/generate_data.py --clients 10 --non_iid 0.0
python src/train_centralized.py --epochs 8
python src/run_fl.py --rounds 10 --clients 10
```

Delete the `data` folder before each new `generate_data.py` run.

## Multi-Laptop Run (Wi-Fi)

We used 2 laptops on the same Wi-Fi network: laptop 1 runs the server, laptop 2 runs both clients in two windows.

1. **Server laptop:** double-click `3_server.bat`. It shows the laptop's IP address and asks which compression to use. Allow TCP port 8080 in the firewall once. For laptops in different places, join them with Tailscale and use the 100.x.x.x address.
2. **Client laptop:** double-click `4_client.bat`, enter the server IP and client number 0. Wait until it connects, then open `4_client.bat` again and enter client number 1. With 3 laptops, run one client on each.
3. Results are saved to `outputs/network_<mode>_history.csv` on the server.

## PDC Concepts Covered

- Distributed client-server architecture (Flower over gRPC, port 8080)
- Parallel local training on multiple clients
- Synchronization: the server waits for all clients each round
- Communication cost of exchanging model weights
- Scalability with 5, 10 and 20 clients

## Tools

Python 3.11, PyTorch 2.2.2, Flower 1.9.0, scikit-learn, pandas, Matplotlib, psutil
