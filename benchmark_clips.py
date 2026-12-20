from drishti.pipeline import run
from drishti import OUT
import sys

for i, src in enumerate(sys.argv[1:]):
    print(
        "REAL-VIDEO",
        i,
        run(src, site=OUT / "no-site", folder=OUT / ("clip" + str(i))),
        flush=True,
    )
