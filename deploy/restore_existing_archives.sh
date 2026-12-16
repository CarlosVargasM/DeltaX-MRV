#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p private-runtime/data/{mrv,earthengine}
# Retrieve existing verified artifacts ONLY; no provider access or new acquisition.
if [[ ! -f private-runtime/data/mrv/step13-native-pilot-2026-08.sqlite ]]; then
  gh run download 49340642278 -R CarlosVargasM/DeltaX-MRV --name step13-native-retry-2026-08 --dir private-runtime/data/mrv
fi
if [[ ! -f private-runtime/data/earthengine/panama-dem_copernicus.sqlite ]]; then
  gh run download 49369615283 -R CarlosVargasM/DeltaX-EarthEngine --name panama-nov2026-dem_copernicus --dir private-runtime/data/earthengine
fi
if [[ ! -f private-runtime/data/earthengine/panama-s2_l2.sqlite ]]; then
  gh run download 49369615283 -R CarlosVargasM/DeltaX-EarthEngine --name panama-nov2026-s2_l2 --dir private-runtime/data/earthengine
fi
python - <<'PY'
import hashlib
from pathlib import Path
r=Path("private-runtime/data")
for rel,expected in [
 ("mrv/step13-native-pilot-2026-08.sqlite","20986a908b75c0c65adfcf5bafa5771f16e21ae9fae2953bca9e24c79a14406d"),
 ("earthengine/panama-dem_copernicus.sqlite","932fdc279cd70ac6bb87a7441f710f59b04a92b0a8e950670878364da7415485"),
 ("earthengine/panama-s2_l2.sqlite","105439888d44e492583eb59bcc810f801c64e87234df9089d6513ef93bd0701f"),
]:
 with (r/rel).open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==expected,rel
 print("VERIFIED",rel)
PY
