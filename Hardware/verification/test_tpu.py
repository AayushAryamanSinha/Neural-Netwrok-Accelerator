import sys
import cocotb

from pathlib import Path
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly

sys.path.append(str(Path(__file__).resolve().parent.parent.parent / "Software"))

from quantization import quantize_input, forward_int8
from dataset import X_test, y_test



BATCHES = 2


@cocotb.test()
async def test_tpu(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.reset.value = 1
    dut.start.value = 0
    dut.load_enable.value = 0
    dut.load_line.value = 0
    dut.load_data.value = 0

    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)

    dut.reset.value = 0

    correct = 0

    for batch in range(BATCHES):

        first = 8 * batch

        # 784 pixels down, 8 pictures across
        pictures = quantize_input(X_test[first:first + 8].T)
        labels = [int(label) for label in y_test[first:first + 8]]

        # What Python says the scores should be
        expected = forward_int8(pictures)


        # Load one line per tick
        for line in range(784):

            word = 0

            for i in range(8):

                word |= int(pictures[line, i]) << (8 * i)

            dut.load_enable.value = 1
            dut.load_line.value = line
            dut.load_data.value = word

            await FallingEdge(dut.clk)

        dut.load_enable.value = 0


        
        dut.start.value = 1

        await FallingEdge(dut.clk)

        dut.start.value = 0


        
        scores = {}
        ticks = 0

        while True:

            await ReadOnly()

            if int(dut.score_valid.value) == 1:

                digit = int(dut.score_index.value)

                scores[digit] = [dut.scores[i].value.to_signed() for i in range(8)]

            if int(dut.done.value) == 1:

                break

            ticks += 1

            assert ticks < 20000, "Chip never finished"

            await FallingEdge(dut.clk)

        await FallingEdge(dut.clk)


        
        assert len(scores) == 10, f"Expected 10 scores, got {len(scores)}"

        for digit in range(10):

            for i in range(8):

                assert scores[digit][i] == int(expected[digit, i]), \
                    f"Batch {batch}, picture {i}, digit {digit}: " \
                    f"Expected {expected[digit, i]}, got {scores[digit][i]}"


       
        answers = []

        for i in range(8):

            picture_scores = [scores[digit][i] for digit in range(10)]

            answers.append(picture_scores.index(max(picture_scores)))

        for i in range(8):

            if answers[i] == labels[i]:

                correct += 1

        dut._log.info(f"Batch {batch}: chip says {answers}, real digits {labels}")


    dut._log.info(f"All scores match Python. {correct} out of {8 * BATCHES} digits correct")
    dut._log.info("ALL TPU TESTS PASSED")