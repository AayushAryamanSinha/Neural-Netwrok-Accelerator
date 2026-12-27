from pathlib import Path
import numpy as np 

from quantization import W1_q, W2_q, W3_q 

def export_weights(W, file): 

    rows, cols = W.shape 

    padding =  (-rows) % 8 

    W = np.pad(W, ((0, padding), (0,0))) 

    for row in range(0, W.shape[0], 8): 
        
        for col in range(cols): 

            word = 0  

            for i in range(8):

                weight = int(W[row + i, col])

                word |= (weight & 0xFF) << (8 * i)

            file.write(f"{word:016X}\n")


output_dir = Path(__file__).resolve().parent.parent / "Hardware" / "memory"
output_dir.mkdir(parents=True, exist_ok=True)

with open(output_dir / "weights.mem", "w") as file:

    export_weights(W1_q, file)
    export_weights(W2_q, file)
    export_weights(W3_q, file)

print("Weight export complete")
print("Total memory words: 13696")   
