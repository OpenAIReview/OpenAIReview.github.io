# OpenExposition

A page for rating natural-language explanations of [Prove2me](https://prove2.me) definitions. Readers see two explanations of the same definition, each with its Lean, and pick the clearer one.

This file describes how the explanations on the cards were chosen, cleaned and ordered. Counts are as of 22 December 2026.

## At a glance

| | |
|---|---|
| Definitions on the page | 58 |
| Explanations on their cards | 230 |
| Written by Prove2me authors | 139 |
| Written by Claude Sonnet | 91 |

`data.js` holds 10 more definitions with one explanation each. They have nothing to compare, so the page leaves them out.

## Where the definitions come from

All Lean and all author explanations come from [prove2me/formalpedia](https://github.com/prove2me/formalpedia), Prove2me's public library. There are three groups:

1. **Prove2me's review list.** The site ranks 492 definitions for review (`p2m_review_list.json`, fetched 18 December 2026). We use the top 10, plus those ranked 11–30 that turned out to have duplicates (9 of 20).
2. **Concepts many papers formalize**, such as Shannon entropy, Markov chains and Nash equilibrium. We picked these by hand.
3. **Definitions used in a proof**: 28 from one proof path for the Riemann hypothesis and a few from textbook theorems in convex and linear optimization.

## How each definition gets several explanations

**Other papers' versions.** We searched Formalpedia for other formalizations of the same object. Claude Sonnet compared each candidate with the first formalization and labeled it `same`, `special_case`, `variant` or `different`. Only `same` and `special_case` are kept (`judge.json`). For ranks 11–30, the accepted duplicates and the reasons are in `p2m_duplicates_11_30.json`.

**Written versions.** If no other paper's version was kept, Claude Sonnet wrote up to four explanations from the Lean: formal first, intuition first, example first, and role in the proof. Each was checked against the Lean separately, and the 9 of 104 that did not match were dropped (`generated.json`).

A definition needs at least two explanations to appear.

## How the text is cleaned

- **Formalization notes.** The author's closing "Formalization Note" is removed, along with file headers and imports in the Lean.
- **Outside references.** `strip_refs.py` uses string matching to remove sentences that point outside the explanation: theorem, section, equation and page numbers, "the paper", Lean file names. If the sentence carries the definition itself, only the reference is cut. Titles are cleaned the same way.

The second step changed 116 explanations and cut 101 sentences. Otherwise the authors' wording is unchanged, and short explanations are kept for voters to judge.

Known limits:

- String matching cannot tell commentary from content. Claude reviewed the cuts, and `PHRASES` in the script protects or fixes the exceptions. Read the cuts again after adding definitions.
- It does not find symbols that are used but never defined.
- Some `Zeta23_*` and `MasulloRH_*` explanations still mention their source, because the reference is part of the definition.

## How definitions are ordered

Each definition gets four scores from 0 to 1, and the list is sorted by their average (`levels()` in `app.js`):

| Score | Higher when |
|---|---|
| Ease | the explanations and Lean are short |
| Significance | it ranks high on Prove2me's review list. Unranked concepts get 0.6 and definitions from a proof get 0.3 |
| Variance | the explanations differ more in wording and length |
| Standalone | more of its explanations make sense without the source paper |

The standalone score comes from an earlier Claude Sonnet check (`selfcontained.json`), made before the references were removed. Explanations it never covered count as passing. It affects only the order and hides nothing.

Ease and variance are computed from the text, so editing explanations can change the order.

Math areas for the main list are assigned by hand (`AREAS` in `add_review_defs.py`), because Prove2me's tags are uneven.

## Rebuilding the data

Run from the repository root, in this order:

```bash
python3 expo/build_data.py <snapshot>   # base data; overwrites data.js
python3 expo/add_review_defs.py         # adds ranks 11-30, ranks and math areas
python3 expo/strip_refs.py              # previews which explanations change
python3 expo/strip_refs.py --write      # applies the cleaning
```

`<snapshot>` is a local folder with `meta.json` and `defs/*.lean`, taken from formalpedia. It is not in this repository. To add to the current data, skip the first command.

Then change the `?v=` number on the `data.js` and `app.js` script tags in `index.html`, or browsers will keep the old files.

## Votes

Votes are stored only in each reader's browser (`localStorage`). They are not sent to a server.
