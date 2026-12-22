"""Check each UART log against its image: CRC, boot, enabled cases, and summary."""
import re, sys, zlib, collections
from pathlib import Path
from cases import records
root = Path(__file__).resolve().parent.parent
base = root / 'work/out'
bad = 0
for name in ('mono', 'mcs', 'smp', 'smp-mcs'):
    image = base / name / 'sel4test.bin'
    logs = [root / 'results/sel4test' / (name + '.txt'), *sorted((base / name).glob('uart-*.txt'))]
    for log in logs if image.exists() else []:
        raw = image.read_bytes(); text = log.read_text(errors='replace')
        cases = records(image); enabled = [k for k, v in cases.items() if v]
        mark = f'CRC32 for 10000000 ... {0x10000000+len(raw)-1:x} ==> {zlib.crc32(raw):08x}'
        errors = []
        if mark not in text: errors.append('CRC'); run = ''
        else: run = text.split(mark, 1)[1]
        started = collections.Counter(re.findall(r'Starting test \d+: (\S+)', run))
        passed = set(re.findall(r'Test (\S+) passed', run))
        if started != collections.Counter(enabled + ['Test', 'Test']): errors.append('case list')
        # Cases run inside the driver process print no line of their own. The summary covers them.
        reported = set(re.findall(r'Running test (\S+)', run))
        silent = {c for c in enabled if c not in reported}
        if any(not c.startswith(('SYSCALL', 'TIMER')) for c in silent): errors.append('case without a run line')
        missing = sorted(reported - passed)
        if missing: errors.append('not passed: ' + ' '.join(missing))
        summary = f'Test suite passed. {len(enabled)+2} tests passed. {len(cases)-len(enabled)} tests disabled.'
        if summary not in run or 'All is well in the universe' not in run: errors.append('summary')
        if name.startswith('smp') and any(f'Core {n} is up with logic id {n}' not in run for n in (1, 2, 3)): errors.append('cores')
        bad += bool(errors)
        print(name, log.name, 'FAIL ' + '; '.join(errors) if errors else 'OK ' + summary)
sys.exit(bool(bad))
