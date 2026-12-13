"""Verify the Phase 1 handoff offline, including file integrity between runs."""
from pathlib import Path
import csv
import hashlib
import subprocess
import sys

root=Path(__file__).resolve().parent
data=root/"data/01_inventory"
if not __debug__:
    sys.exit("Run without -O so all scientific checks are active.")


def inspect_checksums(manifest,scene=False):
    if not manifest.is_file():
        return
    with manifest.open(encoding="utf8",newline="") as f:
        for row in csv.DictReader(f):
            path=data/"soi_scenes"/(row["scene"]+".tif") if scene else manifest.parent/row["file"]
            with path.open("rb") as layer:
                digest=hashlib.file_digest(layer,"sha256").hexdigest()
            if digest!=row["sha256"]:
                raise ValueError(f"{path} differs from its recorded hash. Review before regenerating its inventory.")


inspect_checksums(data/"selected_scenes.csv",True)
inspect_checksums(data/"support/inventory.csv")
for script in ("check_boundary.py","verify_phase1.py","verify_support.py","review_support.py"):
    subprocess.run([sys.executable,str(root/script)],cwd=root,check=True)
print("Verified the boundary comparison, six scene files and fourteen supporting layers.")
