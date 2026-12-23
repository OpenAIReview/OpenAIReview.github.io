"""Add Prove2me review-list definitions (ranks 11-30) to data.js.

Reads p2m_duplicates_11_30.json (targets and the other formalizations Sonnet judged to define the
same object), fetches each Lean file from the public prove2me/formalpedia repo, and adds one
definition per target to the Definitions collection, its own statement first. A target without
duplicates gets the explanations written for it (generated.json) instead, and is skipped if there
are none. It also records
every definition's rank on Prove2me's review list (p2m_review_list.json) as `p2mRank`, which
app.js uses for significance, and each definition's math area (AREAS). Rerunning replaces what an earlier run added.

    python3 expo/add_review_defs.py
"""
import json
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
RAW = "https://raw.githubusercontent.com/prove2me/formalpedia/main/"
CACHE = HERE / ".formalpedia_cache"

# The math area of each definition in the Definitions collection (curated by hand: Prove2me's tags
# are uneven and often empty). Definitions in a proof's collection use the collection's area.
AREAS = {
    "WassersteinDRO_Duality_empiricalDistribution": "Probability & statistics",
    "AubinLipschitz_effDom": "Convex & variational analysis",
    "EthierKurtz_itoStepSum": "Stochastic analysis",
    "EthierKurtz_itoStepValue": "Stochastic analysis",
    "RandomGradFree_Nonsmooth_IsMetricProjection": "Optimization",
    "HighDimProb_SparseRecovery_L2Norm": "Linear algebra",
    "MahlerConjecture": "Convex geometry",
    "Supermodularity_Cooperative_ShapleyValue": "Game theory",
    "WildeQIT_binaryEntropy": "Information theory",
    "EthierKurtz_HasBrownianItoIntegral": "Stochastic analysis",
    "TotalVariationDistance": "Probability & statistics",
    "MarkovChain": "Probability & statistics",
    "ShannonEntropy": "Information theory",
    "KLDivergence": "Information theory",
    "MutualInformation": "Information theory",
    "NashEquilibrium": "Game theory",
    "RademacherComplexity": "Learning theory",
    "DupacovaWets_Consistency_expect": "Probability & statistics",
    "NonsmoothNewton_Local_dirDeriv": "Convex & variational analysis",
    "WildeQIT_IsDensityOperator": "Quantum information",
    "NonsmoothNewton_Shared_clarkeJac": "Convex & variational analysis",
    "NonconvexSplitting_Shared_LimitingSubdiff": "Convex & variational analysis",
    "HarmonicGames_Decomposition_Pinv": "Linear algebra",
    "MoreauProx_Characterization_GammaZero": "Convex & variational analysis",
    "ConnesRZ_weil_defs": "Number theory",
    "AvramDividend_Classical_ScaleFunction": "Stochastic processes",
    "ProjLikeRetr_Retractor_tangentBundle": "Differential geometry",
    "YukawaPotential_Defs": "Mathematical physics",
    "NonconvexSplitting_ADMMKL_KLProperty": "Convex & variational analysis",
    "FeynmanWickPairings": "Combinatorics",
    "BCSTheory_GapEquation": "Mathematical physics",
    "GeneralCK_statement": "Information theory",
    "LipschitzHilbert": "Harmonic analysis",
    "RobinsonSR_Reduction_Setting": "Convex & variational analysis",
}

# Titles for definitions whose own title is a page reference or a file name.
TITLES = {
    "ProjLikeRetr_Retractor_tangentBundle": "Tangent and normal spaces of a set, and their bundles",
    "LipschitzHilbert": "Truncated Hilbert transform along a vector field",
    "RobinsonSR_Reduction_Setting": "Normal cones and strong regularity of a generalized equation",
}

ANGLES = {"formal": "Formal first", "intuition": "Intuition first", "equivalent": "Equivalent form", "steps": "Step by step"}

# On the review list too, but already on the page as part of a proof.
PROOF_DEFS = {"Zeta23_GammaFacts_Series"}


def fetch(path):
    f = CACHE / path.replace("/", "__")
    if not f.exists():
        CACHE.mkdir(exist_ok=True)
        f.write_bytes(urllib.request.urlopen(RAW + path, timeout=60).read())
    return f.read_text()


def header_field(text, field):
    """A `-- field:` block (or `-- field : value` line) from a formalpedia file header."""
    out, on = [], False
    for line in text.splitlines():
        if not line.startswith("--"):
            break
        m = re.match(rf"^-- {field}\s*:\s*(\S.*)$", line)
        if m:
            return m.group(1).strip()
        m = re.match(r"^-- (\w+)\s*:\s*$", line)
        if m:
            on = m.group(1) == field
            continue
        if re.match(r"^-- \w+\s*:", line):
            on = False
            continue
        if on:
            out.append(line[5:] if line.startswith("--   ") else line[2:].lstrip())
    return "\n".join(out).strip()


def lean_body(text):
    lines = text.splitlines()
    i = 0
    while i < len(lines) and (lines[i].startswith("--") or lines[i].startswith("import") or not lines[i].strip()):
        i += 1
    return "\n".join(lines[i:]).strip()


def drop_note(text):
    return re.split(r"\n\n(?:\*\*)?Formalization Note\.?(?:\*\*)?:?", text)[0].strip()


def version(path):
    t = fetch(path)
    name = header_field(t, "name")
    return {
        "id": f"{name}--p2m", "author": header_field(t, "author"), "origin": "Prove2me statement",
        "text": drop_note(header_field(t, "statement")), "leanName": name, "lean": lean_body(t),
        "url": header_field(t, "url"), "source": header_field(t, "source"),
        "context": header_field(t, "title") or name,
    }


def written(own, texts):
    """The explanations written for a definition that has no duplicates, as versions of its Lean."""
    return [dict(own, id=f"{own['leanName']}--gen-{g['angle']}", author=g["author"], origin=g["origin"],
                 angle=ANGLES[g["angle"]], text=g["text"]) for g in texts if g["check"] == "ok"]


def main():
    js = (HERE / "data.js").read_text()
    head, tail = js[: js.index("{")], js[js.rindex("}") + 1:]
    data = json.loads(js[js.index("{"): js.rindex("}") + 1])
    col = next(c for c in data["collections"] if c["id"] == "definitions")
    review = json.loads((HERE / "p2m_review_list.json").read_text())["definitions"]
    rank_of = {d["id"]: d["rank"] for d in review}

    generated = json.loads((HERE / "generated.json").read_text())
    for k, t in json.loads((HERE / "p2m_duplicates_11_30.json").read_text()).items():
        if not t["duplicates"] and (t["name"] not in generated or t["name"] in PROOF_DEFS):
            continue
        own = version(t["path"])
        vs = [own] + ([version(x["path"]) for x in t["duplicates"]] or written(own, generated[t["name"]]))
        data["defs"][t["name"]] = {
            "name": t["name"], "title": TITLES.get(t["name"], own["context"]), "author": own["author"], "url": own["url"],
            "source": own["source"], "lean": None, "versions": vs,
        }
        if t["name"] not in col["defs"]:
            col["defs"].append(t["name"])

    for n in col["defs"]:
        d = data["defs"][n]
        r = rank_of.get((d.get("url") or "").rsplit("/", 1)[-1])
        if r:
            d["p2mRank"] = r
        else:
            d.pop("p2mRank", None)
    data["p2mListSize"] = len(review)
    for c in data["collections"]:
        for n in c["defs"]:
            if c["id"] == "definitions":
                data["defs"][n]["area"] = AREAS[n]
            else:
                data["defs"][n].setdefault("area", c["area"])

    (HERE / "data.js").write_text(head + json.dumps(data, ensure_ascii=False, indent=1) + tail)
    print(len(col["defs"]), "definitions;", sum("p2mRank" in data["defs"][n] for n in col["defs"]), "on the review list")


if __name__ == "__main__":
    main()
