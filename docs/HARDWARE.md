# Hardware setup

## Serial console

Use a 3.3 V USB serial adapter. A 5 V adapter can damage the board.

| Adapter | Raspberry Pi header |
|---|---|
| GND | Pin 6 |
| RX | Pin 8, GPIO 14 (TX) |
| TX | Pin 10, GPIO 15 (RX) |

Settings are 115200 baud, 8 data bits, no parity, 1 stop bit. Do not connect the adapter's 5 V line if the board has its own power supply.

## microSD card

`scripts/sdcard.sh` collects these files in `work/sdcard`, in the versions used for the tests. Copy them to a FAT32 partition:

- `bootcode.bin`, `start.elf`, `fixup.dat` and `bcm2710-rpi-zero-2-w.dtb` from the [Raspberry Pi firmware](https://github.com/raspberrypi/firmware)
- `u-boot.bin`, U-Boot 2025.01 built with `rpi_arm64_defconfig`
- `config.txt`

## Boot from the card

Copy `work/out/smp-mcs/sel4test.bin` to the boot partition, stop U-Boot at its prompt and run:

```
fatload mmc 0:1 0x10000000 sel4test.bin
go 0x10000000
```

## Load over serial

`scripts/run_pi.py` waits for the board to power on, stops autoboot, sends the image over XMODEM and starts it. An image takes about two and a half minutes. Power-cycle the board before each one. If a block fails, the script sends it again.
