# -*- coding: utf-8 -*-
"""Print a human-readable validation summary of the staged heads."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(os.path.dirname(HERE), "manifest.json")


def main():
    m = json.load(open(MANIFEST, encoding="utf-8"))
    print("schema:", m["schema"], "| allOk:", m["checks"]["allOk"])
    print("baseline shipped necks px:",
          {k: v["neckBottomWidthPx"] for k, v in m["baselineShippedHeads"].items()})
    for h in m["heads"]:
        v = h["validation"]
        print("%-18s %-9s op=%.3f ok=%-5s neck=%2dpx@%s bbox=%s scale=%.2f" % (
            h["id"], "%dx%d" % tuple(v["size"]), v["opaque>200"], v["ok"],
            v["neckBottomWidthPx"], v["neckBottomCenterX"], v["bbox"],
            h["headScaleRecommendation"]))
    print("all heads:", len(m["heads"]), "| files:",
          sum(1 for h in m["heads"] if os.path.exists(
              os.path.join(os.path.dirname(HERE), h["file"]))))


if __name__ == "__main__":
    main()
