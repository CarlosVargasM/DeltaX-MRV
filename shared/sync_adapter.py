"""Keep one territorial adapter and one geometry reader: this folder holds the canonical files and the consumers identical copies.
Inner modules of a consumer re-export the copy of their own repository.

  python shared/sync_adapter.py --check            compares the published copies on GitHub
  python shared/sync_adapter.py --root .. --check  compares local clones next to DeltaX-MRV
  python shared/sync_adapter.py --root ..          updates those local clones
"""
import argparse
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
GEOMETRY = {"DeltaX-Satellite": [""]}
# Readers of the parcels and of the whole declared area, always apart
SCOPES = {"DeltaX-ClimateIntelligence": ["docs"], "DeltaX-NaturalResources": [""], "DeltaX-NatureIntelligence": [""], "DeltaX-Satellite": [""], "DeltaX-Territory3D": [""]}
CONTEXT = {
    "DeltaX-CO2": [""],
    "DeltaX-ClimateIntelligence": ["docs"],
    "DeltaX-FinancialIntelligence": ["docs"],
    "DeltaX-ImpactModels": [""],
    "DeltaX-Meteorology": ["docs"],
    "DeltaX-NaturalResources": [""],
    "DeltaX-NatureIntelligence": [""],
    "DeltaX-PeopleOps": ["docs"],
    "DeltaX-Satellite": [""],
    "DeltaX-SocialImpact": ["credit"],
    "DeltaX-Territory3D": [""],
}


def paths():
    return [(repo, "/".join(filter(None, (folder, name))), name)
            for name, consumers in (("cooperative-context.mjs", CONTEXT), ("master-geometry.mjs", GEOMETRY), ("territorio-completo.mjs", SCOPES))
            for repo, folders in consumers.items() for folder in folders]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, help="Folder that contains the clones")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.root and not args.check:
        parser.error("Only local clones can be updated; give --root")
    wanted = {name: (HERE / name).read_bytes().replace(b"\r\n", b"\n") for _, _, name in paths()}

    def read(item):
        repo, path, _ = item
        if args.root:
            file = args.root / repo / path
            return file.read_bytes().replace(b"\r\n", b"\n") if file.exists() else None
        url = f"https://raw.githubusercontent.com/CarlosVargasM/{repo}/main/{path}"
        with urllib.request.urlopen(url, timeout=30) as response:
            return response.read()

    with ThreadPoolExecutor(8) as pool:
        different = [item for item, found in zip(paths(), pool.map(read, paths())) if found != wanted[item[2]]]
    if not args.check:
        for repo, path, name in different:
            (args.root / repo / path).write_bytes(wanted[name])
    for item in different:
        print("Different:" if args.check else "Updated:", *item[:2])
    print(len(paths()) - len(different), "identical of", len(paths()))
    sys.exit(bool(different and args.check))


if __name__ == "__main__":
    main()
