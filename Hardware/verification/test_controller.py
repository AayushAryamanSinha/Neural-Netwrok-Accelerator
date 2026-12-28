import cocotb

from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly


# (inputs, rounds) for each layer
LAYERS = [(784, 16), (128, 8), (64, 2)]


def expected_ticks():

    ticks = []

    weight = 0
    bias = 0

    for layer, (lines, rounds) in enumerate(LAYERS):

        for rnd in range(rounds):

            def tick(name, **on):

                signals = dict(enable=0, clear_acc=0, read_enable=0, feeding=0,
                               send_valid=0, score_valid=0, done=0)
                signals.update(on)
                signals["layer"] = layer

                ticks.append((f"layer {layer} round {rnd} {name}", signals))

            tick("CLEAR", enable=1, clear_acc=1, read_enable=1,
                 read_line=0, weight_line=weight, bias_line=bias)
            weight += 1

            for line in range(lines - 1):

                tick(f"FEED {line}", enable=1, feeding=1, read_enable=1,
                     read_line=line + 1, weight_line=weight, bias_line=bias)
                weight += 1

            tick(f"FEED {lines - 1}", enable=1, feeding=1, bias_line=bias)

            for i in range(14):

                tick(f"DRAIN {i}", enable=1, bias_line=bias)

            for row in range(8):

                if layer < 2:

                    tick(f"SEND {row}", send_valid=1, send_row=row, bias_line=bias)

                elif 8 * rnd + row < 10:

                    tick(f"SEND {row}", score_valid=1, send_row=row,
                         score_index=8 * rnd + row, bias_line=bias)

                else:

                    tick(f"SEND {row}")

            for i in range(4):

                tick(f"SAVE {i}")

            tick("NEXT")

            bias += 1

    tick("DONE", done=1)

    assert weight == 13696
    assert bias == 26

    return ticks


@cocotb.test()
async def test_controller(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.reset.value = 1
    dut.start.value = 0
    dut.result_valid.value = 0

    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)

    dut.reset.value = 0

    ticks = expected_ticks()

    expected_writes = [(0, line) for line in range(128)]
    expected_writes += [(1, line) for line in range(64)]


    async def check_idle():

        await ReadOnly()

        for name in ["enable", "clear_acc", "read_enable", "feeding", "send_valid",
                     "score_valid", "write_enable", "done"]:

            assert int(getattr(dut, name).value) == 0, f"IDLE: {name} should be off"

        await FallingEdge(dut.clk)


    for i in range(5):

        await check_idle()


    for run in range(2):

        writes = []

        # Results come out of requantization 4 ticks after they go in
        pipeline = [0, 0, 0, 0]

        dut.start.value = 1

        await FallingEdge(dut.clk)

        dut.start.value = 0

        for name, signals in ticks:

            dut.result_valid.value = pipeline[0]

            await ReadOnly()

            for signal, value in signals.items():

                actual = int(getattr(dut, signal).value)

                assert actual == value, \
                    f"Run {run + 1}, {name}: Expected {signal} = {value}, got {actual}"

            if int(dut.write_enable.value):

                writes.append((int(dut.layer.value), int(dut.write_line.value)))

            pipeline = pipeline[1:] + [int(dut.send_valid.value)]

            await FallingEdge(dut.clk)

        assert writes == expected_writes, "Results were saved to the wrong lines"

        await check_idle()

        dut._log.info(f"Run {run + 1} passed: {len(ticks)} ticks, {len(writes)} lines saved")


    # Reset in the middle of a run should stop everything
    dut.start.value = 1

    await FallingEdge(dut.clk)

    dut.start.value = 0

    for i in range(1000):

        await FallingEdge(dut.clk)

    dut.reset.value = 1

    await FallingEdge(dut.clk)

    dut.reset.value = 0

    await check_idle()

    dut._log.info("Reset passed")
    dut._log.info("ALL CONTROLLER TESTS PASSED")