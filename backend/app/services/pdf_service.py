import io
import os
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from supabase import create_client, Client

# ── Colour palette ────────────────────────────────────────────────────────────
COLOR_PRIMARY   = colors.HexColor("#1B4332")   # Deep forest green
COLOR_SECONDARY = colors.HexColor("#52796F")   # Sage green
COLOR_ACCENT    = colors.HexColor("#D4A017")   # Saffron gold
COLOR_LIGHT_BG  = colors.HexColor("#F0F4F0")   # Very light green
COLOR_BREAKFAST = colors.HexColor("#F97316")   # Warm orange
COLOR_LUNCH     = colors.HexColor("#16A34A")   # Green
COLOR_DINNER    = colors.HexColor("#1D4ED8")   # Deep blue
COLOR_TEXT_DARK = colors.HexColor("#1A1A1A")
COLOR_TEXT_MED  = colors.HexColor("#4B5563")
COLOR_WHITE     = colors.HexColor("#FFFFFF")
COLOR_BORDER    = colors.HexColor("#D1D5DB")
COLOR_ROW_ALT   = colors.HexColor("#F9FAFB")

from app.services.recommendation.EXPLAINABILITY_ENGINE import RECOMMENDATION_DISCLAIMER

AYUSH_PROJECT = "Ministry of Ayush | Project PS-25024"
FOOTER_NOTE = "Follow this diet plan as directed by your physician."

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
USABLE_W = PAGE_W - 2 * MARGIN        # ≈ 482 pt

MEAL_COLORS = {
    "breakfast": COLOR_BREAKFAST,
    "lunch":     COLOR_LUNCH,
    "dinner":    COLOR_DINNER,
}
MEAL_TIMES = {
    "breakfast": "7:00 – 9:00 AM",
    "lunch":     "12:30 – 2:00 PM",
    "dinner":    "7:00 – 9:00 PM",
}
DOSHA_COLORS = {
    "vata":        colors.HexColor("#7C3AED"),
    "pitta":       colors.HexColor("#EA580C"),
    "kapha":       colors.HexColor("#16A34A"),
    "vata-pitta":  colors.HexColor("#4338CA"),
    "vata-kapha":  colors.HexColor("#0D9488"),
    "pitta-kapha": colors.HexColor("#B45309"),
    "tridosha":    colors.HexColor("#7C3AED"),
}


# ── Two-pass canvas: "Page X of Y" footer ─────────────────────────────────────
class _NumberedCanvas(rl_canvas.Canvas):
    def __init__(self, *args, **kwargs):
        rl_canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states: list[dict] = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total)
            rl_canvas.Canvas.showPage(self)
        rl_canvas.Canvas.save(self)

    def _draw_footer(self, total: int):
        y = 1.4 * cm
        self.saveState()
        self.setStrokeColor(COLOR_BORDER)
        self.setLineWidth(0.4)
        self.line(MARGIN, y + 10, PAGE_W - MARGIN, y + 10)
        self.setFont("Helvetica", 7)
        self.setFillColor(COLOR_TEXT_MED)
        self.drawString(MARGIN, y, FOOTER_NOTE)
        self.drawCentredString(PAGE_W / 2, y, "rasacare.app")
        self.drawRightString(PAGE_W - MARGIN, y, f"Page {self._pageNumber} of {total}")
        self.restoreState()


# ── Paragraph helpers ─────────────────────────────────────────────────────────
def _ps(name: str, font: str = "Helvetica", size: int = 9,
        color=None, align: int = TA_LEFT,
        bold: bool = False, italic: bool = False,
        space_before: int = 0, space_after: int = 0,
        leading: float | None = None, left_indent: int = 0) -> ParagraphStyle:
    fn = ("Helvetica-BoldOblique" if bold and italic
          else "Helvetica-Bold"   if bold
          else "Helvetica-Oblique" if italic
          else font)
    return ParagraphStyle(
        name,
        fontName=fn,
        fontSize=size,
        textColor=color or COLOR_TEXT_DARK,
        alignment=align,
        spaceBefore=space_before,
        spaceAfter=space_after,
        leading=leading or max(size * 1.25, size + 2),
        leftIndent=left_indent,
    )


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(str(text), style)


# ── Style registry ────────────────────────────────────────────────────────────
S: dict[str, ParagraphStyle] = {
    "h_title":    _ps("h_title",    bold=True,   size=20, color=COLOR_WHITE),
    "h_sub":      _ps("h_sub",      size=9,      color=COLOR_WHITE),
    "h_right":    _ps("h_right",    size=8,      color=COLOR_WHITE, align=TA_RIGHT),
    "h_rxid":     _ps("h_rxid",     bold=True,   size=9, color=COLOR_ACCENT, align=TA_RIGHT),
    "meta":       _ps("meta",       size=8,      color=COLOR_TEXT_MED),
    "card_label": _ps("card_label", bold=True,   size=7, color=COLOR_SECONDARY),
    "card_name":  _ps("card_name",  bold=True,   size=12, color=COLOR_PRIMARY),
    "card_val":   _ps("card_val",   size=8,      color=COLOR_TEXT_MED),
    "sig_lbl":    _ps("sig_lbl",    size=8,      color=COLOR_BORDER, align=TA_CENTER),
    "sec_hdr":    _ps("sec_hdr",    bold=True,   size=9, color=COLOR_WHITE),
    "meal_name":  _ps("meal_name",  bold=True,   size=11, color=COLOR_WHITE),
    "meal_time":  _ps("meal_time",  size=8,      color=COLOR_WHITE),
    "meal_cal":   _ps("meal_cal",   bold=True,   size=9, color=COLOR_WHITE, align=TA_RIGHT),
    "col_hdr":    _ps("col_hdr",    bold=True,   size=8, color=COLOR_TEXT_MED),
    "food":       _ps("food",       bold=True,   size=9, color=COLOR_TEXT_DARK),
    "note":       _ps("note",       italic=True, size=8, color=COLOR_TEXT_MED),
    "qty":        _ps("qty",        size=8,      color=COLOR_TEXT_MED, align=TA_RIGHT),
    "kcal":       _ps("kcal",       bold=True,   size=8, color=COLOR_TEXT_DARK, align=TA_RIGHT),
    "nutr_num":   _ps("nutr_num",   bold=True,   size=14, color=COLOR_WHITE, align=TA_CENTER),
    "nutr_lbl":   _ps("nutr_lbl",   size=8,      color=COLOR_WHITE, align=TA_CENTER),
    "warn_title": _ps("warn_title", bold=True,   size=11, color=COLOR_PRIMARY, space_before=6),
    "warn_item":  _ps("warn_item",  size=9,      color=COLOR_TEXT_MED, left_indent=8),
    "pill":       _ps("pill",       bold=True,   size=7, color=COLOR_WHITE, align=TA_CENTER),
}


# ── Doctor / patient helpers ──────────────────────────────────────────────────
def _safe_doctor_name(raw: str) -> str:
    name = (raw or "").strip()
    if not name:
        return "—"
    return name if name.lower().startswith("dr") else f"Dr. {name}"


def _build_qualification(di: dict) -> str:
    parts = []
    ug = (di.get("ug_degree") or "").strip()
    pg = (di.get("pg_degree") or "").strip()
    spec = (di.get("pg_specialisation") or "").strip()
    if ug:
        parts.append(ug)
    if pg and pg.lower() not in ("none", ""):
        parts.append(f"{pg} ({spec})" if spec else pg)
    return ", ".join(parts) if parts else "Ayurvedic Physician"


# ── Flowable builders ─────────────────────────────────────────────────────────

def _header_table(rx_id: str) -> Table:
    """Full-width header band with green background."""
    tbl = Table(
        [
            [_p("RasaCare", S["h_title"]),        _p(AYUSH_PROJECT, S["h_right"])],
            [_p("Ayurvedic Clinical Diet Prescription", S["h_sub"]),
             _p(f"Rx ID: {rx_id}", S["h_rxid"])],
        ],
        colWidths=[USABLE_W * 0.6, USABLE_W * 0.4],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_PRIMARY),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW",     (0, -1), (-1, -1), 2.5, COLOR_ACCENT),
    ]))
    return tbl


def _meta_bar(date_str: str, patient_name: str, prakriti: str) -> Table:
    """Single-row prescription meta strip."""
    text = (f"<b>Date:</b> {date_str}"
            f"  &nbsp;|&nbsp;  <b>Patient:</b> {patient_name or '—'}"
            f"  &nbsp;|&nbsp;  <b>Prakriti:</b> {prakriti or '—'}")
    tbl = Table([[_p(text, S["meta"])]], colWidths=[USABLE_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_ROW_ALT),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("LINEBELOW",     (0, 0), (-1, 0), 0.5, COLOR_BORDER),
    ]))
    return tbl


def _section_band(label: str) -> Table:
    """Full-width green section header."""
    tbl = Table([[_p(f"<b>{label}</b>", S["sec_hdr"])]], colWidths=[USABLE_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_PRIMARY),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
    ]))
    return tbl


# The doctor-profile form's own placeholder (DoctorProfileForm.tsx) and the seed script's email domain.
PLACEHOLDER_REGISTRATION = "MH-2019-12345"
DEMO_EMAIL_DOMAIN = "demo.rasacare.invalid"


def is_demo_doctor(di: dict) -> bool:
    """Seed/demo data must be visibly marked on a prescription."""
    reg = (di.get("registration_number") or "").strip().upper()
    email = (di.get("email") or "").strip().lower()
    return reg == PLACEHOLDER_REGISTRATION or reg.startswith("DEMO") or email.endswith("@" + DEMO_EMAIL_DOMAIN)


def _doctor_card(di: dict) -> Table:
    """Doctor info card (left column of the two-column section)."""
    name = _safe_doctor_name(di.get("name") or "")
    qual = _build_qualification(di)
    reg  = (di.get("registration_number") or "—")
    state = (di.get("state_of_registration") or "")
    reg_label = f"{reg}{', ' + state if state else ''}"
    clinic = (di.get("clinic_name") or "").strip()

    card_w = USABLE_W * 0.48

    rows: list = [
        [_p("PRESCRIBING PHYSICIAN", S["card_label"])],
        [_p(name, S["card_name"])],
        [_p(qual, S["card_val"])],
        [_p(f"Reg. No.: {reg_label}", S["card_val"])],
    ]
    if is_demo_doctor(di):
        rows.append([_p('<font color="#B91C1C"><b>DEMO — not a real registration</b></font>', S["card_val"])])
    if clinic:
        rows.append([_p(f"Clinic: {clinic}", S["card_val"])])
    rows.append([_p("[ Signature &amp; Stamp ]", S["sig_lbl"])])

    sig_row = len(rows) - 1
    inner_w = card_w - 24  # subtract left+right padding
    inner = Table(rows, colWidths=[inner_w])
    inner.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("BOX",           (0, sig_row), (0, sig_row), 0.6, COLOR_BORDER),
        ("TOPPADDING",    (0, sig_row), (0, sig_row), 22),
        ("BOTTOMPADDING", (0, sig_row), (0, sig_row), 22),
        ("ALIGN",         (0, sig_row), (0, sig_row), "CENTER"),
    ]))

    outer = Table([[inner]], colWidths=[card_w])
    outer.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_LIGHT_BG),
        ("BOX",           (0, 0), (-1, -1), 0.6, COLOR_SECONDARY),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    return outer


def _patient_card(pi: dict, patient_id_fallback: str) -> Table:
    """Patient info card (right column of the two-column section)."""
    name       = pi.get("name") or "—"
    rc_id      = pi.get("patient_code") or patient_id_fallback or "—"
    age        = str(pi.get("age") or "—")
    gender     = pi.get("gender") or "—"
    prakriti   = pi.get("prakriti") or "—"
    vikriti    = pi.get("vikriti") or "—"
    conditions = pi.get("conditions") or "—"

    card_w   = USABLE_W * 0.48
    inner_w  = card_w - 24
    half_w   = (inner_w - 4) / 2
    third_w  = (inner_w - 8) / 3

    dk_color = DOSHA_COLORS.get(prakriti.lower(), COLOR_PRIMARY)

    # 3-cell mini row: Patient ID | Age | Gender
    id_age_gender = Table(
        [[_p(rc_id, _ps("rc", size=8, bold=True, color=COLOR_PRIMARY)),
          _p(f"{age} yrs", S["card_val"]),
          _p(gender, S["card_val"])]],
        colWidths=[third_w + 10, third_w - 5, third_w - 5],
    )
    id_age_gender.setStyle(TableStyle([
        ("GRID",          (0, 0), (-1, -1), 0.4, COLOR_BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 5),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_WHITE),
    ]))

    # 2-cell row: Prakriti | Vikriti
    pv_tbl = Table(
        [[_p(f"<b>Prakriti:</b> {prakriti}", _ps("pvl", size=8, color=dk_color, bold=True)),
          _p(f"<b>Vikriti:</b> {vikriti}", _ps("pvr", size=8, color=COLOR_TEXT_MED))]],
        colWidths=[half_w + 2, half_w + 2],
    )
    pv_tbl.setStyle(TableStyle([
        ("GRID",          (0, 0), (-1, -1), 0.4, COLOR_BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 5),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_WHITE),
    ]))

    rows = [
        [_p("PATIENT INFORMATION", S["card_label"])],
        [_p(name, S["card_name"])],
        [id_age_gender],
        [pv_tbl],
        [_p(f"<b>Conditions:</b> {conditions}", S["card_val"])],
    ]

    inner = Table(rows, colWidths=[inner_w])
    inner.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
    ]))

    outer = Table([[inner]], colWidths=[card_w])
    outer.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), COLOR_LIGHT_BG),
        ("BOX",           (0, 0), (-1, -1), 0.6, COLOR_SECONDARY),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    return outer


def _meal_table(meal_name: str, items: list[str],
                prakriti: str, item_scores: list[dict] | None,
                meal_eff_cal: float) -> Table:
    """Styled meal table with coloured header and alternating rows."""
    meal_color = MEAL_COLORS.get(meal_name.lower(), COLOR_SECONDARY)
    time_str   = MEAL_TIMES.get(meal_name.lower(), "")
    cal_str    = f"{int(meal_eff_cal)} kcal" if meal_eff_cal else ""

    # Column widths: Food | Notes | Qty | Kcal  (total = USABLE_W)
    CW = [186, 196, 50, 50]

    # Row 0: meal header (spans cols 0-2, col 3 = calorie badge)
    hdr_left = _p(
        f"<b>{meal_name.capitalize()}</b>"
        + (f"  <font size='8' color='#D1D5DB'>{time_str}</font>" if time_str else ""),
        S["meal_name"],
    )
    hdr_right = _p(cal_str, S["meal_cal"])

    # Row 1: column headers
    col_row = [
        _p("Food Item", S["col_hdr"]),
        _p("Preparation &amp; Ayurvedic Basis", S["col_hdr"]),
        _p("Qty", _ps("chq", bold=True, size=8, color=COLOR_TEXT_MED, align=TA_RIGHT)),
        _p("Kcal", _ps("chk", bold=True, size=8, color=COLOR_TEXT_MED, align=TA_RIGHT)),
    ]

    rows = [[hdr_left, "", "", hdr_right], col_row]

    # Match by name, not position: a saved edit replaces `items` but keeps the old `item_scores`.
    by_name = {s["name"]: s for s in item_scores or [] if s and s.get("name")}

    for i, food_name in enumerate(items):
        score = by_name.get(food_name)
        if score is None:
            at_i = (item_scores[i] if item_scores and i < len(item_scores) else {}) or {}
            score = {} if at_i.get("name") else at_i  # unnamed scores can only be positional
        notes = (score.get("explanation") or
                 score.get("dosha_effect") or
                 f"Based on {prakriti} dosha")
        sg   = score.get("serving_grams")
        qty  = f"{int(sg)} g" if sg else "—"
        kcal = score.get("effective_calories")
        kcal_str = str(int(kcal)) if kcal is not None else "—"
        rows.append([
            _p(escape(food_name), S["food"]),
            _p(notes, S["note"]),
            _p(qty, S["qty"]),
            _p(kcal_str, S["kcal"]),
        ])

    n = len(rows)
    tbl = Table(rows, colWidths=CW)
    tbl.setStyle(TableStyle([
        # Header row: span cols 0-2, col 3 = cal
        ("SPAN",          (0, 0), (2, 0)),
        ("BACKGROUND",    (0, 0), (-1, 0), meal_color),
        ("TOPPADDING",    (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 9),
        ("LEFTPADDING",   (0, 0), (-1, 0), 10),
        ("RIGHTPADDING",  (0, 0), (-1, 0), 10),
        ("VALIGN",        (0, 0), (-1, 0), "MIDDLE"),
        ("LINEBELOW",     (0, 0), (-1, 0), 1.5, COLOR_ACCENT),
        # Column header row
        ("BACKGROUND",    (0, 1), (-1, 1), COLOR_LIGHT_BG),
        ("TOPPADDING",    (0, 1), (-1, 1), 5),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 5),
        ("LEFTPADDING",   (0, 1), (-1, 1), 8),
        ("RIGHTPADDING",  (0, 1), (-1, 1), 8),
        # Data rows
        ("ROWBACKGROUNDS", (0, 2), (-1, -1), [colors.white, COLOR_ROW_ALT]),
        ("TOPPADDING",    (0, 2), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 2), (-1, -1), 5),
        ("LEFTPADDING",   (0, 2), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 2), (-1, -1), 8),
        # Grid (column headers + data only)
        ("GRID",          (0, 1), (-1, -1), 0.4, COLOR_BORDER),
        # Right-align qty and kcal columns
        ("ALIGN",         (2, 0), (3, -1), "RIGHT"),
        ("VALIGN",        (0, 1), (-1, -1), "MIDDLE"),
        # Outer box
        ("BOX",           (0, 0), (-1, -1), 0.6, COLOR_BORDER),
    ]))
    return tbl


def _nutrition_summary(ns: dict) -> Table:
    """4-box daily nutrition summary bar."""
    macros = ns.get("total_macros") or {}
    cal = ns.get("total_daily_calories")

    box_colors = [COLOR_PRIMARY, COLOR_BREAKFAST, COLOR_LUNCH, COLOR_DINNER]
    labels = ["Total Calories", "Protein", "Carbohydrates", "Fats"]
    values = [
        f"{int(v)} {unit}" if v is not None else "unavailable"
        for v, unit in ((cal, "kcal"), (macros.get("protein"), "g"),
                        (macros.get("carbs"), "g"), (macros.get("fats"), "g"))
    ]
    bw = USABLE_W / 4

    # Each box: number on top, label below, coloured background
    box_cells = []
    for val, lbl, bg in zip(values, labels, box_colors):
        box = Table(
            [[_p(val, S["nutr_num"])],
             [_p(lbl, S["nutr_lbl"])]],
            colWidths=[bw - 4],
        )
        box.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), bg),
            ("TOPPADDING",    (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING",   (0, 0), (-1, -1), 4),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
            ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ]))
        box_cells.append(box)

    outer = Table([box_cells], colWidths=[bw, bw, bw, bw])
    outer.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 2),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 2),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    return outer


# ── Main service ──────────────────────────────────────────────────────────────
class PdfService:
    def __init__(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
        self.supabase: Client = (
            create_client(self.supabase_url, service_key)
            if self.supabase_url and service_key
            else None
        )

    def generate_diet_pdf(
        self,
        diet_plan: dict,
        doctor_info: dict | None = None,
        patient_info: dict | None = None,
        patient_id: str = "",
        prescription_id: str = "",
    ) -> bytes:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=MARGIN,
            rightMargin=MARGIN,
            topMargin=MARGIN,
            bottomMargin=3 * cm,
        )

        di = doctor_info or {}
        pi = patient_info or {}
        date_str   = datetime.now().strftime("%d %B %Y")
        rx_id      = prescription_id[:8].upper() if prescription_id else "—"
        prakriti   = pi.get("prakriti") or diet_plan.get("prakriti") or "—"
        pat_name   = pi.get("name") or diet_plan.get("patient_name") or "—"
        vikriti    = pi.get("vikriti") or diet_plan.get("vikriti") or "—"
        conditions = pi.get("conditions") or diet_plan.get("conditions") or "—"
        if isinstance(conditions, list):
            conditions = ", ".join(conditions) if conditions else "—"
        rc_id_fallback = (f"RC-{patient_id.replace('-','').upper()[:6]}"
                          if patient_id else "—")

        story: list = []

        # ── Header band ───────────────────────────────────────────────────────
        story.append(_header_table(rx_id))
        story.append(Spacer(1, 3))
        story.append(_meta_bar(date_str, pat_name, prakriti))
        story.append(Spacer(1, 6))

        # ── Doctor + Patient two-column ───────────────────────────────────────
        story.append(_section_band("PRESCRIBING PHYSICIAN  &  PATIENT INFORMATION"))
        story.append(Spacer(1, 4))

        gap = USABLE_W - 2 * (USABLE_W * 0.48)
        two_col = Table(
            [[_doctor_card(di), _patient_card(pi, rc_id_fallback)]],
            colWidths=[USABLE_W * 0.48, USABLE_W * 0.48],
            spaceBefore=0, spaceAfter=0,
        )
        two_col.setStyle(TableStyle([
            ("TOPPADDING",    (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), int(gap / 2)),
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(two_col)
        story.append(Spacer(1, 10))

        # ── Meals ─────────────────────────────────────────────────────────────
        story.append(_section_band("PRESCRIBED DIET PLAN"))
        story.append(Spacer(1, 6))

        meals = diet_plan.get("meals") or {}
        ns    = diet_plan.get("nutritional_summary") or {}

        for meal_name in ("breakfast", "lunch", "dinner"):
            meal_data  = meals.get(meal_name) or {}
            items      = meal_data.get("items") or []
            if not items:
                continue
            item_scores = meal_data.get("item_scores") or []
            eff_cal     = meal_data.get("effective_calories") or 0

            tbl = _meal_table(meal_name, items, prakriti, item_scores, eff_cal)
            story.append(KeepTogether([tbl, Spacer(1, 6)]))

        # ── Daily nutrition summary ───────────────────────────────────────────
        story.append(Spacer(1, 6))
        story.append(_section_band("DAILY NUTRITION SUMMARY"))
        story.append(Spacer(1, 4))
        story.append(_nutrition_summary(ns))
        if ns.get("incomplete_items"):
            story.append(Spacer(1, 4))
            story.append(_p("Totals are incomplete. No nutrition data for: "
                            f"{escape(', '.join(ns['incomplete_items']))}.", S["note"]))

        # ── Disclaimer (every recommendation carries one) ─────────────────────
        story.append(Spacer(1, 8))
        story.append(_p(f"<b>Disclaimer:</b> {RECOMMENDATION_DISCLAIMER}", S["note"]))

        # ── Viruddha warnings (page 2 only if present) ────────────────────────
        warnings = diet_plan.get("viruddha_warnings") or []
        if warnings:
            story.append(PageBreak())
            story.append(_section_band("VIRUDDHA AHARA WARNINGS"))
            story.append(Spacer(1, 8))
            story.append(_p(
                "The following food combinations may cause Viruddha (incompatible) reactions "
                "according to classical Ayurvedic texts. Avoid these combinations where possible.",
                S["warn_item"],
            ))
            story.append(Spacer(1, 6))
            for w in warnings:
                warn_card = Table(
                    [[_p(f"△  {w}", S["warn_item"])]],
                    colWidths=[USABLE_W],
                )
                warn_card.setStyle(TableStyle([
                    ("BACKGROUND",   (0, 0), (-1, -1), colors.HexColor("#FFF7ED")),
                    ("LINEBEFORE",   (0, 0), (0, -1), 4, COLOR_BREAKFAST),
                    ("TOPPADDING",   (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
                    ("LEFTPADDING",  (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("LINEBELOW",    (0, -1), (-1, -1), 0.3, COLOR_BORDER),
                ]))
                story.append(warn_card)
                story.append(Spacer(1, 3))

        doc.build(story, canvasmaker=_NumberedCanvas)
        return buf.getvalue()

    def upload_pdf(self, pdf_bytes: bytes, path: str) -> tuple[str, int]:
        """Upload PDF to Supabase Storage. Returns (signed_url, expires_in_seconds).

        Raises on any failure: an empty or placeholder link looks like success to the UI.
        """
        if not self.supabase:
            raise RuntimeError("PDF storage is not configured")

        bucket = self.supabase.storage.from_("prescriptions")
        bucket.upload(
            path=path,
            file=pdf_bytes,
            file_options={"content-type": "application/pdf", "upsert": "true"},
        )
        result = bucket.create_signed_url(path, 3600)
        signed_url = result.get("signedURL") or result.get("signedUrl") or result.get("signed_url")
        if not signed_url:
            raise RuntimeError("PDF storage returned no download link")
        return signed_url, 3600
