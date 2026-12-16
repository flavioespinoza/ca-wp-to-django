# How We Used Gemini

**File:** `docs/gemini/DOC__ca-wp-to-django--how-we-used-gemini--2026-12-12.md`

v1.0.2 | Tue Dec 15 2026 - 06:09 AM (MST)

The Gemini models (Gemini 4 Neon, Hydrogen, and Carbon) worked in bundles: one slice of the challenge's source files per run, each with its own prompt. Their answers were leads only. Only Neon's leads were proved on the running WordPress stack, by the Docker operator lanes; the Hydrogen and Carbon leads were scored against the record, and none of them counts as a finding. Every prompt is shown word for word on the pages below, so a reviewer sees exactly how each model was briefed.

Neon ran in the Gemini app, which was more cost-effective for a by-hand review. Hydrogen and Carbon ran through the Antigravity command line in read-only plan mode, each on one bundle of files.



- **`A`**: [Neon](DOC__ca-wp-to-django--gemini-bundle--neon--2026-12-12.md) -- no prompt file was saved; the record is quoted on the page.
- **`B`**: [Hydrogen, Front End](DOC__ca-wp-to-django--gemini-bundle--hydrogen-front-end--2026-12-12.md) -- the `<BrandList />` and SCSS bundle.
- **`C`**: [Hydrogen, Data And Schema](DOC__ca-wp-to-django--gemini-bundle--hydrogen-data-schema--2026-12-12.md) -- the data and schema bundle.
- **`D`**: [Carbon, Data And Schema](DOC__ca-wp-to-django--gemini-bundle--carbon-data-schema--2026-12-12.md) -- the same data and schema prompt, given to Carbon.
- **`E`**: [Hydrogen, The Theme's Stylesheet](DOC__ca-wp-to-django--gemini-bundle--hydrogen-theme-css-audit--2026-12-15.md) -- an audit of `reference/theme.css`, added on Dec 15 2026 with what we checked. Hydrogen also wrote the SCSS tree our theme layer starts from.
