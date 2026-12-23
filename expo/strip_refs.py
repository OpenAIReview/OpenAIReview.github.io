"""Remove sentences that point outside an explanation ("Theorem 5.2", "§3", "the paper", Defs.lean).

A sentence that carries the definition itself is kept and only the reference inside it is cut.
Run after build_data.py / add_review_defs.py. The originals stay in git and on Prove2me.
    python3 strip_refs.py          show the changes
    python3 strip_refs.py --write  apply them to data.js
"""
import json, re, sys
from pathlib import Path

NUM = r"[\s~]*\(?\d+(?:\.\d+)*(?:\([a-z]+\))?"
TERM = (r"\b(?:Theorem|Thm|Lemma|Lem|Proposition|Prop|Corollary|Cor|Definition|Def|Claim|Fact|Conjecture|Observation|"
        r"Axiom|Hypothesis|Property|Assumption|Condition|Remark|Note|Example|Exercise|Problem|Algorithm|Procedure|"
        r"Construction|Formula|Equation|Eqn|Eq|Inequality|Identity|Section|Sec|Subsection|Chapter|Appendix|Part|"
        r"Figure|Fig|Table|Footnote|Lemmata|Corollaries|Hypotheses|Properties|Appendices)(?:s|es)?\b")
# "EC.1", "A.3", "B2", "IV" or a single letter; always capitals, so "a formula in" does not match.
LETTERED = r"(?-i:[A-Z]{1,3}\.?\d+(?:\.\d+)*|[IVX]{2,}|[A-Z])\b(?![\w$-])"
REF = re.compile("|".join([
    TERM + r"\.?" + NUM,
    TERM + r"\.?[\s~]+\(?" + LETTERED,
    r"§",
    r"(?<=[a-z\x01] )\(\d{1,3}[a-z]?\)",   # equation number after a word: "the update (9)"
    r"(?<!\w)\(\d+\.\d+[a-z]?\)",
    r"\[(?:prop|thm|lem|def|eq|sec|cor):[^\]]*\]|\b(?:prop|lem|eq):\w+",
    r"\b(?:the|this) (?:paper|book|article|monograph|draft|tutorial|mission|chunk|project)\b",
    r"\bpp?\.\s*\d",
    r"\b\w+\.lean\b",
]), re.I)
LABEL = re.compile(r"\*\*\(?Definition \d+(?:\.\d+)*\)?(?:, \(\d+\))?(?: \(([^)]*)\))?\.?\*\*\s*")
MATH = re.compile(r"\$\$.*?\$\$|\\\[.*?\\\]|\$[^$]*\$", re.S)
ABBR = r"(?<!e\.g\.)(?<!i\.e\.)(?<!cf\.)(?<!Eq\.)(?<!Thm\.)(?<!Def\.)(?<!\bp\.)(?<!pp\.)(?<!\b\d\.)"
SPLIT = re.compile(r"(?<=[.!?])" + ABBR + r"\s+(?=[A-Z\x00*`(\[])|(?<=[.!?]\))\s+(?=[A-Z\x00*`(\[])")

FIXES = [("the paper's convention", "the convention"), (" used by the paper are", " are"),
         ("the complexity term of the paper's bounds", "a complexity term in risk bounds"),
         (" of §6.4", "")]

# One-off phrases the patterns cannot cut cleanly; applied to the whole text before and after.
PHRASES = [
    # Sentences that hold part of the definition: drop the reference so the sentence survives.
    (", the standing assumption of Chapters 6-9", ""),
    (": the paper records $H(T) = 1$ for a fair coin", ", so $H(T) = 1$ for a fair coin"),
    ("`ZeroConfig`, the paper's \"every", "`ZeroConfig`: \"every"), ("(end of §4); the taper", "; the taper"),
    (" standing in for \"$T\\ge T_0$\" in [prop:tail], chosen", " for \"$T\\ge T_0$\", chosen"),
    ("matrices of `Defs.lean` in tilde", "matrices in tilde"), ("A/L$ [eq:AE] and", "A/L$ and"),
    ("A/(aL^2)$ [eq:hatunits].", "A/(aL^2)$."),
    (" in Tierney's Theorem 4.", "."),
    ("the actual objects that Theorems A, B and C are phrased with: nontrivial", "the actual objects: nontrivial"),
    (" of section 3 of Connes' paper", ""), (" of eq. (12), written", ", written"),
    (" — which is the goal of this mission", ""), ("**Extension (5).**", "**Extension.**"),
    ("It appears in the regularity condition RC 0 and in the necessary optimality condition.", ""),
    ("This chunk restates two pieces of shared vocabulary already used throughout this book's series in its own namespace, "
     "per this chunk's file-ownership boundary: the", "Two definitions: the"),
    (", restated from chunk `07a`'s `MDPFinance.Contracting.erealIntegral`", ""),
    (", the class the Continuity and Compactness Assumptions of §8.2 are stated against", ""),
    ("Two definitions used throughout the mission.", ""),
    ("This file fixes the combinatorial model used throughout the mission.", ""),
    ("Uniqueness of the solutions is stated as separate milestones.", ""),
    ("using Mathlib's `Real.binEntropy` (which already takes", "(which takes"),
    ("written with Mathlib's `Real.negMulLog`. It is applied", "applied"),
    ("This is the statement a human reviewer has to check; the accompanying theorem asserts it.", ""),
    ("The objects of Robinson's appendix *Conversion of a linear generalized equation to reduced form*. Throughout,", "Throughout,"),
    (" (in the theorems $E=\\mathbb R^n$ with", " (for example $E=\\mathbb R^n$ with"),
    (", as on p. 58 of the paper", ""), ("(DEFINITION, p. 45, specialised to", "(specialised to"),
]

def phrases(text):
    for a, b in PHRASES: text = re.sub(r"\s+".join(map(re.escape, a.split(" "))), lambda _: b, text)
    return text

def strip(text):
    text = phrases(text)
    maths, cut, kept = [], [], []
    def hide(m): maths.append(m.group(0)); return f"\x00{len(maths) - 1}\x01"
    show = lambda s: re.sub("\x00(\\d+)\x01", lambda m: maths[int(m.group(1))], s)
    t = LABEL.sub(lambda m: f"**{m.group(1)}.** " if m.group(1) else "", text)
    t = MATH.sub(hide, t)
    # Join soft-wrapped lines so a sentence is never seen in halves. Display formulas stay on their own line.
    disp = lambda i: maths[int(i)].startswith(("$$", "\\["))
    edge = lambda l, pat: (m := re.search(pat, l.strip())) and disp(m.group(1))
    lines = []
    for l in t.split("\n"):
        if (lines and l.strip() and lines[-1].strip() and not re.match(r"\s*(?:[-*]|\d+\.)\s", l)
                and not edge(l, "^\x00(\\d+)\x01") and not edge(lines[-1], "\x00(\\d+)\x01[.,;]?$")):
            lines[-1] = lines[-1].rstrip() + " " + l.strip()
        else: lines.append(l)
    t = "\n".join(lines)
    first, out = True, []
    for line in t.split("\n"):
        lead = re.match(r"\s*(?:[-*]\s+|\d+\.\s+)?", line).group(0)
        body, res = line[len(lead):], []
        for s in SPLIT.split(body) if body else []:
            if REF.search(s):
                full = show(s)
                defines = (first or "$$" in full or ":=" in full or not re.search(r"[.!?][)*\"”]*$", s.strip())
                           or re.search(r"\*\*(?!Role|Formalization|Reconstruction|Members)[^*]+\*\*", s)
                           or re.match(r"(?:For|Let|Consider|Throughout)\b|[a-z]", s))  # lowercase: continues a formula
                if not defines:
                    cut.append(full); continue
                s = re.sub(r"\s*\([^()]*\)", lambda m: "" if REF.search(m.group(0)) else m.group(0), s)
                s = re.sub(r"(?<!\bof)(?<!\bby)(?<!\+)(?<!Proposition)\s*\[(?:prop|thm|lem|def|eq|sec|cor):[^\]]*\]", "", s)
                for a, b in FIXES: s = s.replace(a, b)
                if REF.search(s): kept.append(show(s))
            first = False
            res.append(s)
        if res: out.append(lead + " ".join(res))
        elif not body: out.append(line)
    return phrases(re.sub(r"\n{3,}", "\n\n", show("\n".join(out)))).strip(), cut, kept

def title(t):
    t = re.sub(r"\s*\([^()]*\)", lambda m: "" if REF.search(m.group(0)) else m.group(0), t)
    t = re.sub(r"^(?:Section|Definition) [\d.]+\s*[-–—:]\s*", "", t)
    return t[:1].upper() + t[1:]

if __name__ == "__main__":
    p = Path(__file__).with_name("data.js"); src = p.read_text()
    a, b = src.index("{"), src.rindex("}") + 1
    data = json.loads(src[a:b]); n = c = 0
    esc = json.dumps(data, indent=1, ensure_ascii=False) == src[a:b]
    assert esc or json.dumps(data, indent=1) == src[a:b], "data.js format changed"
    for d in data["defs"].values():
        if title(d["title"]) != d["title"]:
            print("TITLE", d["title"], "->", title(d["title"])); d["title"] = title(d["title"])
        for v in d["versions"]:
            new, cut, kept = strip(v["text"])
            if new == v["text"].strip(): 
                if not kept: continue
            else: n += 1
            c += len(cut)
            print(f"## {v['id']}  {len(v['text'])} -> {len(new)}")
            for k in kept: print("  STILL REFERS:", " ".join(k.split())[:230])
            if len(new) < 120 or re.match(r"(It|They|This|These|Its|Here)\b", new): print("  LOOK:", new[:300])
            v["text"] = new
    print(n, "explanations changed,", c, "sentences cut")
    if "--write" in sys.argv:
        p.write_text(src[:a] + json.dumps(data, indent=1, ensure_ascii=not esc) + src[b:])
