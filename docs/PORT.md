# How the port works

The patches apply to the revisions in `sel4test-manifest.xml`.

| Patch | Repository | Purpose |
|---|---|---|
| `kernel.patch` | seL4 | Board target, device tree, overlays, interrupts and SMP |
| `seL4_tools.patch` | seL4_tools | Maps `rpizero2w` to the BCM2837 family |
| `util_libs.patch` | util_libs | BCM2836 interrupt parser, built only for this board |
| `fdt.patch` | util_libs | Fix for `ranges` translation, used by every platform |

## Board target

`src/plat/bcm2837/config.cmake` selects the device tree and overlay by board name. With `rpi3` it behaves as before.

`tools/dts/rpizero2w.dts` is decompiled from `boot/bcm2710-rpi-zero-2-w.dtb` in raspberrypi/firmware, commit f2491b71ed. The overlay picks the mini UART as console, limits memory to 128 MiB, reserves the first page for the firmware's boot stub, and enables system timer channels 1 and 3. The VideoCore uses channels 0 and 2.

## Address translation

The `/soc` node on the BCM2837 has two `ranges` entries:

```
0x7e000000 -> 0x3f000000   size 0x1000000   peripherals
0x40000000 -> 0x40000000   size 0x1000      local interrupt controller
```

`ps_fdt_walk_registers()` had two errors. It advanced one cell per entry instead of one whole entry, and it kept looping after a match, so it could translate an address twice. The timer at 0x7e003000 became 0x3f003000 and then 0x1003000, which is ordinary RAM. The counter always read zero and TIMER0001 never finished.

The fix advances by the full entry size and stops at the first match. To see the difference, run the test on both trees:

```sh
python3 tests/fdt_ranges.py work/clean/projects/util_libs
python3 tests/fdt_ranges.py work/zero/projects/util_libs
```

The original passes 3 of 7 cases. The patched version passes all 7. GitHub Actions checks both on every push, and that the patches still apply to the pinned sources.

## Interrupts

Peripherals signal the ARM control block at 0x7e00b200, which feeds the local controller at 0x40000000. The parser in `bcm2836.c` turns the device tree pair of bank and index into a seL4 interrupt number:

| Bank | seL4 interrupt |
|---|---|
| 0, basic | 32 + index |
| 1, GPU 0 to 31 | 64 + index |
| 2, GPU 32 to 63 | 96 + index |

The kernel routes GPU interrupts to core 0 during startup.

## Multicore

The original BCM2837 driver reads core 0 only and cannot send interrupts between cores. With SMP on, this port changes four things:

- Each core has 32 interrupt slots of its own. GPU interrupts share one bank.
- Mailbox 0 carries remote calls and mailbox 1 carries reschedule requests.
- A mailbox is cleared before its interrupt is handled, so a request that arrives meanwhile is not lost.
- A request to send a peripheral interrupt to another core returns an error.

The elfloader starts cores 1 to 3 through the firmware's spin table.
