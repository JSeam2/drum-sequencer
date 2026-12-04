![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# 8 Step Drum Sequencer on Tiny Tapeout

1. Set Rhythm on 8 switches
2. Supply a tempo clock
3. Send trigger pulse on each selected beat

## Pinout

| Signal | Pins | Function |
| --- | --- | --- |
| Step switches | `ui_in[7:0]` | 8 switches to enable/disable a drum hit on each step |
| Drum trigger | `uo_out[0]` | Digital trigger pulse output (`1` = hit, `0` = rest) |
| Step index | `uo_out[3:1]` | 3-bit binary index of the current step (`0`–`7`) |
| Step indicators | `uio_out[7:0]` | One-hot indicator output (1 active pin per step) |
| Tempo clock | `clk` | Clock input (2 rising edges per step; 8 Hz = eighth notes at 120 BPM) |
| Reset | `rst_n` | Active-low reset |

## Electronic Parts Required to Test the Sequencer

### Core Board & Power
- **Tiny Tapeout Demo Board** (with the ASIC or an FPGA board running the design) and a **USB-C cable** for power.
  - The Tiny Tapeout Demo Board already includes an **8-position DIP switch** wired to `ui_in[7:0]`, a **reset button** (`rst_n`), and an **RP2040 microcontroller** that can generate the slow tempo clock on `clk`.

### Step & Trigger Indicators (Visual Testing)
- **8× LEDs** + **8× current-limiting resistors (470 Ω – 1 kΩ)** — wired to `uio_out[7:0]` (or an **8-LED PMOD**) to show the active step moving across the 8 beats.
- **1× LED** + **1× current-limiting resistor (470 Ω – 1 kΩ)** — wired to `uo_out[0]` to see the drum trigger pulse fire on selected beats.
  - *(Optional)* **3× additional LEDs + resistors** on `uo_out[3:1]` to display the 3-bit binary step index.

### Making Sound (Trigger-to-Audio Output)
Because `uo_out[0]` outputs a low-current **3.3 V digital trigger pulse** (not an audio waveform), you need one of the following to hear the rhythm:
- **Simple beep/click test**: A **3.3 V active piezo buzzer** driven via a small **NPN transistor (e.g., 2N3904 / 2N2222 / BC547)** or **N-channel MOSFET (e.g., 2N7000)** with a **1 kΩ – 10 kΩ base/gate resistor** (do not connect a buzzer or speaker directly to the ASIC pin).
- **Actual drum sound**: An external **analog drum synth circuit** (e.g., twin-T kick/snare), a **Eurorack / hardware drum module** (using a **level shifter / transistor buffer** if it expects 5 V–10 V triggers), or a **microcontroller** (e.g., Arduino / Raspberry Pi Pico) reading `uo_out[0]` to trigger a drum sample.

### Optional External Controls & Test Gear
- **External Tempo Clock** *(only if not using the TT Demo Board's RP2040 clock)*: A **555 timer IC** in astable mode (plus a **100 kΩ potentiometer**, resistors, and timing capacitor) or an external microcontroller outputting a 3.3 V square wave around 4–16 Hz.
- **External Step Switches** *(optional, for easier live toggling than the onboard DIP switch)*: **8× SPST/SPDT toggle switches** + **8× 10 kΩ pull-down resistors** wired to `ui_in[7:0]`.
- **Prototyping supplies**: **Solderless breadboard** and **jumper wires** (male-to-female / male-to-male for the PMOD headers).
- **Debugging *(optional)***: **USB logic analyzer** or **oscilloscope** to inspect the timing relationship between `clk`, `uo_out[0]`, `uo_out[3:1]`, and `uio_out[7:0]`.

> **Electrical note:** Tiny Tapeout I/O pins are 3.3 V CMOS with limited drive current (a few mA per pin). Always use current-limiting resistors on LEDs and a transistor/buffer stage before driving buzzers, speakers, or 5 V+ synth gear.

# Tiny Tapeout Verilog Project Template

- [Read the documentation for project](docs/info.md)

## What is Tiny Tapeout?

Tiny Tapeout is an educational project that aims to make it easier and cheaper than ever to get your digital and analog designs manufactured on a real chip.

To learn more and get started, visit https://tinytapeout.com.

## Set up your Verilog project

1. Add your Verilog files to the `src` folder.
2. Edit the [info.yaml](info.yaml) and update information about your project, paying special attention to the `source_files` and `top_module` properties. If you are upgrading an existing Tiny Tapeout project, check out our [online info.yaml migration tool](https://tinytapeout.github.io/tt-yaml-upgrade-tool/).
3. Edit [docs/info.md](docs/info.md) and add a description of your project.
4. Adapt the testbench to your design. See [test/README.md](test/README.md) for more information.

The GitHub action will automatically build the ASIC files using [LibreLane](https://www.zerotoasiccourse.com/terminology/librelane/).

## Enable GitHub actions to build the results page

- [Enabling GitHub Pages](https://tinytapeout.com/faq/#my-github-action-is-failing-on-the-pages-part)

## Resources

- [FAQ](https://tinytapeout.com/faq/)
- [Digital design lessons](https://tinytapeout.com/digital_design/)
- [Learn how semiconductors work](https://tinytapeout.com/siliwiz/)
- [Join the community](https://tinytapeout.com/discord)
- [Build your design locally](https://www.tinytapeout.com/guides/local-hardening/)

## What next?

- [Submit your design to the next shuttle](https://app.tinytapeout.com/).
- Edit [this README](README.md) and explain your design, how it works, and how to test it.
- Share your project on your social network of choice:
  - LinkedIn [#tinytapeout](https://www.linkedin.com/search/results/content/?keywords=%23tinytapeout) [@TinyTapeout](https://www.linkedin.com/company/100708654/)
  - Mastodon [#tinytapeout](https://chaos.social/tags/tinytapeout) [@matthewvenn](https://chaos.social/@matthewvenn)
  - X (formerly Twitter) [#tinytapeout](https://twitter.com/hashtag/tinytapeout) [@tinytapeout](https://twitter.com/tinytapeout)
  - Bluesky [@tinytapeout.com](https://bsky.app/profile/tinytapeout.com)
