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
        for offset in range(0,int(size),1 if address=='1B66A' else 8):
            row = rows[f'{int(address,16)+offset:05X}']
            data.extend(int(x,16) for x in row.removeprefix('.byte ').split(','))
        require(len(data)==int(size) and count.get(address,0)==int(uses), address)
        moves = [v for v in data if v < 128]
        require(len(moves)==int(steps) and moves[-1]&4 and not any(v&4 for v in moves[:-1]),address)
        require(sum(-1 if v&64 else 1 for v in moves if v&32)==int(dx),address)
        require(sum(-1 if v&16 else 1 for v in moves if v&8)==int(dy),address)
    # Compare the additional indexes against the same source rows.
    targets = dict((r[2],r[0]) for r in records('symbols.csv'))
    force = records('force.csv')
    require(len(set(r[0] for r in force)) == 576, 'force.csv')
    for addr,slot,ram,state,power,col,target,name in force:
        offset = 48*int(slot,16) + 24*(state=='attached') + 8*(int(power)-1) + int(col)
        require(int(addr,16)==0x11B80+offset and name in rows[addr] and targets[name]==target, addr)
    observed = {}
    for addr,width,pc,hits,row,label in records('reads.csv'):
        require(pc in rows and row in rows and int(hits)>0, addr)
        for byte in range(int(addr,16),int(addr,16)+int(width)):
            observed.setdefault(byte,set()).add(pc)
    ranges = {(a,b) for a,b,n,name in records('regions.csv') if int(a,16)<0x20000}
    for start,end,size,used,readers in records('unresolved.csv'):
        ranges.remove((start,end))
        span = range(int(start,16),int(end,16)+1)
        hits = [observed[i] for i in span if i in observed]
        require(len(span)==int(size) and len(hits)==int(used) and
                sorted(set().union(*hits))==readers.split(), start)
    require(not ranges,'unresolved.csv')
    for addr,x,y,tile,attr,w,h,flip,evidence in records('sprites.csv'):
        data = bytes(int(i,16) for i in rows[addr].removeprefix('.byte ').split(','))
        require(data==bytes([int(x)&255,int(y)&255])+int(tile,16).to_bytes(2,'little')
                +int(attr,16).to_bytes(2,'little'),addr)
    print('Checked Force selectors, sprite bytes, read references and unresolved ranges.')
    # Count each byte once, even when several instructions read the same word.
    sample = {tuple(r[:5]) for r in records('reads.csv')}
    links = {(src,dest) for src,kind,dest,_ in refs if kind=='read'}
    covered, sources, windows = set(), set(), set()
    fields = records('fields.csv')
    for window,start,width,pc,hits,row,meaning in fields:
        require((start,width,pc,hits,row) in sample and (pc,row) in links, start)
        require(meaning.strip() and rows[row].startswith(('.byte ','.word ')), row)
        unit = 1 if rows[row].startswith('.byte ') else 2
        lo,addr = int(row,16),int(start,16)
        require(lo <= addr and addr+int(width) <= lo+unit*(rows[row].count(',')+1), start)
        covered.update(range(addr,addr+int(width)))
        sources.add(pc)
        windows.add(window)
    require((len(fields),len(covered),len(sources),len(windows))==(577,937,101,31),'fields.csv')
    require(all(int(line[3])==0 for line in records('unresolved.csv')), 'read in unresolved range')
    bank = {int(a,16):int(s.split()[1],16) for a,s in rows.items()
            if s.startswith('.word 0x') and ',' not in s}
    rounds = set(range(0x7cf0,0x7d32,6))
    for m,expected in enumerate([7,5,7,5,7,6]):
        pointers = [bank[0x17c30+32*m+2*i] for i in range(16)]
        require(set(pointers) <= rounds|{0} and 16-pointers.count(0)==expected,'turret '+str(m))
    burst = [bank[a] for a in range(0x1301c,0x13042,2)]
    require(burst.index(0x8000)==18 and burst[-2]==32,'carrier burst')
    for start in [0x3050,0x30fc,0xfe50]:
        x,y=start&255,start>>8
        path=[]
        for a in range(0x1452e,0x1454e,2):
            path.append((x,y))
            delta=bank[a]
            if delta==0x8000:
                break
            x,y=(x+delta)&255,(y+(delta>>8))&255
        require(delta==0x8000 and path==[((start+4*i)&255,((start>>8)+j)&255)
                for i in range(4) for j in range(4)],'tile walk')
    print(f'Checked {len(covered)} distinct bytes, all 96 turret slots, burst overlap and tile walk.')
    print(f'Checked {len(refs)} references, {len(calls)} direct destinations, event fields and movements.')

if __name__ == '__main__':
    main()
