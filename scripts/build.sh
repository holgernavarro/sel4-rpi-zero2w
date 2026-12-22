#!/bin/sh
# usage: build.sh TREE PLATFORM AARCH64 MCS SMP TARGET OUTDIR
set -eu
here=$(cd "$(dirname "$0")/../work" && pwd)
mkdir -p "$here/out/$7"
docker run --rm --network none --pull never -u "$(id -u):$(id -g)" -e HOME=/tmp \
 -v "$here/$1:/src:ro" -v "$here/out/$7:/out" trustworthysystems/sel4 sh -ec '
cp -R /src /tmp/s; mkdir /tmp/s/b; cd /tmp/s/b
cmake -G Ninja -DPLATFORM=$1 -DAARCH64=$2 -DRELEASE=OFF -DMCS=$3 -DSMP=$4 -DNUM_NODES=4 -C ../projects/sel4test/settings.cmake ../projects/sel4test
ninja -j2 $5
cp kernel/kernel.dtb kernel/kernel.elf kernel/gen_config/kernel/gen_config.h /out/
if [ $5 = all ]; then cp images/sel4test-driver-image-arm-bcm2837 /out/sel4test.bin; fi
' sh "$2" "$3" "$4" "$5" "$6" > "$here/out/$7/build.log" 2>&1 && echo "OK $7" || { echo "FAILED $7"; tail -25 "$here/out/$7/build.log"; }
