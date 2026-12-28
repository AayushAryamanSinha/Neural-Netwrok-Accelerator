import cocotb
import random

from collections import deque
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly


def reference_model(acc, bias, multiplier):

    result = (acc + bias) * multiplier
    result = (result + (1 << 23)) >> 24

    return max(0, min(127, result))


@cocotb.test()
async def test_requantization_array(dut):

    size = len(dut.acc_in)

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.reset.value = 1
    dut.valid_in.value = 0
    dut.multiplier.value = 0

    await RisingEdge(dut.clk)
    await ReadOnly()

    pipeline = deque([None, None, None])

    async def run_cycle(valid):

        await FallingEdge(dut.clk)

        dut.reset.value = 0
        dut.valid_in.value = valid

        multiplier = random.choice([9696, 48812])
        dut.multiplier.value = multiplier

        expected = []

        for i in range(size):

            acc = random.randint(-300000, 300000)
            bias = random.randint(-10000, 10000)

            dut.acc_in[i].value = acc
            dut.bias[i].value = bias

            expected.append(
                reference_model(acc, bias, multiplier)
            )

        pipeline.append(expected if valid else None)

        result = pipeline.popleft()

        await RisingEdge(dut.clk)
        await ReadOnly()

        assert int(dut.valid_out.value) == int(result is not None)

        if result is not None:

            for i in range(size):

                actual = dut.data_out[i].value.to_signed()

                assert actual == result[i], \
                    f"Unit {i}: Expected {result[i]}, got {actual}"


    random.seed(42)

    # Continuous throughput
    for i in range(1000):
        await run_cycle(1)

    dut._log.info("Continuous throughput passed")

    # Random pipeline bubbles
    for i in range(10000):
        await run_cycle(random.randint(0, 1))

    # Flush pipeline
    await run_cycle(0)
    await run_cycle(0)
    await run_cycle(0)

    dut._log.info("ALL REQUANTIZATION ARRAY TESTS PASSED")