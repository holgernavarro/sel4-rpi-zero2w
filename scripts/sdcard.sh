#!/bin/sh
# Collect the files for the microSD boot partition in work/sdcard.
# Builds U-Boot in Docker and downloads the Raspberry Pi firmware, both pinned
# to the versions used in the tests. It does not touch any drive.
set -eu
mkdir -p "$(dirname "$0")/../work/sdcard"
cd "$(dirname "$0")/../work/sdcard"
firmware=https://raw.githubusercontent.com/raspberrypi/firmware/d131b57900035c0562af1898c00a1bf59d3b9d1e/boot

for f in bootcode.bin start.elf fixup.dat bcm2710-rpi-zero-2-w.dtb; do
    curl -fsSL --retry 3 "$firmware/$f" -o "$f"
done

echo "Building U-Boot 2025.01"
docker run --rm -u 0 -v "$PWD:/out" -e OWNER="$(id -u):$(id -g)" trustworthysystems/sel4 bash -ec '
apt-get -qq update
apt-get -qq install -y bison flex libssl-dev libgnutls28-dev
mkdir /tmp/u; cd /tmp/u
curl -fsSL --retry 3 https://codeload.github.com/u-boot/u-boot/tar.gz/refs/tags/v2025.01 | tar xz --strip-components=1
export SOURCE_DATE_EPOCH=1795102132
make -s rpi_arm64_defconfig
make -s -j4 CROSS_COMPILE=aarch64-linux-gnu- u-boot.bin
install -o "${OWNER%:*}" -g "${OWNER#*:}" -m 644 u-boot.bin /out/
' > ../uboot.log 2>&1 || { tail -20 ../uboot.log; exit 1; }

printf 'arm_64bit=1\nenable_uart=1\nkernel=u-boot.bin\n' > config.txt

python3 - <<'PY'
import hashlib, pathlib, sys
SHA256 = {
    'bootcode.bin': '3d04e3f6b3c62981c38a31429cae62aab14cfd99dedd56403c36216ac08bb16d',
    'start.elf': '8fd31e816477c455b9ae313787e9a869cacc32e476eac6653768063477368102',
    'fixup.dat': '34d4908502236975519a976f802822bacff5a9246cfce9492b8034b8de491cc2',
    'bcm2710-rpi-zero-2-w.dtb': '5b31bc70011e454f482ba323b1eca22bf54fa2fa4682576ee73816a2eccfa277',
    'u-boot.bin': '5c2e2d3e3e99877263d8f42c7d20e1e8e6fdc2af8a132806273ec7aabf6f6b46',
}
for name, want in SHA256.items():
    got = hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()
    if got == want:
        continue
    if name != 'u-boot.bin':
        sys.exit(f'{name} differs from the tested version')
    print('Note: u-boot.bin differs from the tested build. This can happen with another compiler version.')
PY
echo "OK. Copy everything in work/sdcard to the FAT32 partition of the microSD card."
