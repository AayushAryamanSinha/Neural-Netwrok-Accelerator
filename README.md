# Neural Network Accelerator

A neural network I trained from scratch in NumPy, and the hardware I designed to run it.

It reads handwritten digits (MNIST). The hardware is an 8x8 systolic array written in SystemVerilog, targeting the Artix-7 on a Basys 3. It takes 8 images at a time and gives back 10 scores for each one.

I haven't run it on a physical board yet. Everything below is from simulation and Vivado.

## Results

| | |
|---|---|
| Accuracy in RTL simulation | 97.92% (9,792 / 10,000) |
| Clock | meets 100 MHz after place and route, 0.808 ns slack |
| Time per batch of 8 | 14,425 cycles, about 0.144 ms |
| DSPs | 80 / 90 |
| Block RAM | 38 / 50 |
| LUTs | 1,604 / 20,800 |

Every score from the hardware matches the INT8 Python model exactly, across all 10,000 test images.

It isn't faster than my CPU. The chip works out to about 18 us per image, and NumPy takes 14. The point was to learn how to build one of these.

## How it works

The network is 784 -> 128 -> 64 -> 10 with ReLU in between. Weights and activations are 8-bit and the accumulators are 32-bit.

The array only has 8 rows, so it does 8 neurons at a time. Layer 1 takes 16 passes, layer 2 takes 8 and layer 3 takes 2. For each pass the controller:

1. clears the array
2. streams in one weight line and one pixel line per cycle
3. waits 14 cycles for the last values to reach the far corner
4. sends the 8 rows out to get their bias added and scaled back down to 8 bits
5. saves the results as the input to the next layer

The last layer skips the scaling, and the highest score is the answer.

My first version missed timing by 2.1 ns because it read the bias, added it and multiplied all in one cycle. Putting a register between the add and the multiply fixed it and cost 26 extra cycles per batch.

## Running it

Python model:

```
pip install -r requirements.txt
cd Software
python quantization.py
```

The first run downloads MNIST.

Hardware tests need Verilator 5.036+ and cocotb 2.1. I run them in WSL:

```
cd Hardware/verification
make DUT=tpu
```

That runs 16 real digits through the full design and checks every score. Set `BATCHES = 1250` in `test_tpu.py` to run all 10,000, and turn off tracing in the Makefile first or the waveform file gets huge.

Each module has its own test too, like `make DUT=controller` or `make DUT=matrix_multiplier SIZE=8`.

## Layout

```
Software/               training, quantization, weight and bias export
Hardware/rtl/           SystemVerilog
Hardware/memory/        exported weights and biases
Hardware/verification/  cocotb tests
Hardware/constraints/   clock constraint
```

## Next

UART, and a small drawing window so you can draw a digit and have the hardware guess it.