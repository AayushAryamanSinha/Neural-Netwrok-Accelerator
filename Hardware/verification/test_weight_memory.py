import cocotb
import random

from pathlib import Path
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly


@cocotb.test()
async def test_weight_memory(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Load expected memory contents
    path = Path(__file__).resolve().parent.parent / "memory" / "weights.mem"

    with open(path, "r") as file:

        expected = [int(line.strip(), 16) for line in file]

    assert len(expected) == 13696

    dut.enable.value = 0
    dut.addr.value = 0

    async def read_address(addr):

        await FallingEdge(dut.clk)

        dut.enable.value = 1
        dut.addr.value = addr

        await RisingEdge(dut.clk)
        await ReadOnly()

        actual = int(dut.data_out.value)

        assert actual == expected[addr], \
            f"Address {addr}: Expected {expected[addr]:016X}, got {actual:016X}"


    # Verify every memory address
    for addr in range(len(expected)):

        await read_address(addr)

    dut._log.info("All 13,696 memory addresses verified")


    # Random access verification
    random.seed(42)

    for i in range(1000):

        await read_address(random.randint(0, len(expected) - 1))

    dut._log.info("Random access test passed")


    # Verify disabled memory holds its output
    previous = int(dut.data_out.value)

    await FallingEdge(dut.clk)

    dut.enable.value = 0
    dut.addr.value = 100

    await RisingEdge(dut.clk)
    await ReadOnly()

    assert int(dut.data_out.value) == previous

    dut._log.info("Enable disabled test passed")
    dut._log.info("ALL WEIGHT MEMORY TESTS PASSED")