"""Verify the World parent set. Use --assemble with x86 GNU binutils."""
from pathlib import Path
from zipfile import ZipFile
import argparse, tempfile, subprocess, zlib, shutil, hashlib

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('--assemble', action='store_true')
    args = parser.parse_args()
    source = Path(__file__).resolve().with_name('RType_V30.asm')
    original = bytearray(262144)
    with ZipFile(args.rom) as archive:
        for bank, suffix in enumerate('bc'):
            for lane, half in enumerate('lh'):
                name = f'rt_r-{half}{bank}-b.{3-2*lane}{suffix}'
                if name not in archive.namelist():
                    raise SystemExit('Missing World parent chip ' + name)
                chip = archive.read(name)
                if len(chip) != 65536:
                    raise SystemExit('Unexpected length for ' + name)
                original[bank*131072+lane:(bank+1)*131072:2] = chip
    crc = zlib.crc32(original)
    checksum = (sum(original[:-2]) + int.from_bytes(original[-2:], 'little')) & 65535
    print(f'World program CRC32 {crc:08X}   Board checksum {checksum:04X}')
    if hashlib.sha256(original).hexdigest() != 'cef2825447ddd3ae85b88bdb48c8e6c0b736d193a55e9644442ee82f4ed63d0b':
        raise SystemExit('The four program chips differ from the documented set.')
    if not args.assemble:
        print('Original verified. Use --assemble to test the assembly source.')
        return
    for exe in ('as', 'objcopy'):
        if not shutil.which(exe):
            raise SystemExit('Install x86 GNU binutils to assemble the source.')
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp/'world.bin').write_bytes(original)
        subprocess.run(['as','--32','--fatal-warnings','-o','main.o',str(source)],cwd=tmp,check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text','main.o','rebuilt.bin'],cwd=tmp,check=True)
        rebuilt = (tmp/'rebuilt.bin').read_bytes()
        if len(rebuilt) != len(original):
            raise SystemExit(f'Expected {len(original)} bytes, got {len(rebuilt)}')
        for address,(a,b) in enumerate(zip(original,rebuilt)):
            if a != b:
                raise SystemExit(f'First mismatch at {address:05X}. Expected {a:02X}, got {b:02X}')
        print('Assembly verified. All 262,144 bytes match.')
if __name__ == '__main__':
    main()
