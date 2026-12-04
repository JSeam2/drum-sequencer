/*
 * Copyright (c) 2026 Jseam
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

module tt_um_jseam_drum_sequencer (
    input  wire [7:0] ui_in,    // Switches for 8 step sequencer
    output wire [7:0] uo_out,   // Bit 0: trigger, Bit 1 to 3 is the step index
    input  wire [7:0] uio_in,   // unused
    output wire [7:0] uio_out,  // 1 indicator per step
    output wire [7:0] uio_oe,   // IOs: Enable path (all outputs for step indicators)
    input  wire       ena,      // unused
    input  wire       clk,      // 2 rising edge per step, 8 Hz for eighth notes at 120 BPM.
    input  wire       rst_n     // reset_n - low to reset
);

  // registers for drum trigger
  reg [2:0] step_index;
  reg       gap_next;
  reg       started;
  reg       drum_trigger;

  wire [2:0] next_step = started ? (step_index + 3'd1) : 3'd0;

  // sequencer logic
  always @(posedge clk) begin
    if (!rst_n) begin
      // case 1: start
      step_index   <= 3'd0;
      gap_next     <= 1'b0;
      started      <= 1'b0;
      drum_trigger <= 1'b0;
    end
    else if (gap_next) begin
      // case 2: end hit, keep step_index on current step during gap
      drum_trigger <= 1'b0;
      gap_next     <= 1'b0;
    end
    else begin
      // case 3: advance step and sample the switch together. Hold until next edge
      step_index   <= next_step;
      drum_trigger <= ui_in[next_step];
      gap_next     <= 1'b1;
      started      <= 1'b1;
    end
  end

  // All output pins must be assigned. If not used, assign to 0.
  assign uo_out  = {4'b0000, step_index, drum_trigger};
  assign uio_out = 8'b00000001 << step_index;
  assign uio_oe  = 8'hFF;

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, uio_in, 1'b0};

endmodule
