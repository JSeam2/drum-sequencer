# SPDX-FileCopyrightText: © 2026 Jseam
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge, Timer


def decode_outputs(dut):
    """Read and decode the sequencer output pins."""
    uo = int(dut.uo_out.value)
    trigger = uo & 0x1
    step_index = (uo >> 1) & 0x7
    upper = (uo >> 4) & 0xF
    uio_out = int(dut.uio_out.value)
    uio_oe = int(dut.uio_oe.value)
    return trigger, step_index, upper, uio_out, uio_oe


async def start_clock(dut):
    """Start a 100 kHz test clock (RTL has no internal timing dependencies)."""
    clock = Clock(dut.clk, 10, unit="us")
    cocotb.start_soon(clock.start())


async def step_cycle(dut):
    """Advance one full clock cycle, sampling safely on the falling edge."""
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)


async def reset_dut(dut, ui_in=0):
    """Apply active-low reset and settle on a falling clock edge."""
    dut.ena.value = 1
    dut.ui_in.value = ui_in
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    await FallingEdge(dut.clk)


@cocotb.test()
async def test_reset_and_static_outputs(dut):
    """Verify reset state, output enable mask, and that outputs stay idle while reset is held."""
    await start_clock(dut)
    await reset_dut(dut, ui_in=0xFF)

    for cycle in range(4):
        trigger, step_index, upper, uio_out, uio_oe = decode_outputs(dut)
        assert uio_oe == 0xFF, f"Cycle {cycle}: expected uio_oe=0xFF, got {uio_oe:#04x}"
        assert upper == 0, f"Cycle {cycle}: expected uo_out[7:4]=0, got {upper:#x}"
        assert trigger == 0, f"Cycle {cycle}: drum_trigger must stay 0 during reset"
        assert step_index == 0, f"Cycle {cycle}: expected step_index=0 during reset, got {step_index}"
        assert uio_out == 0x01, f"Cycle {cycle}: expected uio_out=0x01 during reset, got {uio_out:#04x}"
        await step_cycle(dut)


@cocotb.test()
async def test_pattern_triggers_and_wraparound(dut):
    """Verify hit/gap alternation, switch sampling, one-hot LEDs, and 8-step wrap-around."""
    await start_clock(dut)

    patterns = [
        0b1010_0101,  # alternating / syncopated beats
        0b0000_0000,  # all rests
        0b1111_1111,  # all hits (verifies gap drops low between consecutive hits)
        0b1000_0001,  # boundary steps 0 and 7
    ]

    for pattern in patterns:
        dut._log.info(f"Testing pattern {pattern:08b}")
        await reset_dut(dut, ui_in=pattern)
        dut.rst_n.value = 1

        # Run 2 full 8-step bars (16 steps) to verify wrap-around from step 7 -> 0
        for beat in range(16):
            step = beat % 8
            expected_trigger = (pattern >> step) & 1

            # Hit cycle
            await step_cycle(dut)
            trigger, step_index, upper, uio_out, uio_oe = decode_outputs(dut)
            assert uio_oe == 0xFF
            assert upper == 0, f"uo_out[7:4] must remain 0, got {upper:#x}"
            assert step_index == step, f"Beat {beat}: expected step_index={step}, got {step_index}"
            assert uio_out == (1 << step), (
                f"Beat {beat}: expected one-hot uio_out={1 << step:#04x}, got {uio_out:#04x}"
            )
            assert trigger == expected_trigger, (
                f"Pattern {pattern:08b} beat {beat} (step {step}): "
                f"expected trigger={expected_trigger}, got {trigger}"
            )

            # Gap cycle
            await step_cycle(dut)
            trigger, step_index, upper, uio_out, uio_oe = decode_outputs(dut)
            assert uio_oe == 0xFF
            assert upper == 0, f"uo_out[7:4] must remain 0 on gap, got {upper:#x}"
            assert trigger == 0, f"Pattern {pattern:08b} beat {beat}: trigger must drop to 0 on gap cycle"
            assert uio_out == (1 << step_index), (
                f"Gap after beat {beat}: uio_out ({uio_out:#04x}) does not match step_index ({step_index})"
            )


@cocotb.test()
async def test_live_switch_changes(dut):
    """Verify live changes to ui_in affect upcoming steps without combinational glitches."""
    await start_clock(dut)
    await reset_dut(dut, ui_in=0x00)
    dut.rst_n.value = 1

    # Steps 0..3 with all switches off
    for step in range(4):
        await step_cycle(dut)  # hit
        trigger, step_index, _, _, _ = decode_outputs(dut)
        assert step_index == step
        assert trigger == 0
        await step_cycle(dut)  # gap

    # Flip switches 4..7 ON live before step 4 fires
    dut.ui_in.value = 0b1111_0000
    for step in range(4, 8):
        await step_cycle(dut)  # hit
        trigger, step_index, _, _, _ = decode_outputs(dut)
        assert step_index == step
        assert trigger == 1, f"Step {step} should trigger after enabling ui_in[{step}] live"

        # Flip ui_in off mid-cycle and confirm drum_trigger is registered (no combinational glitch)
        if step == 4:
            dut.ui_in.value = 0b1110_0000
            await Timer(1, unit="ns")
            trigger_after_flip, _, _, _, _ = decode_outputs(dut)
            assert trigger_after_flip == 1, "drum_trigger glitched combinationally when ui_in changed"

        await step_cycle(dut)  # gap
        trigger, _, _, _, _ = decode_outputs(dut)
        assert trigger == 0


@cocotb.test()
async def test_mid_sequence_reset(dut):
    """Verify asserting rst_n mid-bar resets step_index, drum_trigger, and gap_next cleanly."""
    await start_clock(dut)
    await reset_dut(dut, ui_in=0xFF)
    dut.rst_n.value = 1

    # Advance to step 3's hit cycle (while drum_trigger == 1 and gap_next == 1)
    for _ in range(3):
        await step_cycle(dut)  # hit
        await step_cycle(dut)  # gap
    await step_cycle(dut)  # step 3 hit
    trigger, step_index, _, _, _ = decode_outputs(dut)
    assert step_index == 3 and trigger == 1

    # Assert reset mid-hit
    dut.rst_n.value = 0
    await step_cycle(dut)
    trigger, step_index, _, uio_out, _ = decode_outputs(dut)
    assert step_index == 0, f"Expected step_index=0 after reset, got {step_index}"
    assert trigger == 0, f"Expected drum_trigger=0 after reset, got {trigger}"
    assert uio_out == 0x01, f"Expected uio_out=0x01 after reset, got {uio_out:#04x}"

    # Release reset and verify step 0 fires immediately on the first rising edge (gap_next was cleared)
    dut.ui_in.value = 0b0000_0001
    dut.rst_n.value = 1
    await step_cycle(dut)
    trigger, step_index, _, uio_out, _ = decode_outputs(dut)
    assert step_index == 0, f"Expected step_index=0 on first beat after reset, got {step_index}"
    assert trigger == 1, "Expected step 0 to fire immediately after reset (gap_next should be 0)"
    assert uio_out == 0x01


@cocotb.test()
async def test_step_indicator_phase_alignment(dut):
    """Check that step_index and uio_out stay on step N during step N's gap (not half a beat early).

    NOTE: This test exposes the phase-alignment flaw in the initial project.v where
    step_index increments during the gap cycle instead of when the next beat fires.
    """
    await start_clock(dut)
    await reset_dut(dut, ui_in=0xFF)
    dut.rst_n.value = 1

    for step in range(8):
        # Hit cycle: step N active, trigger high
        await step_cycle(dut)
        trigger, step_index, _, uio_out, _ = decode_outputs(dut)
        assert step_index == step and trigger == 1 and uio_out == (1 << step)

        # Gap cycle: trigger drops low, step indicator should STILL show step N until next beat
        await step_cycle(dut)
        trigger, step_index, _, uio_out, _ = decode_outputs(dut)
        assert trigger == 0
        assert step_index == step, (
            f"Phase flaw: step_index jumped to {step_index} during step {step}'s gap cycle "
            f"(half a beat before step {step_index} fires)"
        )
        assert uio_out == (1 << step), (
            f"Phase flaw: uio_out jumped to {uio_out:#04x} during step {step}'s gap cycle"
        )
