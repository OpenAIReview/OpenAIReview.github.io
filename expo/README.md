# OpenExposition

A page for rating natural-language explanations of [Prove2me](https://prove2.me) definitions. Readers see two explanations of the same definition and pick the clearer one. If several papers formalize it, each explanation appears with its own Lean.

This file describes how the explanations on the cards were chosen, cleaned and ordered. Counts are as of 23 December 2026.

## At a glance

| | |
|---|---|
| Definitions on the page | 66 |
| Explanations on their cards | 249 |
| Written by Prove2me authors | 147 |
| Written by Claude | 102 |

`data.js` holds 10 more definitions with one explanation each. They have nothing to compare, so the page leaves them out.

## Where the definitions come from

All Lean and all author explanations come from [prove2me/formalpedia](https://github.com/prove2me/formalpedia), Prove2me's public library. There are three groups:

1. **Prove2me's review list.** The site ranks 492 definitions for review (`p2m_review_list.json`, fetched 18 December 2026). We use the top 30, except ranks 19 (a list of assumptions) and 30 (a bundle of many definitions). Rank 27 appears in the third group.
2. **Concepts many papers formalize**, such as Shannon entropy, Markov chains and Nash equilibrium. We picked these by hand.
3. **Definitions used in a proof**: 28 from one proof path for the Riemann hypothesis and a few from textbook theorems in convex and linear optimization.

## How each definition gets several explanations

**Other papers' versions.** We searched Formalpedia for other formalizations of the same object. Claude Sonnet compared each candidate with the first formalization and labeled it `same`, `special_case`, `variant` or `different`. Only `same` and `special_case` are kept (`judge.json`). For ranks 11–30, the accepted duplicates and the reasons are in `p2m_duplicates_11_30.json`.

**Written versions.** If no other paper's version was kept (34 definitions), Claude wrote three more explanations (`generated.json`):

- **Formal first**: the exact definition, then what it means.
- **Intuition first**: the idea, then the definition.
- **Equivalent form** (28 definitions): the same object defined another way, as a different paper might. Where no natural equivalent exists (6 definitions), this is **Step by step**: the definition built up in numbered steps.

Each must stand on its own, without pointing to a proof, file or paper. Claude Sonnet wrote most of the formal and intuition versions and Claude Opus wrote the rest. Separate Claude checks compared all of them with the Lean, and the errors they found were fixed. For the eight definitions added last (ranks 12, 13, 21–25 and 28), the corrected texts were checked again. For the earlier 26, they were not.

**When the Lean is shown.** Explanations from different papers each show their own Lean. The 34 definitions with written versions have only one Lean, and an equivalent form may not match it line by line, so the page shows no Lean for any of their cards and says so.

A definition needs at least two explanations to appear.

**Prompts and script.** `model_steps.py` runs the three steps that use Claude: `judge` (label a candidate duplicate), `write` (three explanations) and `check` (label each text `matches_lean` and `self_contained` with a reason, fix it, and check again). The prompts are in `prompts/`. They were written after the current data was made, in Claude Code sessions whose exact prompts were not saved, so they reproduce the method and not the exact texts. Finding candidate duplicates is still done by searching Formalpedia by hand.

## How the text is cleaned

- **Formalization notes.** The author's closing "Formalization Note" is removed, along with file headers and imports in the Lean.
- **Outside references.** `strip_refs.py` uses string matching to remove sentences that point outside the explanation: theorem, section, equation and page numbers, "the paper", Lean file names. If the sentence carries the definition itself, only the reference is cut. Titles are cleaned the same way.

The second step changed 109 author explanations and cut 94 sentences. Otherwise the authors' wording is unchanged, and short explanations are kept for voters to judge.

Known limits:

- String matching cannot tell commentary from content. Claude reviewed the cuts, and `PHRASES` in the script protects or fixes the exceptions. Read the cuts again after adding definitions.
- It does not find symbols that are used but never defined.
- Some `Zeta23_*` and `MasulloRH_*` explanations still mention their source, because the reference is part of the definition.

## How definitions are ordered

Each definition gets four scores from 0 to 1, and the list is sorted by their average (`levels()` in `app.js`):

| Score | Higher when |
|---|---|
| Ease | the explanations and Lean are short (the Lean counts even when it isn't shown) |
| Significance | it ranks high on Prove2me's review list. Unranked concepts get 0.6 and definitions from a proof get 0.3 |
| Variance | the explanations differ more in wording and length |
| Standalone | more of its explanations make sense without the source paper |

The standalone score comes from an earlier Claude Sonnet check (`selfcontained.json`), made before the references were removed. Explanations it never covered count as passing, including all the written versions. It affects only the order and hides nothing.

Ease and variance are computed from the text, so editing explanations can change the order.

Math areas for the main list are assigned by hand (`AREAS` in `add_review_defs.py`), because Prove2me's tags are uneven.

## Adding a definition

The script needs [uv](https://docs.astral.sh/uv/) and access to the Claude API:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run expo/model_steps.py judge <target> <candidate>...
uv run expo/model_steps.py write <definition>   # if no candidate is the same object
uv run expo/model_steps.py check <definition>
```

A definition is its path in formalpedia, or its name if it is listed in `p2m_duplicates_11_30.json`. Add `--dry-run` to see a request without sending it. `judge` uses Claude Sonnet, and `write` and `check` use Claude Opus. If a model declines a request, the API may answer with another model, and the script says so.

For a review-list definition, add it to `p2m_duplicates_11_30.json` and give it an area in `AREAS`. Then rebuild.

## Rebuilding the data

Run from the repository root, in this order:

```bash
python3 expo/build_data.py <snapshot>   # base data; overwrites data.js
python3 expo/add_review_defs.py         # adds review-list ranks 11-30, ranks and math areas
python3 expo/strip_refs.py              # previews which explanations change
python3 expo/strip_refs.py --write      # applies the cleaning
```

`<snapshot>` is a local folder with `meta.json` and `defs/*.lean`, taken from formalpedia. It is not in this repository. To add to the current data, skip the first command.

Then change the `?v=` number on the `data.js` and `app.js` script tags in `index.html`, or browsers will keep the old files.

## Votes

Votes are stored only in each reader's browser (`localStorage`). They are not sent to a server.
