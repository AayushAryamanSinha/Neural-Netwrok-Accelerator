import cocotb
import random
from collections import deque
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly


def reference_model(acc, bias, multiplier, shift=24):

    result = (acc + bias) * multiplier

    result = result + (1 << (shift - 1))

    result = result >> shift

    return max(0, min(127, result))


@cocotb.test()
async def test_requantization(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.reset.value = 1
    dut.valid_in.value = 0
    dut.acc_in.value = 0
    dut.bias.value = 0
    dut.multiplier.value = 0

    await RisingEdge(dut.clk)
    await ReadOnly()

    assert dut.valid_out.value == 0
    assert dut.data_out.value.to_signed() == 0

    dut._log.info("Reset test passed")

    pipeline = deque([None, None, None])

    async def run_cycle(acc, bias, multiplier, valid):

        await FallingEdge(dut.clk)

        dut.reset.value = 0
        dut.acc_in.value = acc
        dut.bias.value = bias
        dut.multiplier.value = multiplier
        dut.valid_in.value = valid

        if valid:
            pipeline.append(reference_model(acc, bias, multiplier))
        else:
            pipeline.append(None)

        expected = pipeline.popleft()

        await RisingEdge(dut.clk)
        await ReadOnly()

        assert int(dut.valid_out.value) == int(expected is not None)

        if expected is not None:

            actual = dut.data_out.value.to_signed()

            assert actual == expected, \
                f"Expected {expected}, got {actual}"


    await run_cycle(0, 0, 9696, 1)
    await run_cycle(10000, 0, 9696, 1)
    await run_cycle(-10000, 0, 9696, 1)
    await run_cycle(10000000, 0, 48812, 1)
    await run_cycle(5000, -1000, 9696, 1)
    await run_cycle(1000, 500, 48812, 1)


    await run_cycle(2147483647, 2147483647, 65535, 1)
    await run_cycle(-2147483648, -2147483648, 65535, 1)


    await run_cycle(0, 0, 0, 0)
    await run_cycle(0, 0, 0, 0)
    await run_cycle(0, 0, 0, 0)

    dut._log.info("Directed tests passed")


    random.seed(42)

    for i in range(10000):

        acc = random.randint(-500000, 500000)
        bias = random.randint(-10000, 10000)
        multiplier = random.choice([9696, 48812])
        valid = random.randint(0, 1)

        await run_cycle(acc, bias, multiplier, valid)


    await run_cycle(0, 0, 0, 0)
    await run_cycle(0, 0, 0, 0)
    await run_cycle(0, 0, 0, 0)

    dut._log.info("10,000 randomized cycles passed")
    dut._log.info("ALL REQUANTIZATION TESTS PASSED")