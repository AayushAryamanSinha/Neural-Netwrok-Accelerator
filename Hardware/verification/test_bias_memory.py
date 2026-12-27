import cocotb

from pathlib import Path
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly


@cocotb.test()
async def test_bias_memory(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Load expected memory contents
    path = Path(__file__).resolve().parent.parent / "memory" / "bias.mem"

    with open(path, "r") as file:

        expected = [int(line.strip(), 16) for line in file]

    assert len(expected) == 26

    dut.enable.value = 0
    dut.addr.value = 0

    async def read_address(addr):

        await FallingEdge(dut.clk)

        dut.enable.value = 1
        dut.addr.value = addr

        await RisingEdge(dut.clk)
        await ReadOnly()

        return int(dut.data_out.value)

    def get_bias(word, row):

        # Pull out one 32-bit slot and convert it to a signed number
        value = (word >> (32 * row)) & 0xFFFFFFFF

        return value - (1 << 32) if value >= (1 << 31) else value


    # Verify every memory address
    for addr in range(26):

        actual = await read_address(addr)

        assert actual == expected[addr], \
            f"Address {addr}: Expected {expected[addr]:064X}, got {actual:064X}"

    dut._log.info("All 26 memory addresses verified")


    # Verify known biases land in the correct rows
    word = await read_address(0)
    biases = [get_bias(word, row) for row in range(8)]

    assert biases == [-354, -1099, 5146, 4466, 1126, 4113, 3503, 1299], biases

    word = await read_address(25)
    biases = [get_bias(word, row) for row in range(8)]

    assert biases == [19, 4, 0, 0, 0, 0, 0, 0], biases

    dut._log.info("Known biases and zero padding verified")


    # Verify disabled memory holds its output
    previous = int(dut.data_out.value)

    await FallingEdge(dut.clk)

    dut.enable.value = 0
    dut.addr.value = 3

    await RisingEdge(dut.clk)
    await ReadOnly()

    assert int(dut.data_out.value) == previous

    dut._log.info("Enable disabled test passed")
    dut._log.info("ALL BIAS MEMORY TESTS PASSED")
