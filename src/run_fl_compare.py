# Improvement experiment: FedAvg with and without weight compression.
#
# Same simulation as run_fl.py (clients trained one after another on one machine),
# with three changes:
#   1. weights are compressed both ways (server -> client and client -> server)
#      using fp32 (baseline), fp16 or int8, see compression.py
#   2. the traffic of every round is measured from the real Flower message bytes
#      (flwr.common.ndarrays_to_parameters), not estimated
#   3. a fixed --seed makes runs repeatable, so modes are compared fairly
#
# Example:
#   python src/run_fl_compare.py --clients 10 --mode fp16 --seed 1 --tag iid10_fp16_s1
# Results: outputs/compare_<tag>.csv (one row per round)
import argparse, json, pickle, random, time
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from flwr.common import ndarrays_to_parameters
from sklearn.metrics import precision_recall_fscore_support
from model import MLP
from utils import DATA_DIR, OUT_DIR
from compression import compress, decompress, payload_bytes, MODES


def wire_bytes(arrays):
    """Bytes of the arrays exactly as Flower serializes them for the network."""
    return int(sum(len(t) for t in ndarrays_to_parameters(arrays).tensors))


def set_params(model, arrays):
    sd = model.state_dict()
    for k, a in zip(sd.keys(), arrays):
        sd[k] = torch.tensor(np.asarray(a, dtype=np.float32))
    model.load_state_dict(sd)


def get_params(model):
    return [p.detach().cpu().numpy().astype(np.float32) for p in model.state_dict().values()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--clients", type=int, default=10)
    ap.add_argument("--hidden", type=int, default=64)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--local_epochs", type=int, default=1)
    ap.add_argument("--mode", choices=MODES, default="fp32")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tag", type=str, default=None)
    args = ap.parse_args()

    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    torch.set_num_threads(1)

    n_features = json.load(open(DATA_DIR / "meta.json"))["n_features"]
    test = pickle.load(open(DATA_DIR / "test.pkl", "rb"))
    X_te = torch.tensor(test["X"], dtype=torch.float32)
    y_te = test["y"]
    parts = [pickle.load(open(DATA_DIR / f"client_{i}.pkl", "rb")) for i in range(args.clients)]
    loaders = []
    for i, p in enumerate(parts):
        g = torch.Generator().manual_seed(args.seed * 1000 + i)
        ds = TensorDataset(torch.tensor(p["X"], dtype=torch.float32), torch.tensor(p["y"], dtype=torch.long))
        loaders.append(DataLoader(ds, batch_size=args.batch, shuffle=True, generator=g))

    global_model = MLP(n_features, hidden=args.hidden)
    global_params = get_params(global_model)
    local = MLP(n_features, hidden=args.hidden)
    loss_fn = nn.CrossEntropyLoss()
    history = []

    for rnd in range(1, args.rounds + 1):
        t0 = time.perf_counter()
        # Server -> clients: one compressed copy of the global model per client
        down = compress(global_params, args.mode)
        down_wire = wire_bytes(down) * args.clients
        down_raw = payload_bytes(down) * args.clients
        received = decompress(down, args.mode)

        updates, sizes, up_wire, up_raw = [], [], 0, 0
        for i, loader in enumerate(loaders):
            set_params(local, received)
            opt = torch.optim.Adam(local.parameters(), lr=args.lr)
            local.train()
            for _ in range(args.local_epochs):
                for xb, yb in loader:
                    opt.zero_grad()
                    loss_fn(local(xb), yb).backward()
                    opt.step()
            # Client -> server: compressed update
            up = compress(get_params(local), args.mode)
            up_wire += wire_bytes(up)
            up_raw += payload_bytes(up)
            updates.append(decompress(up, args.mode))
            sizes.append(len(loader.dataset))

        total = sum(sizes)
        global_params = [sum((sizes[j] / total) * updates[j][k] for j in range(len(updates))).astype(np.float32)
                         for k in range(len(updates[0]))]
        set_params(global_model, global_params)
        global_model.eval()
        with torch.no_grad():
            y_pred = global_model(X_te).argmax(dim=1).numpy()
        acc = float((y_pred == y_te).mean())
        pr, rc, f1, _ = precision_recall_fscore_support(y_te, y_pred, average="macro", zero_division=0)
        history.append({"round": rnd, "mode": args.mode, "clients": args.clients, "seed": args.seed,
                        "acc": acc, "precision": pr, "recall": rc, "f1": f1,
                        "wire_bytes": down_wire + up_wire, "raw_bytes": down_raw + up_raw,
                        "round_time_s": time.perf_counter() - t0})

    tag = args.tag or f"c{args.clients}_{args.mode}_s{args.seed}"
    pd.DataFrame(history).to_csv(OUT_DIR / f"compare_{tag}.csv", index=False)
    last = history[-1]
    print(f"{tag}: acc={last['acc']:.4f} f1={last['f1']:.4f} traffic/round={last['wire_bytes']/1024:.1f} KB")


if __name__ == "__main__":
    main()
