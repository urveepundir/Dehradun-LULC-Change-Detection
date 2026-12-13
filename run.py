"""Dispatch only the revised district workflow, from the assembled workspace."""
import argparse
import os
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parent
if root.name != ".work":
    sys.exit("Run python prepare.py and change into .work first.")
os.chdir(root)
os.environ.update(MPLCONFIGDIR=str(root/".cache"),MPLBACKEND="Agg")
parser = argparse.ArgumentParser()
parser.add_argument("mode",choices=["soi","real"])
parser.add_argument("phase",type=int,choices=range(1,7))
parser.add_argument("--year",type=int,choices=[2015,2020,2025])
args = parser.parse_args()
if args.mode=="real" and args.phase!=1:
    parser.error("Use soi for phases 2 to 6")
if args.year and args.phase!=3:
    parser.error("Only Phase 3 supports single-year runs")
if args.year:
    os.environ["LULC_YEAR"]=str(args.year)
os.environ["LULC_MODE"]="soi"
scripts=["01_inventory","preprocess_soi","03_indices","samples_soi","models_soi","evaluate_soi"]
runpy.run_path(str(root/(scripts[args.phase-1]+".py")),run_name="__main__")
