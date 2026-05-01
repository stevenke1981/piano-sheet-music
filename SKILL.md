---
name: piano-sheet-music
description: Generate professional-quality piano sheet music PDFs from a piece name or note description. Uses Verovio (engraver-quality) → SVG → PDF pipeline. Falls back to LilyPond or ReportLab if needed. Use when the user wants a printable piano score.
origin: local
---

# Piano Sheet Music Generator

Produce engraver-quality piano sheet music PDFs using the Verovio rendering engine.

## When to Activate

- user asks for piano sheet music, piano score, or 五線譜
- user wants a printable or downloadable score for a named piece
- user provides notes, melody, or chord progression to typeset
- user asks to transpose, arrange, or reformat existing notation

## Tool Requirements

```bash
pip install music21 verovio cairosvg
```

Verify with:
```bash
python -c "import verovio; print('verovio', verovio.__version__)"
```

## Rendering Pipeline (Quality Hierarchy)

1. **Verovio** (preferred) — engraver-quality SVG → PDF via cairosvg. Same engine as online music21 and IMSLP editors.
2. **LilyPond** — if `lilypond` is on PATH, generate `.ly` source and compile to PDF directly.
3. **ReportLab** — last resort; produces functional but mechanical-looking output.

Always try #1 first. Only fall back if an import fails.

## Workflow

### Step 1 — Clarify the piece

Ask (or infer from context):
- Piece name and composer
- Key signature and time signature
- Tempo marking
- Which section to engrave (full, A-section, first page, custom range)
- Output path (default: `~/Desktop/<piece-name>.pdf` or `~/`)

### Step 2 — Generate the score

Use `assets/generate.py`. Call it with a `PieceSpec` dict:

```python
spec = {
    "title": "Für Elise",
    "composer": "L. van Beethoven",
    "key": "a",          # lowercase = minor
    "time": "3/4",
    "tempo": 72,
    "tempo_text": "Poco moto",
    "measures": [        # list of (RH_notes, LH_notes) per measure
        # each note: {"pitch": "E5", "dur": 0.5} | {"rest": True, "dur": 1}
        ...
    ],
    "output": "~/fur_elise.pdf"
}
```

Or pass raw MusicXML directly to the renderer for maximum control.

### Step 3 — Render

```bash
python ~/.claude/skills/piano-sheet-music/assets/generate.py \
    --title "Für Elise" \
    --composer "L. van Beethoven" \
    --built-in fur_elise \
    --output ~/fur_elise.pdf
```

Built-in pieces: `fur_elise`, `ode_to_joy`, `moonlight`, `minuet_g`.

For a custom piece, pass `--musicxml path/to/score.xml`.

### Step 4 — Verify & deliver

- Open the PDF to confirm it renders correctly.
- Report the output path to the user.
- If quality looks mechanical, check that `verovio` is imported (not falling back to reportlab).

## Input Formats Accepted

| Format | How to handle |
|--------|--------------|
| Named piece | Use built-in library in `generate.py` |
| ABC notation | Convert via `music21.converter.parse(abc_str, format='abc')` |
| MusicXML | Pass directly to Verovio |
| Note list (pitch+duration) | Build `music21.stream.Score` programmatically |
| User humming/description | Ask user to confirm notes before generating |

## Quality Tips

- Verovio auto-spaces notes using Gourlay's algorithm — do not manually adjust x-spacing.
- Set `pageMarginLeft`, `pageMarginRight` to ~100–150 for A4 portrait.
- Use `spacingLinear` and `spacingNonLinear` verovio options to tune density.
- For grand staff piano: use `music21.instrument.Piano()` and two `Part` objects joined by a `StaffGroup`.

## Common Pitfalls

- `music21` renders accidentals based on the key — specify key signature correctly so D# in Am doesn't show a redundant sharp.
- Verovio `loadFile()` not `loadData()` — pass a file path, not raw bytes.
- CairoSVG needs the SVG viewBox to be set; Verovio always sets it correctly.
- On Windows, use `os.path.expanduser("~")` for paths — do not hard-code `C:\Users\...`.

## Output Format

Return to the user:
- Absolute path of the generated PDF
- Piece metadata (title, key, measures count)
- Renderer used (Verovio / LilyPond / ReportLab)
- Any warnings about missing accidentals or layout issues

## Related Skills

- `manim-video` — if the user wants an animated score playback
- `nutrient-document-processing` — if the user needs to merge the score into a larger PDF
