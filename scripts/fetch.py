#!/usr/bin/env python3
"""Download the pinned sel4test sources and apply the Zero 2 W patches."""
import shutil, subprocess as sp, sys, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent.parent
work = root / 'work'
ORGS = {'opensbi': 'riscv-software-src', 'nanopb': 'nanopb'}
PATCHES = {'kernel': ['kernel'], 'tools/seL4': ['seL4_tools'],
           'projects/util_libs': ['util_libs', 'fdt']}

def get(project):
    name = project.get('name').removesuffix('.git')
    archive = work / 'dl' / (name + '.tar.gz')
    url = f"https://codeload.github.com/{ORGS.get(name, 'seL4')}/{name}/tar.gz/{project.get('revision')}"
    sp.run(['curl', '-fsSL', '--retry', '3', url, '-o', archive], check=True)
    dest = work / 'clean' / project.get('path')
    dest.mkdir(parents=True)
    sp.run(['tar', 'xzf', archive, '--strip-components=1', '-C', dest], check=True)

if (work / 'clean').exists():
    sys.exit('The sources are already in work/. Remove work/clean and work/zero to start again.')
(work / 'dl').mkdir(parents=True, exist_ok=True)
with ThreadPoolExecutor(5) as pool:
    list(pool.map(get, ET.parse(root / 'sel4test-manifest.xml').findall('project')))
shutil.copytree(work / 'clean', work / 'zero', symlinks=True)
for path, names in PATCHES.items():
    for name in names:
        with open(root / 'patches' / (name + '.patch')) as patch:
            sp.run(['patch', '-p1', '--fuzz=0', '--no-backup-if-mismatch'], cwd=work / 'zero' / path, stdin=patch, check=True)
