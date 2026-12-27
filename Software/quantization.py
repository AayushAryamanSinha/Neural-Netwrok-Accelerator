import numpy as np
from pathlib import Path

weights = np.load(Path(__file__).resolve().with_name("weights.npz"))

W1 = weights["W1"]
W2 = weights["W2"]
W3 = weights["W3"]

b1 = weights["b1"]
b2 = weights["b2"]
b3 = weights["b3"]


def quantize_weights(W):

    max_abs = np.max(np.abs(W))

    scale = max_abs / 127 if max_abs != 0 else 1.0

    W_quantized = np.round(W / scale)
    W_quantized = np.clip(W_quantized, -127, 127)

    return W_quantized.astype(np.int8), scale


def quantize_bias(b, weight_scale, input_scale):

    bias_scale = weight_scale * input_scale

    b_quantized = np.round(b / bias_scale)

    return b_quantized.astype(np.int32)


def quantize_input(X):

    return np.clip(np.round(X * 127), 0, 127).astype(np.int8)



W1_q, S_W1 = quantize_weights(W1)
W2_q, S_W2 = quantize_weights(W2)
W3_q, S_W3 = quantize_weights(W3)


S_X = 1.0 / 127

b1_q = quantize_bias(b1, S_W1, S_X) 


# Calibration using training images
print("Loading MNIST...", flush=True)
from dataset import X_train, X_test, y_test

X_cal = X_train[:5000].T

Z1 = W1 @ X_cal + b1
A1 = np.maximum(0, Z1)

Z2 = W2 @ A1 + b2
A2 = np.maximum(0, Z2)

# Activation scales
S_A1 = np.max(A1) / 127
S_A2 = np.max(A2) / 127

print("\nCalibration results")

print(f"Layer 1 maximum activation: {np.max(A1)}")
print(f"Layer 2 maximum activation: {np.max(A2)}")

print(f"Layer 1 activation scale: {S_A1}")
print(f"Layer 2 activation scale: {S_A2}")
# Each bias uses the scale of its own accumulator
b2_q = quantize_bias(b2, S_W2, S_A1)
b3_q = quantize_bias(b3, S_W3, S_A2)

print("\nBias ranges")
for name, bias in [("b1", b1_q), ("b2", b2_q), ("b3", b3_q)]:
    print(f"{name}: {bias.min()} to {bias.max()} ({bias.dtype})")


SHIFT = 24
R1 = (S_X * S_W1) / S_A1
R2 = (S_A1 * S_W2) / S_A2
M1 = int(round(R1 * (1 << SHIFT)))
M2 = int(round(R2 * (1 << SHIFT)))

print("\nRequantization constants")
print(f"Layer 1 real multiplier: {R1}")
print(f"Layer 2 real multiplier: {R2}")
print(f"Layer 1 integer multiplier: {M1}")
print(f"Layer 2 integer multiplier: {M2}")
print(f"Right shift: {SHIFT}")


def requantize(X, multiplier, shift):

    # Widen before multiplying, then round and shift.
    X = X.astype(np.int64) * multiplier
    X = (X + (1 << (shift - 1))) >> shift

    # ReLU and saturation
    return np.clip(X, 0, 127).astype(np.int8)


def forward_int8(X):

    # Widen operands so NumPy accumulates in INT32.
    Z1 = W1_q.astype(np.int32) @ X.astype(np.int32) + b1_q
    A1 = requantize(Z1, M1, SHIFT)

    Z2 = W2_q.astype(np.int32) @ A1.astype(np.int32) + b2_q
    A2 = requantize(Z2, M2, SHIFT)

    # All ten scores share one scale, so argmax works directly.
    return W3_q.astype(np.int32) @ A2.astype(np.int32) + b3_q


def forward_fp32(X):

    A1 = np.maximum(0, W1 @ X + b1)
    A2 = np.maximum(0, W2 @ A1 + b2)
    return W3 @ A2 + b3


if __name__ == "__main__":

    print(f"Testing {len(y_test)} images...", flush=True)
    labels = y_test.astype(int)
    fp_predictions = np.argmax(forward_fp32(X_test.T), axis=0)
    X_test_q = quantize_input(X_test.T)
    predictions = np.argmax(forward_int8(X_test_q), axis=0)

    fp_accuracy = 100 * np.mean(fp_predictions == labels)
    accuracy = 100 * np.mean(predictions == labels)

    print("\nINT8 INFERENCE RESULTS")
    print(f"Total images: {len(labels)}")
    print(f"Correct predictions: {np.sum(predictions == labels)}")
    print(f"FP32 accuracy: {fp_accuracy:.2f}%")
    print(f"INT8 accuracy: {accuracy:.2f}%")
    print(f"Accuracy loss: {fp_accuracy - accuracy:.2f} percentage points")
