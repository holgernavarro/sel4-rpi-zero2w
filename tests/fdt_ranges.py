#!/usr/bin/env python3
"""Host test for 'ranges' translation in util_libs ps_fdt_walk_registers().

Compiles the real function from fdt.c with the bundled libfdt and small stubs.
Usage: fdt_ranges.py path/to/util_libs      Needs cc and dtc.
"""
import subprocess as sp, sys, tempfile
from pathlib import Path

STUB = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <libfdt.h>
#define READ_CELL(size, addr, off) ((size) == 2 ? fdt64_to_cpu(*(const fdt64_t *)((const char *)(addr) + (off) * 4)) \
                                                : fdt32_to_cpu(*(const fdt32_t *)((const char *)(addr) + (off) * 4)))
typedef enum { PMEM_TYPE_DEVICE } pmem_type_t;
typedef struct { pmem_type_t type; uint64_t base_addr, length; } pmem_region_t;
typedef struct { char *blob; } ps_io_fdt_t;
typedef struct ps_fdt_cookie { int node_offset; } ps_fdt_cookie_t;
typedef int (*reg_walk_cb_fn_t)(pmem_region_t, unsigned, size_t, void *);
static char *ps_io_fdt_get(ps_io_fdt_t *f) { return f->blob; }
'''
MAIN = r'''
static int show(pmem_region_t r, unsigned i, size_t n, void *t) { printf("%llx\n", (unsigned long long)r.base_addr); return 0; }
int main(int c, char **v) {
    static char blob[65536] __attribute__((aligned(8)));
    FILE *f = fopen(v[1], "rb"); fread(blob, 1, sizeof(blob), f); fclose(f);
    ps_io_fdt_t io = { blob };
    ps_fdt_cookie_t k = { fdt_path_offset(blob, "/soc/dev") };
    return k.node_offset < 0 ? 2 : !!ps_fdt_walk_registers(&io, &k, show, NULL);
}
'''
BCM = '0x7e000000 0x3f000000 0x1000000 0x40000000 0x40000000 0x1000'
# name, parent address cells, child address cells, ranges, device address, expected physical address
CASES = [
    ('single range', 1, 1, '0x7e000000 0x3f000000 0x1000000', 0x7e003000, 0x3f003000),
    ('first of two ranges (BCM2837 timer)', 1, 1, BCM, 0x7e003000, 0x3f003000),
    ('second of two ranges', 1, 1, '0x1000 0x90000000 0x1000 0x50000 0x80000000 0x1000', 0x50010, 0x80000010),
    ('no matching range', 1, 1, BCM, 0x10000000, 0x10000000),
    ('result falls inside a later range', 1, 1, '0x1000 0x5000 0x1000 0x5000 0x9000 0x1000', 0x1010, 0x5010),
    ('64-bit parent address', 2, 1, '0x1000 0x1 0x0 0x1000 0x5000 0x2 0x0 0x1000', 0x5010, 0x200000010),
    ('empty ranges', 1, 1, '', 0x1234000, 0x1234000),
]

def main():
    tree = Path(sys.argv[1]).resolve()
    source = (tree / 'libplatsupport/src/fdt.c').read_text()
    start = source.index('int ps_fdt_walk_registers(')
    function = source[start:source.index('\n}\n', start) + 3]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / 'test.c').write_text(STUB + function + MAIN)
        lib = [tree / 'libfdt' / n for n in ('fdt.c', 'fdt_ro.c', 'fdt_addresses.c')]
        sp.run(['cc', '-w', '-I', tree / 'libfdt', tmp / 'test.c', *lib, '-o', tmp / 'test'], check=True)
        for name, parent, child, ranges, addr, expected in CASES:
            prop = f'ranges = <{ranges}>;' if ranges else 'ranges;'
            dts = (f'/dts-v1/; / {{ #address-cells = <{parent}>; #size-cells = <1>; soc {{ #address-cells = <{child}>; '
                   f'#size-cells = <1>; {prop} dev {{ reg = <{addr:#x} 0x100>; }}; }}; }};')
            sp.run(['dtc', '-q', '-I', 'dts', '-O', 'dtb', '-o', tmp / 'test.dtb', '-'], input=dts.encode(), check=True)
            result = sp.run([tmp / 'test', tmp / 'test.dtb'], capture_output=True, text=True)
            ok = result.returncode == 0 and result.stdout.strip() == f'{expected:x}'
            failed += not ok
            print('PASS' if ok else 'FAIL', name, 'expected', hex(expected), 'got', result.stdout.strip() or f'exit {result.returncode}')
    print(f'{len(CASES) - failed}/{len(CASES)} passed')
    return bool(failed)

sys.exit(main())
