# DESS: ARR Long Paper — Compilation Guide

## Quick Build

```bash
cd DESS/Research/NewPaper/
pdflatex main
bibtex main
pdflatex main
pdflatex main
```

The triple `pdflatex` pass resolves all cross-references and citation links. Output: `main.pdf`.

## Requirements

- A TeX distribution with `pdflatex` and `bibtex` (e.g., TeX Live 2023+, MiKTeX)
- ACL 2023 style files: `acl2023.sty`, `acl_natbib.bst` (included in this directory)

## Pre-Submission Checklist

1. **Citation check** — Compile and grep the log for unresolved citations:
   ```bash
   grep "Citation.*undefined" main.log
   ```
   There should be zero matches. Any `[?]` in the PDF indicates a missing `.bib` entry.

2. **Word count (abstract ≤ 250 words)** — Verify with:
   ```bash
   texcount -inc -sub=section main.tex | head -20
   ```
   Or manually count words in `sections/abstract.tex`.

3. **Page limit** — Main body (Sections 1–8, excluding References, Limitations, Ethics, Appendix) must fit within 8 pages. Check the compiled PDF visually.

4. **Anonymity** — Ensure no author names or affiliations appear:
   ```bash
   grep -ri "your-name\|your-university\|your-email" sections/*.tex main.tex
   ```
   The `\author{}` field in `main.tex` should read `Anonymous ARR Submission`.

5. **Bibliography completeness** — Every `\cite`, `\citet`, `\citep` key must have a matching entry in `references.bib`.

6. **Figures** — Confirm all files referenced by `\includegraphics` exist in `figures/`.

## Clean Build

Remove intermediate files and rebuild from scratch:

```bash
rm -f main.aux main.bbl main.blg main.log main.out main.pdf
pdflatex main && bibtex main && pdflatex main && pdflatex main
```
