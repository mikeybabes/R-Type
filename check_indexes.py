"""Check the reference, event and movement indexes against the assembly listing."""
import csv
import re
from pathlib import Path
root = Path(__file__).resolve().parent

def records(name):
    with (root / name).open(encoding='utf-8', newline='') as f:
        return list(csv.reader(f))[1:]

def require(test, source):
    if not test:
        raise ValueError('Index mismatch at ' + source)

def main():
    rows = {}
    for line in (root/'RType_V30.asm').read_text(encoding='utf-8').splitlines():
        m = re.match(r'    (.*?) +# ([A-F0-9]{5})(?: |$)', line)
        if m:
            rows[m[2]] = m[1]
    refs = records('references.csv')
    count = {}
    calls = set()
    for origin,kind,target,symbol in refs:
        require(origin in rows and target in rows, origin)
        if kind == 'segment':
            count[target] = count.get(target, 0) + 1
        if kind == 'call':
            require(symbol in rows[origin] or ':' in rows[origin], origin)
            calls.add(target)
    for address,distance,command,hi,lo,family,arg,handler in records('events.csv'):
        require(rows[address] == f'.word 0x{distance}, 0x{command}', address)
        require(hi + lo == f'{int(command,16):016b}', address)
        require(int(family,16)==int(hi,2) and int(arg,16)==int(lo,2), address)
        require(handler in rows[f'{0x1B92D + 2*int(family,16):05X}'], address)
    for address,size,steps,dx,dy,uses,commands in records('movement.csv'):
        data = []
        for offset in range(0,int(size),8):
            row = rows[f'{int(address,16)+offset:05X}']
            data.extend(int(x,16) for x in row.removeprefix('.byte ').split(','))
        require(len(data)==int(size) and count.get(address,0)==int(uses), address)
        moves = [v for v in data if v < 128]
        require(len(moves)==int(steps) and moves[-1]&4 and not any(v&4 for v in moves[:-1]),address)
        require(sum(-1 if v&64 else 1 for v in moves if v&32)==int(dx),address)
        require(sum(-1 if v&16 else 1 for v in moves if v&8)==int(dy),address)
    print(f'Checked {len(refs)} references, {len(calls)} direct destinations, event fields and movements.')

if __name__ == '__main__':
    main()
