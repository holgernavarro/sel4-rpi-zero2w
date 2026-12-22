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
  <a href="#quick-start">Quick start</a> ·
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

## Quick start

You need Docker, Python 3.9 or later, `curl` and `patch`. See [the hardware setup](docs/HARDWARE.md) for wiring and U-Boot.

```sh
docker pull trustworthysystems/sel4
python3 scripts/fetch.py
scripts/build.sh zero rpizero2w 1 ON ON all smp-mcs
SERIAL_PORT=/dev/cu.usbserial-0001 python3 scripts/run_pi.py smp-mcs
```

The image goes into RAM over the serial cable, so the microSD card is never written. When it works, the board says:

```text
Core 1 is up with logic id 1
Core 2 is up with logic id 2
Core 3 is up with logic id 3
...
Test suite passed. 193 tests passed. 9 tests disabled.
All is well in the universe
```

<details>
<summary>Build the other configurations</summary>

| Configuration | Command |
|---|---|
| One core | `scripts/build.sh zero rpizero2w 1 OFF OFF all mono` |
| One core, MCS | `scripts/build.sh zero rpizero2w 1 ON OFF all mcs` |
| Four cores | `scripts/build.sh zero rpizero2w 1 OFF ON all smp` |
| Four cores, MCS | `scripts/build.sh zero rpizero2w 1 ON ON all smp-mcs` |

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

QEMU describes only one address range, so the simulator never showed the problem. The Zero 2 W has two. The fix is in [`fdt.patch`](patches/fdt.patch), and [`tests/fdt_ranges.py`](tests/fdt_ranges.py) reproduces the bug without a board.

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
