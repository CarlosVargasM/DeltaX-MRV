"""Keep one territorial adapter: this folder holds the canonical file and the consumers an identical copy.

  python shared/sync_adapter.py --check            compares the published copies on GitHub
  python shared/sync_adapter.py --root .. --check  compares local clones next to DeltaX-MRV
  python shared/sync_adapter.py --root ..          updates those local clones
"""
import argparse
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NAME = "cooperative-context.mjs"
CANONICAL = Path(__file__).with_name(NAME)
CONSUMERS = {
    "Betriax-Intelligence": ["docs"],
    "DeltaX-CO2": [""],
    "DeltaX-ClimateIntelligence": ["docs", "docs/modules/early-warning", "docs/modules/forecast/docs", "docs/modules/risk"],
    "DeltaX-CoffeeProbability": [""],
    "DeltaX-FinancialIntelligence": ["docs"],
    "DeltaX-ImpactModels": [""],
    "DeltaX-Meteorology": ["docs"],
    "DeltaX-NaturalResources": ["", "modules/soil"],
    "DeltaX-NatureIntelligence": ["", "modules/biodiversity"],
    "DeltaX-PeopleOps": ["docs"],
    "DeltaX-Satellite": [""],
    "DeltaX-SocialImpact": ["credit", "modules/territorial-impact"],
    "DeltaX-Territory3D": ["", "modules/geoverify/docs"],
    "DeltaX-Translator": [""],
    "DeltaX-TreeIntelligence": [""],
}


def paths():
    return [(repo, "/".join(filter(None, (folder, NAME)))) for repo, folders in CONSUMERS.items() for folder in folders]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, help="Folder that contains the clones")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.root and not args.check:
        parser.error("Only local clones can be updated; give --root")
    wanted = CANONICAL.read_bytes().replace(b"\r\n", b"\n")

    def read(item):
        repo, path = item
        if args.root:
            file = args.root / repo / path
            return file.read_bytes().replace(b"\r\n", b"\n") if file.exists() else None
        url = f"https://raw.githubusercontent.com/CarlosVargasM/{repo}/main/{path}"
        with urllib.request.urlopen(url, timeout=30) as response:
            return response.read()

    with ThreadPoolExecutor(8) as pool:
        different = [item for item, found in zip(paths(), pool.map(read, paths())) if found != wanted]
    if not args.check:
        for repo, path in different:
            (args.root / repo / path).write_bytes(wanted)
    for item in different:
        print("Different:" if args.check else "Updated:", *item)
    print(len(paths()) - len(different), "identical of", len(paths()))
    sys.exit(bool(different and args.check))


if __name__ == "__main__":
    main()
