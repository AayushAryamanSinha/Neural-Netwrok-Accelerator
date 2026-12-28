import cocotb
import random

from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly


@cocotb.test()
async def test_activation_memory(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    random.seed(42)

    depth = 784

    # Python copy of what the memory should contain
    expected = [random.getrandbits(64) for i in range(depth)]

    dut.write_enable.value = 0
    dut.write_addr.value = 0
    dut.write_data.value = 0
    dut.read_enable.value = 0
    dut.read_addr.value = 0

    async def write_line(addr, data):

        await FallingEdge(dut.clk)

        dut.write_enable.value = 1
        dut.write_addr.value = addr
        dut.write_data.value = data

        await FallingEdge(dut.clk)

        dut.write_enable.value = 0

    async def read_line(addr):

        await FallingEdge(dut.clk)

        dut.read_enable.value = 1
        dut.read_addr.value = addr

        await RisingEdge(dut.clk)
        await ReadOnly()

        return int(dut.read_data.value)


    # Check 1: write every line, then read every line back
    for addr in range(depth):

        await write_line(addr, expected[addr])

    for addr in range(depth):

        actual = await read_line(addr)

        assert actual == expected[addr], \
            f"Address {addr}: Expected {expected[addr]:016X}, got {actual:016X}"

    dut._log.info("Write and read back passed")


    # Check 2: nothing is stored when write_enable is off
    await FallingEdge(dut.clk)

    dut.write_enable.value = 0
    dut.write_addr.value = 5
    dut.write_data.value = expected[5] ^ 0xFF

    await RisingEdge(dut.clk)

    assert await read_line(5) == expected[5]

    dut._log.info("Write disabled passed")


    # Check 3: output holds when read_enable is off
    previous = await read_line(10)

    await FallingEdge(dut.clk)

    dut.read_enable.value = 0
    dut.read_addr.value = 20

    await RisingEdge(dut.clk)
    await ReadOnly()

    assert int(dut.read_data.value) == previous

    dut._log.info("Read disabled passed")


    # Check 4: write one line while reading a different one
    new_data = random.getrandbits(64)

    await FallingEdge(dut.clk)

    dut.write_enable.value = 1
    dut.write_addr.value = 100
    dut.write_data.value = new_data

    dut.read_enable.value = 1
    dut.read_addr.value = 200

    await RisingEdge(dut.clk)
    await ReadOnly()

    assert int(dut.read_data.value) == expected[200]

    await FallingEdge(dut.clk)

    dut.write_enable.value = 0

    assert await read_line(100) == new_data

    dut._log.info("Read and write together passed")
    dut._log.info("ALL ACTIVATION MEMORY TESTS PASSED") 