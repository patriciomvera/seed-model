"""Package the derived evidence and its reproducibility files."""

import argparse
import csv
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--zip', type=Path, required=True)
    args = parser.parse_args()
    home = Path(__file__).resolve().parent
    assets = ('RESULTS.md', 'DEFINITIONS.md', 'CHECKOUT.md', 'REPRODUCE.md', 'analyze.py', 'reconstruct.py', 'package.py')
    tables = ('inputs.json', 'verification.json', 'early_individuals.csv', 'individuals.csv', 'episodes.csv', 'cases.csv')
    receipt = json.loads((args.evidence / 'verification.json').read_bytes())
    if receipt['exact_factual_transition_count'] != 8192 or not receipt['unchanged_original_input_hashes']:
        raise RuntimeError('Evidence verification did not pass')
    for name, expected in [('individuals.csv', 40), ('early_individuals.csv', 40), ('cases.csv', 8),
                           ('episodes.csv', receipt['episode_rows'])]:
        with (args.evidence / name).open(newline='', encoding='utf-8') as stream:
            if sum(1 for _ in csv.DictReader(stream)) != expected:
                raise RuntimeError(f'Unexpected row count for {name}')
    paths = [*(home / n for n in assets), *(args.evidence / n for n in tables)]
    args.zip.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.zip, 'x', ZIP_DEFLATED, compresslevel=9) as archive:
        for file in paths:
            archive.write(file, file.name)
    with ZipFile(args.zip) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(assets + tables):
            raise RuntimeError('ZIP verification failed')
    print(args.zip.resolve())


if __name__ == '__main__':
    main()
