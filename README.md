# piano-sheet-music

A Claude Code skill that generates **engraver-quality** piano sheet music PDFs.

## Pipeline

```
music21  →  MusicXML  →  Verovio  →  SVG  →  PDF
```

Verovio is the same rendering engine used by IMSLP's score editor and produces output indistinguishable from hand-engraved music. Falls back to LilyPond (if on PATH) or ReportLab.

## Quick start

```bash
# Install dependencies
pip install music21 verovio svglib

# Generate Für Elise
python assets/generate.py --built-in fur_elise --output ~/fur_elise.pdf

# Generate Ode to Joy
python assets/generate.py --built-in ode_to_joy --output ~/ode_to_joy.pdf

# Render your own MusicXML
python assets/generate.py --musicxml my_piece.xml --output my_piece.pdf

# List built-in pieces
python assets/generate.py --list

# Show renderer status
python assets/generate.py --info
```

## Built-in pieces

| ID | Title | Composer |
|----|-------|----------|
| `fur_elise` | Für Elise (A-section, mm. 1-12) | L. van Beethoven |
| `ode_to_joy` | Ode to Joy (main theme) | L. van Beethoven |

## Adding a new piece

In `assets/generate.py`, add a builder function and register it in `BUILT_INS`:

```python
def _build_my_piece():
    import music21 as m21
    from music21 import stream, note, meter, key, clef, instrument, layout
    score = m21.stream.Score()
    # ... build your score ...
    return score

BUILT_INS["my_piece"] = _build_my_piece
```

## Renderer quality comparison

| Renderer | Quality | Dependencies |
|----------|---------|--------------|
| Verovio + svglib | ★★★★★ Engraver-grade | `pip install verovio svglib` |
| Verovio + cairosvg | ★★★★★ Engraver-grade | `pip install verovio cairosvg` + libcairo |
| LilyPond | ★★★★★ Publication-grade | [lilypond.org](https://lilypond.org) installer |
| ReportLab | ★★☆☆☆ Mechanical | always available |

## Claude Code skill

Place this directory under `~/.claude/skills/piano-sheet-music/`. Claude will automatically detect it and offer it when you ask for piano sheet music.

## License

MIT — Public Domain music content only.
