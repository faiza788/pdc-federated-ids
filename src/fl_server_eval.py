# Flower server for the real multi-laptop run.
# Same FedAvg as fl_server.py, plus:
#   - evaluates the global model on the shared test set after every round
#   - records the wall-clock time of every round
#   - records the real network traffic on this laptop (bytes sent + received)
#   - computes the exact size of the model weights sent each round
#   - optional weight compression (--compress fp16 / int8), our improvement
# Results are saved to outputs/<tag>_history.csv
import argparse, json, pickle, time
import numpy as np
import pandas as pd
import psutil
import torch
import flwr as fl
from flwr.common import ndarrays_to_parameters, parameters_to_ndarrays
from flwr.common import FitIns
from sklearn.metrics import precision_recall_fscore_support
from compression import compress, decompress, MODES
from model import MLP
from utils import DATA_DIR, OUT_DIR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--clients", type=int, default=2, help="how many clients must join before training starts")
    ap.add_argument("--hidden", type=int, default=64)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--tag", type=str, default="network", help="name used for the results file")
    ap.add_argument("--compress", choices=MODES, default="fp32", help="weight compression on the network (our improvement)")
    args = ap.parse_args()

    meta = json.load(open(DATA_DIR / "meta.json"))
    n_features = meta["n_features"]
    test = pickle.load(open(DATA_DIR / "test.pkl", "rb"))
    X_te = torch.tensor(test["X"], dtype=torch.float32)
    y_te = test["y"]
    model = MLP(n_features, hidden=args.hidden)

    history = []
    state = {"t_start": None, "t_last": None, "net_last": None}

    def model_bytes(parameters):
        # size of one model copy as it travels on the network (after compression)
        return int(sum(np.asarray(p).nbytes for p in compress(parameters, args.compress)))

    def evaluate(server_round, parameters, config):
        now = time.perf_counter()
        net = psutil.net_io_counters()
        sd = model.state_dict()
        for k, p in zip(sd.keys(), parameters):
            sd[k] = torch.tensor(p)
        model.load_state_dict(sd)
        model.eval()
        with torch.no_grad():
            y_pred = model(X_te).argmax(dim=1).numpy()
        acc = float((y_pred == y_te).mean())
        pr, rc, f1, _ = precision_recall_fscore_support(y_te, y_pred, average="macro", zero_division=0)

        if server_round == 0:
            # Round 0 = starting model, before any training
            state["t_start"] = now
            print(f"[round 0] starting accuracy {acc:.4f}")
        else:
            w = model_bytes(parameters)
            history.append({
                "round": server_round, "compress": args.compress,
                "acc": acc, "precision": pr, "recall": rc, "f1": f1,
                "round_time_s": now - state["t_last"],
                "total_time_s": now - state["t_start"],
                "weights_payload_bytes": 2 * args.clients * w,  # sent to + received from every client
                "net_sent_bytes": net.bytes_sent - state["net_last"].bytes_sent,
                "net_recv_bytes": net.bytes_recv - state["net_last"].bytes_recv,
            })
            r = history[-1]
            print(f"[round {server_round}] acc {acc:.4f} | round time {r['round_time_s']:.2f}s | "
                  f"network sent {r['net_sent_bytes']/1024:.0f} KB, received {r['net_recv_bytes']/1024:.0f} KB")
            pd.DataFrame(history).to_csv(OUT_DIR / f"{args.tag}_history.csv", index=False)
        state["t_last"] = now
        state["net_last"] = net
        return 0.0, {"accuracy": acc}

    class CompressedFedAvg(fl.server.strategy.FedAvg):
        """FedAvg that sends compressed weights to clients and decompresses
        their compressed updates back to float32 before averaging."""

        def configure_fit(self, server_round, parameters, client_manager):
            plan = super().configure_fit(server_round, parameters, client_manager)
            sent = ndarrays_to_parameters(compress(parameters_to_ndarrays(parameters), args.compress))
            return [(c, FitIns(sent, {**ins.config, "compress": args.compress})) for c, ins in plan]

        def aggregate_fit(self, server_round, results, failures):
            for _, fit_res in results:
                arrays = decompress(parameters_to_ndarrays(fit_res.parameters), args.compress)
                fit_res.parameters = ndarrays_to_parameters(arrays)
            return super().aggregate_fit(server_round, results, failures)

    strategy = CompressedFedAvg(
        fraction_fit=1.0,
        fraction_evaluate=0.0,          # clients don't evaluate; the server does it on the test set
        min_fit_clients=args.clients,
        min_available_clients=args.clients,
        evaluate_fn=evaluate,
    )
    print(f"Server waiting for {args.clients} clients on port {args.port} (compression: {args.compress}) ...")
    fl.server.start_server(
        server_address=f"0.0.0.0:{args.port}",
        strategy=strategy,
        config=fl.server.ServerConfig(num_rounds=args.rounds),
    )
    print(f"Saved results to outputs/{args.tag}_history.csv")


if __name__ == "__main__":
    main()
