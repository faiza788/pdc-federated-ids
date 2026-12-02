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
| `docs/STEPS.md` | Full step-by-step commands. |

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

Raw numbers: `results/results_summary.csv` and `results/local_history.csv`.

## Findings

1. **Reproduction matches the paper** within 0.3% accuracy.
2. **Non-IID training is unstable.** The same setting gave 0.975 in one run and 0.803 in another. The Dirichlet split is random, so some clients get almost only one class. The paper does not report this variation.
3. **The paper's communication cost proxy undercounts traffic.** It counts the model once per round with 8-byte values. The real payload per round is 2 x clients x 25.6 KB (6,402 float32 parameters, sent to and received from every client). `fl_server_eval.py` measures this directly.
4. **On a single laptop the network card sees almost no traffic**, because server and clients talk over localhost. A real Wi-Fi deployment is needed to see the true communication cost.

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

All laptops on the same Wi-Fi network.

1. **Server laptop:** double-click `3_server.bat`. It shows the laptop's IP address. Allow TCP port 8080 in the firewall once.
2. **Client laptops:** double-click `4_client.bat`, enter the server IP and client number (0 or 1).
3. Results are saved to `outputs/network_history.csv` on the server.

## PDC Concepts Covered

- Distributed client-server architecture (Flower over gRPC, port 8080)
- Parallel local training on multiple clients
- Synchronization: the server waits for all clients each round
- Communication cost of exchanging model weights
- Scalability with 5, 10 and 20 clients

## Tools

Python 3.11, PyTorch 2.2.2, Flower 1.9.0, scikit-learn, pandas, Matplotlib, psutil
