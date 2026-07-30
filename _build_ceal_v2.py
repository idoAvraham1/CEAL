"""Build CEAL presentation from scratch — cream/teal, centered, complete content."""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

OUT = Path(r"c:\Users\idoav\Desktop\CEAL_Presentation.pptx")
ASSETS = Path(r"c:\Users\idoav\Desktop\CEAL\_ppt_assets")
ASSETS.mkdir(exist_ok=True)

# FE theme
PAPER = RGBColor(0xF4, 0xF1, 0xEA)
SURFACE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1B, 0x23, 0x21)
MUTED = RGBColor(0x5B, 0x63, 0x5F)
FAINT = RGBColor(0x8B, 0x92, 0x8E)
LINE = RGBColor(0xDF, 0xD8, 0xC9)
PRIMARY = RGBColor(0x12, 0x72, 0x6B)
PRIMARY_DARK = RGBColor(0x0A, 0x4B, 0x47)
PRIMARY_SOFT = RGBColor(0xE8, 0xF3, 0xF1)
SECONDARY = RGBColor(0x7B, 0x3F, 0x91)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def rgb_tuple(c: RGBColor):
    return (c[0], c[1], c[2])


def make_paper_bg() -> Path:
    w, h = 1920, 1080
    paper = (244, 241, 234)
    grid = (223, 216, 201)
    wash = (232, 243, 241)
    im = Image.new("RGB", (w, h), paper)
    wash_im = Image.new("RGB", (w, h), wash)
    im = Image.blend(im, wash_im, 0.12)
    d = ImageDraw.Draw(im)
    step = 40
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=grid)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=grid)
    base = Image.new("RGB", (w, h), paper)
    im = Image.blend(base, im, 0.22)
    path = ASSETS / "paper_bg.png"
    im.save(path, format="PNG")
    return path


def make_chad() -> Path:
    size = 900
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    primary = (18, 114, 107, 255)
    ink = (27, 35, 33, 255)
    white = (255, 255, 255, 255)
    d.ellipse([size * 0.30, size * 0.88, size * 0.70, size * 0.95], fill=(6, 48, 46, 35))
    lw = max(5, size // 60)
    d.line([(size * 0.42, size * 0.72), (size * 0.37, size * 0.88)], fill=ink, width=lw)
    d.line([(size * 0.58, size * 0.72), (size * 0.63, size * 0.88)], fill=ink, width=lw)
    d.ellipse([size * 0.31, size * 0.86, size * 0.43, size * 0.92], fill=ink)
    d.ellipse([size * 0.57, size * 0.86, size * 0.69, size * 0.92], fill=ink)
    d.line([(size * 0.28, size * 0.42), (size * 0.10, size * 0.26)], fill=ink, width=lw)
    d.line([(size * 0.10, size * 0.26), (size * 0.06, size * 0.33)], fill=ink, width=lw)
    d.line([(size * 0.72, size * 0.45), (size * 0.88, size * 0.54)], fill=ink, width=lw)
    margin = int(size * 0.22)
    d.rounded_rectangle(
        [margin, int(size * 0.16), size - margin, int(size * 0.72)],
        radius=int(size * 0.09),
        fill=primary,
    )
    cx, cy, r = int(size * 0.68), int(size * 0.34), int(size * 0.055)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=white)
    d.line(
        [(cx - r * 0.45, cy), (cx - 0.05 * r, cy + r * 0.4), (cx + r * 0.55, cy - r * 0.35)],
        fill=primary,
        width=max(3, size // 80),
    )
    ey, er = int(size * 0.36), int(size * 0.038)
    d.ellipse([size * 0.38 - er, ey - er * 1.25, size * 0.38 + er, ey + er * 1.25], fill=white)
    d.ellipse([size * 0.52 - er, ey - er * 1.25, size * 0.52 + er, ey + er * 1.25], fill=white)
    d.arc(
        [size * 0.39, size * 0.46, size * 0.57, size * 0.60],
        start=20,
        end=160,
        fill=white,
        width=max(4, size // 75),
    )
    path = ASSETS / "chad.png"
    im.save(path, format="PNG")
    return path


def set_slide_bg(slide, paper_path: Path, prs: Presentation):
    # full-bleed picture behind everything
    pic = slide.shapes.add_picture(str(paper_path), 0, 0, width=prs.slide_width, height=prs.slide_height)
    # send to back
    spTree = slide.shapes._spTree
    sp = pic._element
    spTree.remove(sp)
    spTree.insert(2, sp)


def add_textbox(slide, left, top, width, height, text, *, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, font="Calibri", anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set("anchor", {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[anchor])
    except Exception:
        pass
    lines = text.split("\n") if text else [""]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return box


def add_bullets(slide, left, top, width, height, items, *, size=13, color=INK, space=8):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(space)
        run = p.add_run()
        run.text = f"•  {item}"
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.name = "Calibri"
    return box


def add_card(slide, left, top, width, height, *, fill=SURFACE, line=LINE):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(1.25)
    # soften corners
    try:
        shape.adjustments[0] = 0.08
    except Exception:
        pass
    return shape


def slide_header(slide, title: str, subtitle: str, prs: Presentation):
    """Centered title + subtitle block at top."""
    add_textbox(
        slide,
        Inches(0.8),
        Inches(0.35),
        Inches(11.7),
        Inches(0.7),
        title,
        size=32,
        bold=True,
        color=PRIMARY_DARK,
        align=PP_ALIGN.CENTER,
        font="Georgia",
    )
    add_textbox(
        slide,
        Inches(1.5),
        Inches(1.0),
        Inches(10.3),
        Inches(0.4),
        subtitle,
        size=14,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )


def build():
    paper = make_paper_bg()
    chad = make_chad()

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # ========== SLIDE 1: Title ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    s.shapes.add_picture(str(chad), Inches(5.55), Inches(0.7), height=Inches(2.4))
    add_textbox(
        s, Inches(1), Inches(3.3), Inches(11.3), Inches(0.85),
        "CEAL", size=54, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER, font="Georgia",
    )
    add_textbox(
        s, Inches(1), Inches(4.1), Inches(11.3), Inches(0.4),
        "Can't Escape Actual Learning", size=18, color=PRIMARY, align=PP_ALIGN.CENTER,
    )
    add_textbox(
        s, Inches(1.5), Inches(4.65), Inches(10.3), Inches(0.4),
        "Homework help that won't do the homework for you",
        size=15, color=MUTED, align=PP_ALIGN.CENTER,
    )
    add_textbox(
        s, Inches(1), Inches(6.35), Inches(11.3), Inches(0.65),
        "Ido Avraham\nB.Sc Computer Science  ·  Ariel University",
        size=13, color=MUTED, align=PP_ALIGN.CENTER,
    )

    # ========== SLIDE 2: Overview ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    slide_header(s, "Project Overview", "Homework help that won't do the homework for you.", prs)

    cards = [
        (
            "THE PROBLEM",
            [
                "Kids get stuck and either freeze or get the full answer from ChatGPT-style tools",
                "Instant answers kill learning; parents can't see when help became spoiling",
                "Messy attempts need coaching",
            ],
        ),
        (
            "USERS",
            [
                "Students (grades 5–9) — progressive hints + twin practice, no spoiler answers",
                "Parents — 4-digit PIN unlocks full solutions / worked steps",
            ],
        ),
        (
            "THE SOLUTION",
            [
                "Progressive, spoiler-free hints + practice twins",
                "Parent-gated final answer",
                "Typed problems or worksheet photo (printed OCR)",
                "Grounded in the Israeli Ministry of Education mathematics curriculum",
            ],
        ),
    ]
    gap = Inches(0.28)
    card_w = Inches(3.85)
    card_h = Inches(4.0)
    total_w = card_w * 3 + gap * 2
    start_x = (SLIDE_W - total_w) // 2
    top = Inches(1.7)
    for i, (title, bullets) in enumerate(cards):
        left = start_x + i * (card_w + gap)
        add_card(s, left, top, card_w, card_h)
        add_textbox(
            s, left + Inches(0.22), top + Inches(0.25), card_w - Inches(0.44), Inches(0.4),
            title, size=14, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
        )
        # accent line
        line = s.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            left + Inches(0.9),
            top + Inches(0.7),
            card_w - Inches(1.8),
            Pt(2),
        )
        line.fill.solid()
        line.fill.fore_color.rgb = PRIMARY
        line.line.fill.background()
        add_bullets(
            s, left + Inches(0.25), top + Inches(0.95), card_w - Inches(0.5), card_h - Inches(1.2),
            bullets, size=12, space=10,
        )

    # footer chips — centered
    chips = [
        "Hints stay spoiler-free",
        "Parent PIN for full solutions",
        "Practice twins to prove it",
        "Curriculum-aligned skills",
    ]
    chip_w = Inches(2.85)
    chip_gap = Inches(0.2)
    chips_total = chip_w * 4 + chip_gap * 3
    chip_x = (SLIDE_W - chips_total) // 2
    chip_y = Inches(6.55)
    for i, label in enumerate(chips):
        x = chip_x + i * (chip_w + chip_gap)
        add_card(s, x, chip_y, chip_w, Inches(0.45), fill=PRIMARY_SOFT, line=PRIMARY_SOFT)
        add_textbox(
            s, x, chip_y, chip_w, Inches(0.45),
            label, size=11, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        )

    # ========== SLIDE 3: Architecture ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    slide_header(s, "System Architecture", "Frontend + four services, routed by n8n", prs)

    services = [
        ("WEBAPP", "Next.js FE\nchat · coach · PIN"),
        ("VISION", "Printed OCR only\nhandwritten → retype"),
        ("GUARDRAILS", "Input safety +\nanti-spoil output"),
        ("RAG", "Classify + retrieve\n+ re-rank"),
        ("SESSION", "LangGraph build\nlearning session"),
    ]
    box_w = Inches(2.15)
    box_h = Inches(1.35)
    box_gap = Inches(0.22)
    row_total = box_w * 5 + box_gap * 4
    row_x = (SLIDE_W - row_total) // 2
    row_y = Inches(1.65)
    for i, (title, body) in enumerate(services):
        x = row_x + i * (box_w + box_gap)
        add_card(s, x, row_y, box_w, box_h)
        add_textbox(
            s, x + Inches(0.1), row_y + Inches(0.18), box_w - Inches(0.2), Inches(0.35),
            title, size=12, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            s, x + Inches(0.1), row_y + Inches(0.55), box_w - Inches(0.2), Inches(0.7),
            body, size=11, color=INK, align=PP_ALIGN.CENTER,
        )
        if i < 4:
            # arrow between cards
            ax = x + box_w + Inches(0.02)
            add_textbox(
                s, ax, row_y + Inches(0.45), box_gap, Inches(0.4),
                "→", size=16, bold=True, color=PRIMARY, align=PP_ALIGN.CENTER,
            )

    panels = [
        (
            "HOW IT WORKS",
            [
                "Webapp → /api/coach → n8n webhook",
                "Vision (images) → Guardrails input",
                "RAG classify + query → Session build",
                "Guardrails output → session card in FE",
            ],
        ),
        (
            "RAG + RERANK + RAGAS",
            [
                "Wider vector pool, then skill + grade soft re-rank",
                "Playbooks / misconceptions / twin templates",
                "Ragas gates: hit@3, relevance, faithfulness",
                "Low score → generic_fallback (rag_hit: false)",
            ],
        ),
        (
            "SESSION FLOW",
            [
                "Generate parent answer",
                "Diagnose attempt",
                "Generate hints",
                "Generate twins",
                "Anti-spoil check",
                "Session never calls RAG",
            ],
        ),
    ]
    p_w = Inches(3.85)
    p_h = Inches(3.35)
    p_gap = Inches(0.28)
    p_total = p_w * 3 + p_gap * 2
    p_x = (SLIDE_W - p_total) // 2
    p_y = Inches(3.35)
    for i, (title, bullets) in enumerate(panels):
        x = p_x + i * (p_w + p_gap)
        add_card(s, x, p_y, p_w, p_h)
        add_textbox(
            s, x + Inches(0.2), p_y + Inches(0.2), p_w - Inches(0.4), Inches(0.35),
            title, size=13, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
        )
        add_bullets(
            s, x + Inches(0.25), p_y + Inches(0.65), p_w - Inches(0.5), p_h - Inches(0.85),
            bullets, size=12, space=6,
        )

    # ========== SLIDE 4: n8n ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    slide_header(
        s,
        "n8n Orchestration Flow",
        "Webhook routing across intake, safety, RAG, session, and repair",
        prs,
    )

    n8n_img = ASSETS / "n8n_flow.png"
    n8n_src = Path(
        r"C:\Users\idoav\AppData\Roaming\Cursor\User\workspaceStorage"
        r"\empty-window\images\image-eb18149e-11a3-47db-9b0e-4f6a215c69ec.png"
    )
    if n8n_src.exists():
        Image.open(n8n_src).convert("RGB").save(n8n_img, quality=95)

    img_w = Inches(11.6)
    img_x = (SLIDE_W - img_w) // 2
    if n8n_img.exists():
        # white frame behind diagram
        add_card(s, img_x - Inches(0.08), Inches(1.55), img_w + Inches(0.16), Inches(3.05))
        s.shapes.add_picture(str(n8n_img), img_x, Inches(1.65), width=img_w)

    stages = [
        ("1  INTAKE", "Webhook → Vision / typed → converge"),
        ("2  INPUT SAFETY", "Guardrails input → refuse if blocked"),
        ("3  RAG + SESSION", "Classify → RAG → Build → output check"),
        ("4  OUTCOMES", "Respond · repair once · soft fail"),
    ]
    st_w = Inches(2.85)
    st_h = Inches(1.35)
    st_gap = Inches(0.3)
    st_total = st_w * 4 + st_gap * 3
    st_x = (SLIDE_W - st_total) // 2
    st_y = Inches(4.85)
    for i, (title, body) in enumerate(stages):
        x = st_x + i * (st_w + st_gap)
        add_card(s, x, st_y, st_w, st_h, fill=PRIMARY_SOFT, line=PRIMARY_SOFT)
        add_textbox(
            s, x + Inches(0.1), st_y + Inches(0.18), st_w - Inches(0.2), Inches(0.35),
            title, size=12, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            s, x + Inches(0.1), st_y + Inches(0.55), st_w - Inches(0.2), Inches(0.65),
            body, size=11, color=INK, align=PP_ALIGN.CENTER,
        )

    # ========== SLIDE 5: Tech stack ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    slide_header(s, "Technologies Used", "Stack powering CEAL", prs)

    tech = [
        ("NEXT.JS / REACT", "Kid FE — Tailwind, KaTeX, Supabase auth"),
        ("OLLAMA", "Chat LLM — gpt-oss:120b"),
        ("OPENROUTER", "Coach — meta-llama/llama-4-maverick"),
        ("JUDGES", "llama-3.1-8b-instruct — skill classify + guardrails"),
        ("N8N", "Webhook routing across the four services"),
        ("FASTAPI ×4", "Guardrails · Vision · RAG · Session"),
        ("LANGGRAPH", "Session brain — hints, twins, anti-spoil"),
        ("RAG + RAGAS", "Skill/grade re-rank + golden-set eval gates"),
        ("TESSERACT", "Vision OCR — printed worksheets only"),
        ("DOCKER", "Containerized local services (compose)"),
        ("SUPABASE", "Auth + student profiles + parent PIN"),
        ("SHARED CONTRACTS", "skills.yaml + frozen API schemas"),
    ]
    # 3 rows × 4 cols, centered
    cols, rows = 4, 3
    tw = Inches(2.85)
    th = Inches(1.35)
    tg = Inches(0.22)
    t_total_w = tw * cols + tg * (cols - 1)
    t_total_h = th * rows + tg * (rows - 1)
    t_x0 = (SLIDE_W - t_total_w) // 2
    t_y0 = Inches(1.7)
    for i, (title, body) in enumerate(tech):
        r, c = divmod(i, cols)
        # wait - for 4 cols: i//4 is row, i%4 is col
        r = i // cols
        c = i % cols
        x = t_x0 + c * (tw + tg)
        y = t_y0 + r * (th + tg)
        add_card(s, x, y, tw, th)
        add_textbox(
            s, x + Inches(0.12), y + Inches(0.22), tw - Inches(0.24), Inches(0.35),
            title, size=12, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
        )
        add_textbox(
            s, x + Inches(0.12), y + Inches(0.6), tw - Inches(0.24), Inches(0.6),
            body, size=11, color=INK, align=PP_ALIGN.CENTER,
        )

    # ========== SLIDE 6: Demo ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    slide_header(s, "Live Demo", "localhost:3000  ·  CEAL webapp", prs)

    demo = [
        ("1. OPEN APP", "Open CEAL landing / chat"),
        ("2. PASTE A PROBLEM", "e.g. percent of a number — start a coach session"),
        ("3. PROGRESSIVE HINTS", "Show hints one at a time; full solution stays locked"),
        ("4. WORKSHEET PHOTO", "Optional: attach printed worksheet → OCR path"),
        ("5. TWIN PRACTICE", "Prove the method on a practice twin"),
        ("6. PARENT PIN", "Unlock full solution / worked steps"),
        ("7. FOLLOW-UP CHAT", "Ask Rad in-thread with session context"),
        ("8. (OPTIONAL) N8N", "Show webhook run / session JSON if useful"),
        ("9. QUALITY CHECK", "Spoiler-free hints, curriculum-aligned coaching"),
    ]
    # 2 columns × 5 rows (last empty) — use 5 left + 4 right, centered
    dw = Inches(5.6)
    dh = Inches(0.85)
    dg = Inches(0.15)
    d_total_w = dw * 2 + Inches(0.35)
    d_x0 = (SLIDE_W - d_total_w) // 2
    d_y0 = Inches(1.65)
    left_items = demo[:5]
    right_items = demo[5:]
    for i, (title, body) in enumerate(left_items):
        x = d_x0
        y = d_y0 + i * (dh + dg)
        add_card(s, x, y, dw, dh)
        add_textbox(
            s, x + Inches(0.25), y + Inches(0.12), dw - Inches(0.5), Inches(0.3),
            title, size=12, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.LEFT,
        )
        add_textbox(
            s, x + Inches(0.25), y + Inches(0.42), dw - Inches(0.5), Inches(0.35),
            body, size=12, color=INK, align=PP_ALIGN.LEFT,
        )
    for i, (title, body) in enumerate(right_items):
        x = d_x0 + dw + Inches(0.35)
        y = d_y0 + i * (dh + dg)
        add_card(s, x, y, dw, dh)
        add_textbox(
            s, x + Inches(0.25), y + Inches(0.12), dw - Inches(0.5), Inches(0.3),
            title, size=12, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.LEFT,
        )
        add_textbox(
            s, x + Inches(0.25), y + Inches(0.42), dw - Inches(0.5), Inches(0.35),
            body, size=12, color=INK, align=PP_ALIGN.LEFT,
        )

    # ========== SLIDE 7: Next ==========
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, paper, prs)
    slide_header(
        s,
        "Challenges & Next Steps",
        "What works today — and where CEAL goes next",
        prs,
    )

    next_cols = [
        (
            "WHAT WORKS",
            [
                "4 services + n8n + webapp coach path",
                "RAG re-rank + Ragas gates",
                "Parent PIN + typed / printed photo",
            ],
        ),
        (
            "CHALLENGES",
            [
                "OCR limits (handwritten → retype)",
                "Orchestration latency",
                "Spoiler-proofing under repair",
            ],
        ),
        (
            "NEXT STEPS",
            [
                "Supporting full worksheets",
                "Hebrew UI / broader skills corpus",
                "Stronger parent-gate (server-side unlock)",
                "Handwritten math path (later)",
            ],
        ),
    ]
    nw = Inches(3.7)
    nh = Inches(3.8)
    ng = Inches(0.3)
    n_total = nw * 3 + ng * 2
    n_x = (SLIDE_W - n_total) // 2
    n_y = Inches(1.75)
    for i, (title, bullets) in enumerate(next_cols):
        x = n_x + i * (nw + ng)
        add_card(s, x, n_y, nw, nh)
        add_textbox(
            s, x + Inches(0.2), n_y + Inches(0.3), nw - Inches(0.4), Inches(0.4),
            title, size=15, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
        )
        line = s.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            x + Inches(1.0),
            n_y + Inches(0.8),
            nw - Inches(2.0),
            Pt(2),
        )
        line.fill.solid()
        line.fill.fore_color.rgb = PRIMARY
        line.line.fill.background()
        add_bullets(
            s, x + Inches(0.35), n_y + Inches(1.1), nw - Inches(0.7), nh - Inches(1.4),
            bullets, size=13, space=12,
        )

    add_textbox(
        s, Inches(1), Inches(6.4), Inches(11.3), Inches(0.5),
        "CEAL coaches without spoiling — grounded, parent-gated, curriculum-aligned.",
        size=14, bold=True, color=PRIMARY_DARK, align=PP_ALIGN.CENTER,
    )

    prs.save(str(OUT))
    print("Saved", OUT)
    print("slides", len(prs.slides))


if __name__ == "__main__":
    build()
