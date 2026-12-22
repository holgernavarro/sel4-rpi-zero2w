# seL4 on the Raspberry Pi Zero 2 W

An experimental seL4 port with its own board target, `rpizero2w`. It boots on real hardware on one or four Cortex-A53 cores, with or without MCS, and passes sel4test in all four configurations.

seL4 has no official Zero 2 W target. This one builds on the Raspberry Pi 3 port, which uses the same BCM2837 silicon, and leaves the Pi 3 target as it was.

## Results on hardware

sel4test on a Raspberry Pi Zero 2 W (revision 0x902120), using the seL4 revisions pinned in `sel4test-manifest.xml`:

| Configuration | Passed | Failed | Disabled |
|---|---:|---:|---:|
| One core | 138 | 0 | 45 |
| One core, MCS | 184 | 0 | 18 |
| Four cores | 145 | 0 | 38 |
| Four cores, MCS | 193 | 0 | 9 |

The disabled tests need a feature that the configuration does not have, such as MCS, several cores or several scheduling domains, or are switched off in sel4test itself.

sel4bench, median CPU cycles in a release build without MCS:

| Operation | Single-core kernel | Four-core kernel |
|---|---:|---:|
| `seL4_Call`, same address space | 266 | 452 |
| `seL4_ReplyRecv`, same address space | 282 | 544 |
| Thread yield | 499 | 789 |
| Interrupt, no context switch | 763 | 1,086 |

With a 4,000-cycle delay between calls, four cores running independent IPC pairs reach 3.89 times the throughput of one core. With a 500-cycle delay the gain stops at about 2 times. Full data is in `results/`.

## What the port adds

- **Board target:** `PLATFORM=rpizero2w`, AArch64 only, with its own device tree and overlay.
- **Multicore:** per-core interrupt handling and inter-processor interrupts through the BCM2837 mailboxes.
- **Interrupt parser:** a BCM2836 device tree interrupt parser for `util_libs`.
- **Address translation fix:** `util_libs` misread every `ranges` entry after the first, so the system timer mapped to the wrong address and TIMER0001 hung. `tests/fdt_ranges.py` reproduces it without a board.

[docs/PORT.md](docs/PORT.md) explains each change.

## Build

You need Docker, Python 3.9 or later, `curl` and `patch`.

```sh
docker pull trustworthysystems/sel4
python3 scripts/fetch.py
scripts/build.sh zero rpizero2w 1 ON ON all smp-mcs
```

The arguments are source tree, platform, AArch64, MCS, SMP, build target and output name. The image is written to `work/out/smp-mcs/sel4test.bin`. Use `OFF OFF` with `mono`, `ON OFF` with `mcs`, and `OFF ON` with `smp` for the other three.

## Run

The board needs a microSD card that boots U-Boot, and a 3.3 V serial adapter on GPIO 14 and 15 at 115200 baud. [docs/HARDWARE.md](docs/HARDWARE.md) covers the setup.

```sh
SERIAL_PORT=/dev/cu.usbserial-0001 python3 scripts/run_pi.py smp-mcs
python3 scripts/verify_runs.py
```

`run_pi.py` loads the image into RAM over serial, checks its CRC32 and records the output. It does not write to the card. `verify_runs.py` compares the logs in `results/sel4test/`, and any new ones, with the tests compiled into the images you built.

## Limits

- Experimental and unofficial. It is not part of seL4 and is not covered by its proofs.
- Results come from a small number of runs on one board. There has been no long stress test.
- Uses 128 MiB of RAM, like the Pi 3 port.
- Peripheral interrupts go to core 0 only.
- The Pi 3 kernels build with the same configuration, device tree and loaded code with and without these patches. They have not been run on a physical Pi 3.
- No Wi-Fi, Bluetooth or USB drivers.

## License

Each patch keeps the license of the files it changes: GPL-2.0-only for the kernel and device trees, BSD-2-Clause for `seL4_tools` and `util_libs`. The scripts, tests and documentation are BSD-2-Clause. The texts are in `LICENSES/`.

seL4 is a trademark of LF Projects, LLC. This project is not affiliated with or endorsed by the seL4 Foundation or Raspberry Pi Ltd.
