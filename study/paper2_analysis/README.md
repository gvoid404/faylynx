# Paper 2 analysis scripts

Scripts behind the Paper 2 results that are not part of the live gateway. They read private data
from the `paper2-three-class` folder, which is never in this repository, and write their outputs to
`study/paper2_analysis/out/` (git-ignored).

Set the folder once per shell:

```
set PAPER2_DIR=C:\Users\you\research\paper2-three-class        (Windows cmd)
$env:PAPER2_DIR="C:\Users\you\research\paper2-three-class"     (PowerShell)
export PAPER2_DIR=~/research/paper2-three-class                (Linux/macOS)
```

Python 3.10+ with scikit-learn, numpy, scipy, openpyxl and datasketch.

| Script | What it does | Paper |
|---|---|---|
| `score_sealed.py` | Scores content models once on the 243 sealed round-1 verified test prompts, all rows and rows with no near-duplicate in any training data | Table XV |
| `feat_cv.py`, `feat_cv_matched.py` | Grouped CV on verified rows: word TF-IDF vs + character n-grams vs + payload features, and the comparison at equal false alarms | Sec. IV-B |
| `build_verify_round2.py` | Builds the blind round-2 labeling workbook from the mined candidates nobody had labeled (masked, one prompt per near-duplicate cluster) and its private key | Sec. III-D |
| `merge_round2.py` | Joins round-2 labels to the key and seals 20% (by kind) as `shadow_test_v2` before any training | Sec. III-D |
| `cv_round2.py`, `matched_round2.py` | Grouped CV with and without round-2 rows, and at equal false alarms | Sec. IV-B |
| `score_test_v2.py` | Scores both recipes once on `shadow_test_v2` | Table XVI |
| `build_recheck.py`, `score_recheck.py` | 100-prompt blind re-label of round 2 and its agreement with the first labels | Sec. III-D |
| `first_pass_check.py` | Judge agreement with the blind first-pass audit labels on the refinement split only (holdout rows are filtered out by the key's split field before any label is read) | Sec. IV-A, Table X |

Shared paths are in `p2paths.py`. Secret masking uses `honeypot/mask_secrets.py`.
