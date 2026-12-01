"""Shared paths for the Paper 2 analysis scripts.

Set PAPER2_DIR to the private paper2-three-class folder before running any script here, e.g.
  set PAPER2_DIR=C:\\Users\\you\\research\\paper2-three-class      (Windows)
  export PAPER2_DIR=~/research/paper2-three-class                   (Linux/macOS)
The scripts read private data from that folder and never from this repository."""
import os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "honeypot"))          # mask_secrets.py, inference.py
P2 = os.environ.get("PAPER2_DIR")
if not P2:
    sys.exit("Set PAPER2_DIR to the paper2-three-class folder first (see p2paths.py).")
P2 = str(Path(P2).expanduser())
BANK = str(REPO / "study" / "prompt_bank.json")
VERIFIED_V1 = f"{P2}/deploy/verified_train_masked.jsonl.gz"       # round-1 rows + invented rows
VERIFIED_V2 = f"{P2}/deploy/verified_train_masked_v2.jsonl.gz"    # + round-2 training rows
ROUND2_LABELED = os.environ.get("ROUND2_WORKBOOK", f"{P2}/audit/shadow_candidates_verify_round2b.xlsx")
RECHECK_LABELED = os.environ.get("RECHECK_WORKBOOK", f"{P2}/audit/label_recheck_100b.xlsx")
ROUND2_BLANK = f"{P2}/audit/shadow_candidates_verify_round2.xlsx"
ROUND2_KEY = f"{P2}/data/gold/sealed/shadow_candidates_verify_round2_key.json"
ROUND2_JSONL = f"{P2}/data/gold/shadow_verified_round2.jsonl"
RECHECK_KEY = f"{P2}/data/gold/sealed/label_recheck_100_key.json"
OUT = HERE / "out"                                   # every script writes here; git-ignored
OUT.mkdir(exist_ok=True)
