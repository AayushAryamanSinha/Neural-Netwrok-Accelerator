from pathlib import Path
import numpy as np

from quantization import b1_q, b2_q, b3_q


def export_biases(b, file):

    b = b.reshape(-1)

    padding = (-len(b)) % 8

    b = np.pad(b, (0, padding))

    for row in range(0, len(b), 8):

        word = 0

        for i in range(8):

            bias = int(b[row + i])

            word |= (bias & 0xFFFFFFFF) << (32 * i)

        file.write(f"{word:064X}\n")


output_dir = Path(__file__).resolve().parent.parent / "Hardware" / "memory"

with open(output_dir / "bias.mem", "w") as file:

    export_biases(b1_q, file)
    export_biases(b2_q, file)
    export_biases(b3_q, file)

print("Bias export complete")
print("Total memory words: 26")