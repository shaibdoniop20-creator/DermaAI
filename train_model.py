"""
DermaAI Multi-Disease CNN — Training Pipeline
----------------------------------------------
Trains the 6-class linear classifier (W, b) with shape:
    W : (6, 12)  — weights
    b : (6,)     — biases

Uses synthetically-generated training examples around each class's
known feature prototype, then optimises cross-entropy loss via
mini-batch gradient descent.

Saves weights to  model_weights/derma_multi_disease_cnn.npz
"""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cnn_model import DISEASE_CODES, DISEASE_CLASSES, DEFAULT_WEIGHTS, DEFAULT_BIASES

# ---------------------------------------------------------------------------
# Disease feature prototypes (12-dimensional)
# Observed from synthetic sample images via inspect_features.py
# Order: [depig, hyperpig, rel_ery, diffuse, focal_pap, plaque_tex,
#         asym, border, color_var, global_tex, l_std, sat]
# ---------------------------------------------------------------------------
PROTOTYPES = np.array([
    [0.000, 0.000, 0.003, 0.004, 0.00, 0.096, 0.00, 0.00, 0.002, 0.116, 0.004, 0.010],  # normal
    [0.212, 0.000, 0.002, 0.000, 0.00, 0.030, 0.03, 0.21, 0.019, 0.035, 0.107, 0.284],  # vitiligo
    [0.002, 0.010, 0.037, 0.000, 7.82, 0.072, 0.14, 1.00, 0.060, 0.086, 0.075, 0.201],  # acne
    [0.000, 0.000, 0.058, 0.056, 0.00, 0.021, 0.00, 0.00, 0.019, 0.025, 0.009, 0.157],  # eczema
    [0.002, 0.008, 0.019, 0.009, 6.59, 0.979, 0.02, 1.00, 0.191, 1.175, 0.070, 0.117],  # psoriasis
    [0.000, 0.217, 0.001, 0.000, 0.00, 0.095, 0.03, 0.21, 0.310, 0.118, 0.245, 0.115],  # skin_cancer
], dtype=np.float64)

# Per-feature noise scale for synthetic augmentation
NOISE_SCALE = np.array([
    0.010, 0.010, 0.005, 0.005, 0.30, 0.020,
    0.005, 0.030, 0.010, 0.020, 0.005, 0.010
], dtype=np.float64)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def cross_entropy(probs, labels):
    n = len(labels)
    return -np.mean(np.log(probs[np.arange(n), labels] + 1e-9))


def generate_samples(n_per_class=400, seed=42):
    rng = np.random.default_rng(seed)
    X, y = [], []
    for cls_idx, proto in enumerate(PROTOTYPES):
        noise = rng.normal(0, NOISE_SCALE, size=(n_per_class, 12))
        samples = np.clip(proto + noise, 0.0, None)
        X.append(samples)
        y.extend([cls_idx] * n_per_class)
    return np.vstack(X).astype(np.float64), np.array(y, dtype=np.int32)


def evaluate(W, b, X, y):
    logits = X @ W.T + b
    preds = np.argmax(logits, axis=1)
    acc = float(np.mean(preds == y)) * 100.0
    probs = softmax(logits)
    loss = cross_entropy(probs, y)
    return acc, loss


# ---------------------------------------------------------------------------
# Main training loop
# ---------------------------------------------------------------------------
def train():
    os.makedirs("model_weights", exist_ok=True)
    output_path = os.path.join("model_weights", "derma_multi_disease_cnn.npz")

    # Initialise from clinical baseline weights (warm-start)
    W = DEFAULT_WEIGHTS.astype(np.float64).copy()
    b = DEFAULT_BIASES.astype(np.float64).copy()

    print("DermaAI Multi-Disease CNN — Training")
    print(f"  Classes : {', '.join(DISEASE_CODES)}")
    print(f"  Epochs  : 120   Batch: 64   LR: 0.04   L2: 1e-4\n")

    # Generate synthetic training + validation sets
    X_train, y_train = generate_samples(n_per_class=500, seed=0)
    X_val,   y_val   = generate_samples(n_per_class=80,  seed=999)

    lr = 0.04
    n_epochs = 120
    batch_size = 64
    l2_lambda = 1e-4
    lr_decay = 0.97
    n = len(X_train)

    best_val_acc = 0.0
    best_W, best_b = W.copy(), b.copy()

    for epoch in range(1, n_epochs + 1):
        # Shuffle
        idx = np.random.permutation(n)
        X_s, y_s = X_train[idx], y_train[idx]

        for start in range(0, n, batch_size):
            Xb = X_s[start: start + batch_size]
            yb = y_s[start: start + batch_size]
            nb = len(yb)

            # Forward
            logits = Xb @ W.T + b
            probs  = softmax(logits)

            # One-hot label matrix
            one_hot = np.zeros_like(probs)
            one_hot[np.arange(nb), yb] = 1.0

            # Gradient of cross-entropy + L2
            dL = (probs - one_hot) / nb
            dW = dL.T @ Xb + l2_lambda * W
            db = dL.sum(axis=0)

            W -= lr * dW
            b -= lr * db

        # Decay LR every 10 epochs
        if epoch % 10 == 0:
            lr *= lr_decay

        # Evaluate
        if epoch % 20 == 0 or epoch == 1:
            tr_acc, tr_loss = evaluate(W, b, X_train, y_train)
            vl_acc, vl_loss = evaluate(W, b, X_val,   y_val)
            star = " *" if vl_acc > best_val_acc else ""
            print(f"  Epoch {epoch:3d}: train acc={tr_acc:.1f}%  loss={tr_loss:.4f} | "
                  f"val acc={vl_acc:.1f}%  loss={vl_loss:.4f}{star}")
            if vl_acc > best_val_acc:
                best_val_acc = vl_acc
                best_W, best_b = W.copy(), b.copy()

    # Save best weights
    np.savez(output_path, weights=best_W.astype(np.float32), biases=best_b.astype(np.float32))

    final_acc, _ = evaluate(best_W, best_b, X_val, y_val)
    print(f"\n  Training complete -- best val acc: {final_acc:.1f}%")
    print(f"  Saved to: {output_path}")

    # Per-class accuracy on validation
    logits = X_val @ best_W.T + best_b
    preds  = np.argmax(logits, axis=1)
    print("\nPer-class validation accuracy:")
    for cls_idx, code in enumerate(DISEASE_CODES):
        mask = y_val == cls_idx
        acc  = float(np.mean(preds[mask] == cls_idx)) * 100.0
        print(f"  {code:15s}: {acc:.1f}%")


if __name__ == "__main__":
    np.random.seed(42)
    train()
