# Our improvement: compress model weights before they travel over the network.
#
#   fp32 : no compression (what the paper does) - 4 bytes per weight
#   fp16 : 16-bit floats                        - 2 bytes per weight (50% less traffic)
#   int8 : 8-bit linear quantization per tensor - 1 byte per weight + 8 bytes scale/offset (about 75% less)
#
# Clients compress what they send; the server decompresses back to float32
# before averaging (FedAvg), so the averaging itself stays exact.
import numpy as np

MODES = ("fp32", "fp16", "int8")


def compress(arrays, mode):
    """List of float32 arrays -> list of arrays ready to send."""
    if mode == "fp32":
        return [np.asarray(a, dtype=np.float32) for a in arrays]
    if mode == "fp16":
        return [np.asarray(a, dtype=np.float16) for a in arrays]
    if mode == "int8":
        out = []
        for a in arrays:
            a = np.asarray(a, dtype=np.float32)
            lo, hi = float(a.min()), float(a.max())
            scale = (hi - lo) / 255.0 if hi > lo else 1.0
            q = np.round((a - lo) / scale).astype(np.uint8)
            out.append(q)
            out.append(np.array([lo, scale], dtype=np.float32))  # 8 bytes per tensor
        return out
    raise ValueError(mode)


def decompress(arrays, mode):
    """Inverse of compress: always returns float32 arrays."""
    if mode in ("fp32", "fp16"):
        return [np.asarray(a, dtype=np.float32) for a in arrays]
    if mode == "int8":
        out = []
        for q, meta in zip(arrays[0::2], arrays[1::2]):
            lo, scale = float(meta[0]), float(meta[1])
            out.append(q.astype(np.float32) * scale + lo)
        return out
    raise ValueError(mode)


def payload_bytes(arrays):
    """Raw bytes of the arrays as sent (excluding the small framing overhead)."""
    return int(sum(np.asarray(a).nbytes for a in arrays))
