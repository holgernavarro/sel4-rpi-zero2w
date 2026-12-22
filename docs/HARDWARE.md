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

The FAT32 boot partition needs these files:

- `bootcode.bin`, `start.elf`, `fixup.dat` and `bcm2710-rpi-zero-2-w.dtb` from the [Raspberry Pi firmware](https://github.com/raspberrypi/firmware/tree/master/boot)
- `u-boot.bin`, a 64-bit U-Boot build. These tests used version 2025.01.
- `config.txt` with this content:

```
arm_64bit=1
enable_uart=1
kernel=u-boot.bin
```

This repository does not include the firmware or U-Boot.

## Boot from the card

Copy `sel4test.bin` to the boot partition, stop U-Boot at its prompt and run:

```
fatload mmc 0:1 0x10000000 sel4test.bin
go 0x10000000
```

## Load over serial

`scripts/run_pi.py` waits for the board to power on, stops autoboot, sends the image over XMODEM and starts it. An image takes about two and a half minutes. Power-cycle the board before each one. If a block fails, the script sends it again.
