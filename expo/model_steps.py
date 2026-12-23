# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2", "pydantic>=2"]
# ///
"""The steps that call Claude: judge duplicates, write explanations, check them.

    uv run expo/model_steps.py judge TARGET CANDIDATE...   # label each candidate against the target
    uv run expo/model_steps.py write DEF...                # three explanations each -> generated.json
    uv run expo/model_steps.py check DEF...                # check, fix, recheck -> generated.json

A definition is a path in prove2me/formalpedia (envs/.../Def_X.lean), or a name that is listed in
p2m_duplicates_11_30.json or already in .formalpedia_cache. The prompts are in prompts/. Add
--dry-run to print a request without sending it, and --model to change the model.

judge writes to p2m_duplicates_11_30.json if the target is listed there, otherwise to judge.json.
write replaces a definition's texts only with --force and marks new ones "unchecked"; check marks
them "ok" or "failed". Only "ok" texts reach the page.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel, ValidationError

sys.path.insert(0, str(Path(__file__).parent))
from add_review_defs import CACHE, HERE, fetch, version

MODELS = {"judge": "claude-sonnet-5-6", "write": "claude-opus-5-6", "check": "claude-opus-5-6"}
AUTHOR = {"claude-sonnet-5-6": "Claude Sonnet", "claude-opus-5-6": "Claude Opus"}
ROUNDS = 3  # checks per text: the first one, then a recheck after each fix
DUPLICATES, JUDGE, GENERATED = (HERE / f for f in ("p2m_duplicates_11_30.json", "judge.json", "generated.json"))


class Verdict(BaseModel):
    reason: str
    label: Literal["same", "special_case", "variant", "different"]


class Written(BaseModel):
    title: str
    formal: str
    intuition: str
    third_angle: Literal["equivalent", "steps"]
    third: str


class Check(BaseModel):
    angle: Literal["formal", "intuition", "equivalent", "steps"]
    matches_lean_reason: str
    matches_lean: bool
    self_contained_reason: str
    self_contained: bool
    fixed: str


class Checks(BaseModel):
    checks: list[Check]


def load(f):
    return json.loads(f.read_text()) if f.exists() else {}


def save(f, data):
    f.write_text(json.dumps(data, indent=1, ensure_ascii=False))


def path_of(d):
    if "/" in d:
        return d
    for t in load(DUPLICATES).values():
        if t["name"] == d:
            return t["path"]
    hits = list(CACHE.glob(f"*__Def_{d}.lean"))
    if len(hits) != 1:
        sys.exit(f"{d}: give its path in prove2me/formalpedia instead of its name")
    return hits[0].name.replace("__Definitions__hex_", "/Definitions/hex_").replace("__hex_", "/hex_") \
        .replace("envs__", "envs/").replace("__Def_", "/Def_")


def imports(path, seen):
    """The Lean of every project file that `path` imports, directly or not."""
    out = []
    for m in re.findall(r"^import (Definitions\.\S+)", fetch(path), re.M):
        p = path.split("Definitions/")[0] + m.replace(".", "/") + ".lean"
        if p not in seen:
            seen.add(p)
            out += imports(p, seen) + [version(p)["lean"]]
    return out


def describe(path, tag="definition"):
    v = version(path)
    deps = "\n\n".join(imports(path, {path}))
    return (f"<{tag}>\n<title>{v['context']}</title>\n<statement>\n{v['text']}\n</statement>\n<lean>\n{v['lean']}\n</lean>\n"
            + (f"<imported_lean>\n{deps}\n</imported_lean>\n" if deps else "") + f"</{tag}>")


def ask(step, content, shape, args):
    model = args.model or MODELS[step]
    system = (HERE / "prompts" / f"{step}.txt").read_text()
    if args.dry_run:
        print(f"--- {model}\n--- system\n{system}\n--- user\n{content}\n")
        return None
    for attempt in range(2):  # the output can miss the schema; sending it again can succeed
        try:
            with anthropic.Anthropic().beta.messages.stream(
                model=model, max_tokens=64000, system=system,
                messages=[{"role": "user", "content": content}],
                thinking={"type": "adaptive"}, output_config={"effort": "high"}, output_format=shape,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            ) as stream:
                r = stream.get_final_message()
        except ValidationError:
            continue
        if r.stop_reason == "end_turn" and r.parsed_output:
            if r.model != model:
                print(f"  note: answered by {r.model}")
            return r.parsed_output, r.model
        if r.stop_reason != "schema_enforcement_failed":
            sys.exit(f"{step}: no usable answer ({r.stop_reason})")
    sys.exit(f"{step}: the answer did not match the schema twice")


def judge(args):
    if len(args.defs) < 2:
        sys.exit("judge needs a target and at least one candidate")
    target, *cands = map(path_of, args.defs)
    name = version(target)["leanName"]
    for c in cands:
        v = version(c)
        got = ask("judge", describe(target, "target") + "\n\n" + describe(c, "candidate"), Verdict, args)
        if not got:
            continue
        ans = got[0]
        print(f"{v['leanName']}: {ans.label}: {ans.reason}")
        dup = load(DUPLICATES)
        listed = next((t for t in dup.values() if t["name"] == name), None)
        if listed:
            for key in ("duplicates", "near_misses"):
                listed[key] = [x for x in listed.get(key, []) if x["name"] != v["leanName"]]
            if ans.label in ("same", "special_case"):
                listed["duplicates"].append({"id": v["url"].rsplit("/", 1)[-1], "name": v["leanName"],
                                             "why": ans.reason, "path": c, "author": v["author"]})
            else:
                listed["near_misses"].append({"name": v["leanName"], "why": ans.reason})
            save(DUPLICATES, dup)
        else:
            labels = load(JUDGE)
            labels.setdefault(name, {})[v["leanName"]] = {"label": ans.label, "reason": ans.reason}
            save(JUDGE, labels)


def write(args):
    for path in map(path_of, args.defs):
        name = version(path)["leanName"]
        if name in load(GENERATED) and not args.force:
            print(f"{name}: already written, use --force to replace")
            continue
        got = ask("write", describe(path), Written, args)
        if not got:
            continue
        ans, model = got
        gen = load(GENERATED)
        gen[name] = [{"angle": a, "author": AUTHOR.get(model, model), "text": t.strip(), "check": "unchecked",
                      "origin": "Written for this definition"}
                     for a, t in (("formal", ans.formal), ("intuition", ans.intuition), (ans.third_angle, ans.third))]
        save(GENERATED, gen)
        print(f"{name}: written. Suggested title: {ans.title}")


def check(args):
    for path in map(path_of, args.defs):
        name = version(path)["leanName"]
        texts = load(GENERATED).get(name) or sys.exit(f"{name}: nothing written yet")
        todo = {t["angle"] for t in texts}
        for n in range(1, ROUNDS + 1):
            body = "\n\n".join(f'<explanation angle="{t["angle"]}">\n{t["text"]}\n</explanation>'
                               for t in texts if t["angle"] in todo)
            got = ask("check", describe(path) + "\n\n" + body, Checks, args)
            if not got:
                break
            found = {c.angle: c for c in got[0].checks}
            if set(found) != todo:
                sys.exit(f"{name}: the check covered {sorted(found)} instead of {sorted(todo)}")
            for t in texts:
                if t["angle"] not in todo:
                    continue
                c = found[t["angle"]]
                good = c.matches_lean and c.self_contained
                t["check"] = "ok" if good else "failed"
                t["labels"] = {"matches_lean": c.matches_lean, "matches_lean_reason": c.matches_lean_reason,
                               "self_contained": c.self_contained, "self_contained_reason": c.self_contained_reason}
                print(f"{name} {t['angle']}, check {n}: {t['check']}")
                if good:
                    todo.discard(t["angle"])
                elif c.fixed.strip() and n < ROUNDS:  # a fix is never accepted without a recheck
                    t["text"] = c.fixed.strip()
            gen = load(GENERATED)
            gen[name] = texts
            save(GENERATED, gen)
            if not todo:
                break


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["judge", "write", "check"])
    p.add_argument("defs", nargs="+")
    p.add_argument("--model")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    {"judge": judge, "write": write, "check": check}[a.step](a)
