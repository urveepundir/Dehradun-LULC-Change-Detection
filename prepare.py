"""Assemble runnable files without changing the study copies or downloading new data."""
from pathlib import Path
import shutil
import hashlib
import json

root = Path(__file__).resolve().parent
work = root/".work"
if work.exists():
    raise SystemExit("Existing .work folder preserved. Rename it before preparing a fresh copy.")
pairs = [(root/"shared"/"common.py", Path("common.py")), (root/"run.py",Path("run.py"))]
for phase in sorted(root.glob("Phase_0[1-6]_*")):
    number = phase.name[6:8]
    pairs.extend((src,Path(src.name)) for src in (phase/"code").glob("*.py"))
    for sub, dest in [("outputs","data/01_inventory" if number=="01" else "outputs/soi/"+number),
                      ("data","data/04_reference")]:
        base = phase/sub
        pairs.extend((src,Path(dest)/src.relative_to(base)) for src in base.rglob("*") if src.is_file())
for src,dest in pairs:
    if src.suffix==".tif" and src.stat().st_size<1024 and src.read_bytes().startswith(b"version https://git-lfs"):
        raise SystemExit("Missing raster content. Run git lfs pull in the repository first.")
for src,dest in pairs:
    target = work/dest
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,target)
for audit in (work/"outputs/soi").glob("*/verified.json"):
    for filename,expected in json.loads(audit.read_text())["sha256"].items():
        with (audit.parent/filename).open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=expected:
                raise ValueError(f"Checksum failed for {audit.parent/filename}")
print("Study files copied. Run the phase commands from .work")
