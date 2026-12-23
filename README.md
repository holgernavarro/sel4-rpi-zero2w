<p align="center">
  <img src="docs/img/banner.jpg" alt="seL4 on the Raspberry Pi Zero 2 W">
</p>

<p align="center">
  <a href="https://sel4.systems"><img alt="seL4: microkernel" src="https://img.shields.io/badge/seL4-microkernel-2ea44f"></a>
  <img alt="board: Raspberry Pi Zero 2 W" src="https://img.shields.io/badge/board-Raspberry_Pi_Zero_2_W-c51a4a?logo=raspberrypi&logoColor=white">
  <a href="results/sel4test"><img alt="sel4test: 193 passed" src="https://img.shields.io/badge/sel4test-193_passed-4c1"></a>
  <img alt="cores: 4 x Cortex-A53" src="https://img.shields.io/badge/cores-4_x_Cortex--A53-0091bd?logo=arm&logoColor=white">
  <img alt="SMP: supported" src="https://img.shields.io/badge/SMP-supported-8250df">
  <img alt="MCS: supported" src="https://img.shields.io/badge/MCS-supported-8250df">
  <img alt="arch: AArch64" src="https://img.shields.io/badge/arch-AArch64-1f6feb">
  <a href="LICENSES"><img alt="license: GPL-2.0 + BSD-2-Clause" src="https://img.shields.io/badge/license-GPL--2.0_%2B_BSD--2--Clause-dfb317"></a>
  <img alt="status: experimental" src="https://img.shields.io/badge/status-experimental-e36209">
</p>

<p align="center">
  <b>The seL4 microkernel, running on all four cores of a Raspberry Pi Zero 2 W.</b>
</p>

<p align="center">
  <a href="#install-it-on-your-board">Install</a> ·
  <a href="docs/PORT.md">How it works</a> ·
  <a href="docs/HARDWARE.md">Hardware setup</a> ·
  <a href="results">Results</a>
</p>

## Highlights

- **Its own board target.** seL4 had none for this board. Build with `PLATFORM=rpizero2w`.
- **Four cores.** SMP with inter-core interrupts through the hardware mailboxes.
- **Real-time scheduling.** Works with seL4's MCS configuration, on one core or four.
- **Tested on real hardware.** sel4test passes in all four configurations, and the [serial logs](results/sel4test) are included.
- **Reproducible.** Pinned sources, a Docker build, and scripts that load and check each image.

| sel4test | One core | Four cores |
|---|:---:|:---:|
| **Standard** | ✅ 138 passed | ✅ 145 passed |
| **MCS** | ✅ 184 passed | ✅ 193 passed |

> [!NOTE]
> Experimental and unofficial. The seL4 proofs do not cover this port.

## Install it on your board

Follow these steps in order. At the end, your Zero 2 W runs the full seL4 test suite. Tested on a Mac with Apple silicon. The scripts are written for macOS and Linux; Windows needs WSL 2, which has not been tested.

### 1. What you need

- Raspberry Pi Zero 2 W with a header, and its power supply
- microSD card and a card reader
- **3.3 V** USB serial adapter. A 5 V adapter can damage the board.
- Docker, Python 3.9 or later, `git`, `curl` and `patch`

### 2. Download everything

```sh
git clone https://github.com/holgernavarro/sel4-rpi-zero2w.git
cd sel4-rpi-zero2w
docker pull trustworthysystems/sel4
python3 scripts/fetch.py
```

### 3. Prepare the microSD card

```sh
scripts/sdcard.sh
```

This builds U-Boot and downloads the Raspberry Pi firmware. Format the card as **FAT32** with an MBR partition table, which erases it, and copy everything inside `work/sdcard` to it. You only do this once.

### 4. Connect the serial cable

| USB adapter | Zero 2 W |
|---|---|
| GND | Pin 6 |
| RX | Pin 8 (GPIO 14) |
| TX | Pin 10 (GPIO 15) |

Put the card in the board, but leave the board off.

### 5. Build seL4

```sh
scripts/build.sh zero rpizero2w 1 ON ON all smp-mcs
```

It prints `OK smp-mcs` when it finishes.

### 6. Run it

Find your adapter with `ls /dev/cu.usb*` on macOS or `ls /dev/ttyUSB*` on Linux, and use that name here:

```sh
SERIAL_PORT=/dev/ttyUSB0 python3 scripts/run_pi.py smp-mcs
```

When it says `Power-cycle the board now.`, turn the board on. The script sends seL4 over the cable, which takes about two and a half minutes, and starts it.

### 7. Check that every test passed

The last line should be:

```text
RESULT smp-mcs Test suite passed. 193 tests passed. 9 tests disabled.
```

That is seL4 running on all four cores of your board. The full log is in `work/out/smp-mcs/`. You can compare it with [mine](results/sel4test/smp-mcs.txt).

<details>
<summary>Run the other three configurations</summary>

| Configuration | Build | Run, with `SERIAL_PORT` as in step 6 | Expected |
|---|---|---|---|
| One core | `scripts/build.sh zero rpizero2w 1 OFF OFF all mono` | `python3 scripts/run_pi.py mono` | 138 passed |
| One core, MCS | `scripts/build.sh zero rpizero2w 1 ON OFF all mcs` | `python3 scripts/run_pi.py mcs` | 184 passed |
| Four cores | `scripts/build.sh zero rpizero2w 1 OFF ON all smp` | `python3 scripts/run_pi.py smp` | 145 passed |

</details>

<details>
<summary>If something goes wrong</summary>

| Problem | Try this |
|---|---|
| Nothing happens after you turn the board on | Swap RX and TX, and check GND. Check that the files are at the top level of the card. |
| `unexpected board` | The card has a different U-Boot. Repeat step 3. |
| `retry` messages while loading | Normal. The script sends that part again. |
| The port is busy or missing | Close other serial programs. On Linux, your user may need the `dialout` group. |

</details>

## Performance

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/scaling-dark.svg">
    <img src="docs/img/scaling-light.svg" alt="IPC throughput relative to one core: 1.96x with two cores, 2.93x with three, 3.89x with four" width="560">
  </picture>
</p>

<p align="center"><i>IPC throughput with independent pairs on each core and a 4,000-cycle delay between calls.</i></p>

When calls come almost back to back, at a 500-cycle delay, the gain stops at about 2x.

<details>
<summary>What SMP costs per operation</summary>

Median CPU cycles from sel4bench, release build, MCS off.

| Operation | Single-core kernel | Four-core kernel |
|---|---:|---:|
| `seL4_Call`, same address space | 266 | 452 |
| `seL4_ReplyRecv`, same address space | 282 | 544 |
| Thread yield | 499 | 789 |
| Interrupt, no context switch | 763 | 1,086 |


</details>

## The bug that stopped time

The first timer test hung because the counter always read zero. The seL4 support library was translating the timer's address twice, and ended up reading ordinary RAM:

```text
0x7e003000  ->  0x3f003000  ->  0x01003000
device tree     timer ✅        plain RAM ❌
```

QEMU describes only one address range, so the simulator never showed the problem. The Zero 2 W has two. The fix is in [`fdt.patch`](patches/fdt.patch), and [`tests/fdt_ranges.py`](tests/fdt_ranges.py) reproduces the bug without a board. The fix is [under review in seL4](https://github.com/seL4/util_libs/pull/211).

## Limits

- Experimental and unofficial. It is not part of seL4 and is not covered by its proofs.
- Results come from a small number of runs on one board. There has been no long stress test.
- Uses 128 MiB of RAM, like the Pi 3 port.
- Peripheral interrupts go to core 0 only.
- The Pi 3 kernels build with the same configuration, device tree and loaded code with and without these patches. They have not been run on a physical Pi 3.
- No Wi-Fi, Bluetooth or USB drivers.

## Contributors

<a href="https://github.com/holgernavarro"><img src="https://github.com/holgernavarro.png?size=80" width="40" align="middle" alt=""></a> &nbsp;[**@holgernavarro**](https://github.com/holgernavarro)

Issues and pull requests are welcome, especially test results from other Zero 2 W boards.

Built on the Raspberry Pi 3 port by the [seL4 project](https://github.com/seL4), which uses the same BCM2837 silicon.

## License

Each patch keeps the license of the files it changes: GPL-2.0-only for the kernel and device trees, BSD-2-Clause for `seL4_tools` and `util_libs`. The scripts, tests and documentation are BSD-2-Clause, except the banner image. The texts are in `LICENSES/`.

seL4 is a trademark of LF Projects, LLC. This project is not affiliated with or endorsed by the seL4 Foundation or Raspberry Pi Ltd.

I used AI tools to find bugs and write the code needed to run seL4 on the Raspberry Pi Zero 2 W. All results come from my own board.
