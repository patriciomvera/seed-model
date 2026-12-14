"""Use only the standard library to check the extracted bundle or a rerun."""
from pathlib import Path
from hashlib import sha256
import argparse, gzip, json

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rerun', type=Path, help='Also compare every uncompressed trace in this directory')
    args = parser.parse_args()
    rows = (HERE/'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    for line in rows:
        target, name = line.split('  ', 1)
        path = (HERE/name).resolve()
        if not path.is_relative_to(HERE) or sha256(path.read_bytes()).hexdigest() != target:
            raise SystemExit(f'File failed verification: {name}')
    print(f'Confirmed {len(rows)} bundled files.')
    expected = json.loads((HERE/'data'/'digests.json').read_bytes())
    if set(expected) != {f'O{i:02d}' for i in range(64)}:
        raise SystemExit('Unexpected list of pairs.')
    for d in [HERE/'data'] + ([args.rerun] if args.rerun else []):
        got = json.loads((d/'digests.json').read_bytes())
        different = []
        for case, digest in expected.items():
            raw = gzip.decompress((d/'traces'/(case+'.json.gz')).read_bytes())
            if sha256(raw).hexdigest() != digest or digest != got.get(case):
                different.append(case)
        if different or set(got) != set(expected):
            raise SystemExit(f'Trace mismatch in {d}. Check the case list and these pairs: {different}')
        print(f'Confirmed 64 uncompressed pair traces in {d}.')

if __name__ == '__main__':
    main()
