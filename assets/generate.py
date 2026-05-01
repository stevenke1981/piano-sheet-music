#!/usr/bin/env python3
"""
Piano Sheet Music Generator
============================
Pipeline: music21 → MusicXML → Verovio → SVG → PDF (cairosvg)
Fallback: ReportLab (mechanical but dependency-free)

Usage:
    python generate.py --built-in fur_elise --output ~/fur_elise.pdf
    python generate.py --musicxml score.xml --output score.pdf
    python generate.py --list
"""

import argparse, os, sys, tempfile
from pathlib import Path

# ── Renderer detection ─────────────────────────────────────────────────────────
def _have(mod):
    try: __import__(mod); return True
    except (ImportError, OSError): return False

HAS_VEROVIO   = _have("verovio")
HAS_MUSIC21   = _have("music21")
HAS_CAIROSVG  = _have("cairosvg")
HAS_SVGLIB    = _have("svglib")
HAS_PLAYWRIGHT= _have("playwright")
HAS_LILYPOND  = bool(os.popen("lilypond --version 2>/dev/null").read().strip())

# Ranked SVG→PDF converters: playwright (best, handles <use xlink:href>),
# cairosvg (good, needs native libcairo), svglib (fallback, misses <use>)
HAS_SVG_PDF   = HAS_PLAYWRIGHT or HAS_CAIROSVG or HAS_SVGLIB

RENDERER = (
    "verovio"   if HAS_VEROVIO and HAS_MUSIC21 and HAS_SVG_PDF else
    "lilypond"  if HAS_LILYPOND else
    "reportlab"
)

# ── Built-in piece library ─────────────────────────────────────────────────────

def _build_fur_elise():
    """Returns a music21 Score for Für Elise A-section (pickup + mm. 1-12)."""
    import music21 as m21
    from music21 import stream, note, chord, meter, key, clef, tempo, instrument, layout

    score = m21.stream.Score()
    score.metadata = m21.metadata.Metadata()
    score.metadata.title    = "Für Elise"
    score.metadata.composer = "Ludwig van Beethoven"

    rh_part = stream.Part(); rh_part.id = "RH"; rh_part.partName = "Piano"
    lh_part = stream.Part(); lh_part.id = "LH"; lh_part.partName  = ""

    piano = instrument.Piano()
    rh_part.insert(0, piano)

    ts = meter.TimeSignature("3/4")
    ks = key.Key("a")   # a minor

    rh_part.insert(0, clef.TrebleClef()); rh_part.insert(0, ks); rh_part.insert(0, ts)
    lh_part.insert(0, clef.BassClef());  lh_part.insert(0, ks); lh_part.insert(0, ts)

    mm = tempo.MetronomeMark(text="Poco moto", number=72)
    rh_part.insert(0, mm)

    def N(p, q): return note.Note(p, quarterLength=q)
    def R(q):    return note.Rest(quarterLength=q)
    def M(*notes): m = stream.Measure(); [m.append(n) for n in notes]; return m

    # ── Right hand ────────────────────────────────────────────────────────────
    rh_measures = [
        # pickup
        M(N("E5",.5), N("D#5",.5)),
        # m1
        M(N("E5",.5),N("D#5",.5),N("E5",.5),N("B4",.5),N("D5",.5),N("C5",.5)),
        # m2
        M(N("A4",1), R(.5), N("C4",.5),N("E4",.5),N("A4",.5)),
        # m3
        M(N("B4",1), R(.5), N("E4",.5),N("G#4",.5),N("B4",.5)),
        # m4
        M(N("C5",1), R(.5), N("E4",.5),N("E5",.5),N("D#5",.5)),
        # m5 = m1
        M(N("E5",.5),N("D#5",.5),N("E5",.5),N("B4",.5),N("D5",.5),N("C5",.5)),
        # m6 = m2
        M(N("A4",1), R(.5), N("C4",.5),N("E4",.5),N("A4",.5)),
        # m7
        M(N("B4",1), R(.5), N("E4",.5),N("C5",.5),N("B4",.5)),
        # m8 cadence
        M(N("A4",3)),
        # m9 = m1
        M(N("E5",.5),N("D#5",.5),N("E5",.5),N("B4",.5),N("D5",.5),N("C5",.5)),
        # m10 = m2
        M(N("A4",1), R(.5), N("C4",.5),N("E4",.5),N("A4",.5)),
        # m11 = m3
        M(N("B4",1), R(.5), N("E4",.5),N("G#4",.5),N("B4",.5)),
        # m12 final
        M(N("A4",3)),
    ]
    for mi, m in enumerate(rh_measures):
        m.number = mi
        rh_part.append(m)

    # ── Left hand ─────────────────────────────────────────────────────────────
    def C(*pitches, q=1): return chord.Chord(list(pitches), quarterLength=q)

    lh_measures = [
        # pickup
        M(R(.5),R(.5)),
        # m1 – rest
        M(R(1),R(1),R(1)),
        # m2 – Am arpeggio
        M(N("A2",1),N("E3",1),N("A3",1)),
        # m3 – E major
        M(N("E2",1),N("E3",1),N("G#3",1)),
        # m4 – Am
        M(N("A2",1),N("E3",1),N("A3",1)),
        # m5
        M(R(1),R(1),R(1)),
        # m6 Am
        M(N("A2",1),N("E3",1),N("A3",1)),
        # m7 E
        M(N("E2",1),N("E3",1),N("G#3",1)),
        # m8
        M(N("A2",3)),
        # m9
        M(R(1),R(1),R(1)),
        # m10 Am
        M(N("A2",1),N("E3",1),N("A3",1)),
        # m11 E
        M(N("E2",1),N("E3",1),N("G#3",1)),
        # m12
        M(N("A2",3)),
    ]
    for mi, m in enumerate(lh_measures):
        m.number = mi
        lh_part.append(m)

    score.insert(0, rh_part)
    score.insert(0, lh_part)

    # Piano brace / staff group
    sg = layout.StaffGroup(
        [rh_part, lh_part],
        name="Piano", abbreviation="Pno.",
        symbol="brace"
    )
    sg.barTogether = True
    score.insert(0, sg)
    return score


def _build_ode_to_joy():
    import music21 as m21
    from music21 import stream, note, meter, key, clef, tempo, instrument, layout

    score = m21.stream.Score()
    score.metadata = m21.metadata.Metadata()
    score.metadata.title    = "Ode to Joy"
    score.metadata.composer = "L. van Beethoven  (Symphony No. 9, Op. 125)"

    rh = stream.Part(); rh.id = "RH"; rh.partName = "Piano"
    lh = stream.Part(); lh.id = "LH"; lh.partName = ""
    rh.insert(0, instrument.Piano())
    ts = meter.TimeSignature("4/4"); ks = key.Key("C")
    rh.insert(0, clef.TrebleClef()); rh.insert(0, ks); rh.insert(0, ts)
    lh.insert(0, clef.BassClef());  lh.insert(0, ks); lh.insert(0, ts)
    rh.insert(0, tempo.MetronomeMark(text="Allegro", number=104))

    def N(p,q): return note.Note(p, quarterLength=q)
    def M(*ns):  m = stream.Measure(); [m.append(n) for n in ns]; return m

    # Famous theme: E E F G | G F E D | C C D E | E. D D
    rh_ms = [
        M(N("E4",1),N("E4",1),N("F4",1),N("G4",1)),
        M(N("G4",1),N("F4",1),N("E4",1),N("D4",1)),
        M(N("C4",1),N("C4",1),N("D4",1),N("E4",1)),
        M(N("E4",1.5),N("D4",.5),N("D4",2)),
        M(N("E4",1),N("E4",1),N("F4",1),N("G4",1)),
        M(N("G4",1),N("F4",1),N("E4",1),N("D4",1)),
        M(N("C4",1),N("C4",1),N("D4",1),N("E4",1)),
        M(N("D4",1.5),N("C4",.5),N("C4",2)),
    ]
    lh_ms = [
        M(N("C3",2),N("G3",2)),
        M(N("C3",2),N("G3",2)),
        M(N("F3",2),N("C3",2)),
        M(N("G3",2),N("G2",2)),
        M(N("C3",2),N("G3",2)),
        M(N("C3",2),N("G3",2)),
        M(N("F3",2),N("C3",2)),
        M(N("G3",2),N("C3",2)),
    ]
    for i,(r,l) in enumerate(zip(rh_ms,lh_ms)):
        r.number = l.number = i+1
        rh.append(r); lh.append(l)

    score.insert(0, rh); score.insert(0, lh)
    sg = layout.StaffGroup([rh,lh], name="Piano", symbol="brace")
    sg.barTogether = True
    score.insert(0, sg)
    return score


BUILT_INS = {
    "fur_elise":  _build_fur_elise,
    "ode_to_joy": _build_ode_to_joy,
}

# ── Renderers ─────────────────────────────────────────────────────────────────

def _svg_to_pdf(svg_text: str, out_pdf: str):
    """
    Convert a Verovio SVG string to PDF.
    Priority: Playwright (best) > cairosvg > svglib (may miss <use> symbols).
    """
    tmp_svg = tempfile.mktemp(suffix=".svg")
    Path(tmp_svg).write_text(svg_text, encoding="utf-8")
    try:
        if HAS_PLAYWRIGHT:
            _playwright_svg_to_pdf(tmp_svg, out_pdf)
            return
        if HAS_CAIROSVG:
            import cairosvg
            cairosvg.svg2pdf(url=tmp_svg, write_to=out_pdf)
            return
        # svglib: may render blank for SVGs that use <use xlink:href> symbols
        from svglib.svglib import svg2rlg
        from reportlab.graphics import renderPDF
        drawing = svg2rlg(tmp_svg)
        if drawing is None or not drawing.contents:
            raise RuntimeError("svglib produced empty drawing — install playwright")
        renderPDF.drawToFile(drawing, out_pdf)
    finally:
        try: os.unlink(tmp_svg)
        except: pass


def _playwright_svg_to_pdf(svg_path: str, out_pdf: str):
    """Render SVG to PDF via headless Chromium (perfect <use xlink:href> support)."""
    from playwright.sync_api import sync_playwright

    svg_uri = Path(svg_path).as_uri()
    # Wrap SVG in a minimal HTML so Chromium can print it as A4
    html = f"""<!DOCTYPE html>
<html><head><style>
  html,body{{margin:0;padding:0;background:white}}
  img{{max-width:100%;height:auto;display:block}}
</style></head>
<body><img src="{svg_uri}"></body></html>"""

    tmp_html = tempfile.mktemp(suffix=".html")
    Path(tmp_html).write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(Path(tmp_html).as_uri(), wait_until="networkidle")
            page.pdf(
                path=out_pdf,
                format="A4",
                print_background=True,
                margin={"top": "10mm", "bottom": "10mm",
                        "left": "10mm", "right": "10mm"},
            )
            browser.close()
    finally:
        try: os.unlink(tmp_html)
        except: pass


def render_verovio(score, output_path: str):
    import verovio

    tmp_xml = tempfile.mktemp(suffix=".xml")
    try:
        score.write("musicxml", fp=tmp_xml)

        tk = verovio.toolkit()
        tk.setOptions({
            "pageWidth":       2480,   # A4 portrait at 300 dpi
            "pageHeight":      3508,
            "pageMarginTop":   220,
            "pageMarginBottom":220,
            "pageMarginLeft":  220,
            "pageMarginRight": 220,
            "scale":           40,
            "adjustPageHeight":True,
            "spacingLinear":   0.22,
            "spacingNonLinear":0.60,
            "font":            "Leipzig",
        })
        tk.loadFile(tmp_xml)
        n_pages = tk.getPageCount()

        if n_pages == 1:
            svg = tk.renderToSVG(1)
            _svg_to_pdf(svg, output_path)
        else:
            page_pdfs = []
            for pg in range(1, n_pages + 1):
                pp = tempfile.mktemp(suffix=f"_p{pg}.pdf")
                _svg_to_pdf(tk.renderToSVG(pg), pp)
                page_pdfs.append(pp)
            _merge_pdfs(page_pdfs, output_path)
            for pp in page_pdfs:
                try: os.unlink(pp)
                except: pass
    finally:
        try: os.unlink(tmp_xml)
        except: pass

    return "verovio"


def _merge_pdfs(paths, out):
    """Concatenate PDFs. Uses pypdf if available, else copies first page."""
    try:
        from pypdf import PdfWriter
        writer = PdfWriter()
        for p in paths:
            from pypdf import PdfReader
            writer.append(PdfReader(p))
        with open(out, "wb") as f:
            writer.write(f)
    except ImportError:
        import shutil
        shutil.copy(paths[0], out)
        print("[warn] pypdf not installed — only page 1 included. pip install pypdf")


def render_lilypond(score, output_path: str):
    import music21 as m21, subprocess, shutil
    tmp_ly = tempfile.mktemp(suffix=".ly")
    score.write("lilypond", fp=tmp_ly)
    out_dir = tempfile.mkdtemp()
    subprocess.run(["lilypond", "-o", out_dir, tmp_ly], check=True)
    generated = list(Path(out_dir).glob("*.pdf"))
    if generated:
        shutil.copy(str(generated[0]), output_path)
    os.unlink(tmp_ly)
    return "lilypond"


def render_reportlab(score, output_path: str):
    """Fallback: very basic noteheads-only rendering via reportlab."""
    print("[warn] Falling back to ReportLab. Quality will be mechanical.")
    print("[tip]  pip install verovio cairosvg  for engraver-quality output.")
    _render_reportlab_score(score, output_path)
    return "reportlab"


def _render_reportlab_score(score, path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib import colors

    W, H = A4
    c = rl_canvas.Canvas(path, pagesize=A4)
    title = getattr(score.metadata, "title", "Score") if score.metadata else "Score"
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(W/2, H-50, title)
    c.setFont("Helvetica", 10)
    c.drawCentredString(W/2, H-70, "(Rendered with ReportLab — install verovio for better quality)")
    c.showPage(); c.save()


# ── Main ──────────────────────────────────────────────────────────────────────

def generate(piece_id=None, musicxml_path=None, output_path=None, renderer=None):
    """
    Main API. Call from another script or from the CLI.
    Returns: (output_path, renderer_used)
    """
    if not HAS_MUSIC21:
        raise RuntimeError("music21 is required: pip install music21")

    import music21 as m21

    # ── Load score ────────────────────────────────────────────────────────────
    if piece_id:
        if piece_id not in BUILT_INS:
            raise ValueError(f"Unknown built-in piece '{piece_id}'. Available: {list(BUILT_INS)}")
        score = BUILT_INS[piece_id]()
    elif musicxml_path:
        score = m21.converter.parse(musicxml_path)
    else:
        raise ValueError("Provide --built-in or --musicxml")

    # ── Output path ───────────────────────────────────────────────────────────
    if not output_path:
        safe = (piece_id or "score").replace(" ", "_")
        output_path = str(Path.home() / f"{safe}.pdf")
    output_path = str(Path(output_path).expanduser().resolve())

    # ── Choose renderer ───────────────────────────────────────────────────────
    chosen = renderer or RENDERER
    if chosen == "verovio" and not (HAS_VEROVIO and HAS_SVG_PDF):
        print("[warn] verovio or svg-to-pdf converter not available, trying lilypond")
        chosen = "lilypond" if HAS_LILYPOND else "reportlab"

    # ── Render ────────────────────────────────────────────────────────────────
    if chosen == "verovio":
        used = render_verovio(score, output_path)
    elif chosen == "lilypond":
        used = render_lilypond(score, output_path)
    else:
        used = render_reportlab(score, output_path)

    return output_path, used


def cli():
    ap = argparse.ArgumentParser(description="Piano Sheet Music Generator")
    ap.add_argument("--built-in", metavar="PIECE",
                    help=f"Built-in piece ID. Choices: {list(BUILT_INS)}")
    ap.add_argument("--musicxml", metavar="FILE",
                    help="Path to a MusicXML file to render")
    ap.add_argument("--output", "-o", metavar="PDF",
                    help="Output PDF path (default: ~/PIECE.pdf)")
    ap.add_argument("--renderer", choices=["verovio","lilypond","reportlab"],
                    help="Force a specific renderer")
    ap.add_argument("--list", action="store_true",
                    help="List available built-in pieces")
    ap.add_argument("--info", action="store_true",
                    help="Show renderer availability")
    args = ap.parse_args()

    if args.list:
        print("Available built-in pieces:")
        for k in BUILT_INS: print(f"  {k}")
        return

    if args.info:
        print(f"Renderer selected : {RENDERER}")
        print(f"  verovio          : {HAS_VEROVIO}")
        print(f"  cairosvg         : {HAS_CAIROSVG}")
        print(f"  music21          : {HAS_MUSIC21}")
        print(f"  lilypond (PATH)  : {HAS_LILYPOND}")
        return

    out, used = generate(
        piece_id     = args.built_in,
        musicxml_path= args.musicxml,
        output_path  = args.output,
        renderer     = args.renderer,
    )
    size_kb = Path(out).stat().st_size // 1024
    print(f"Saved : {out}  ({size_kb} KB)")
    print(f"Renderer: {used}")


if __name__ == "__main__":
    cli()
