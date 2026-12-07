import io
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, SimpleDocTemplate, Paragraph, Spacer, KeepTogether

TEMPLATE_STYLES = {
    'classic': {'accent': '#17253b', 'font': 'Helvetica', 'name_size': 22, 'heading_size': 11, 'leading': 15, 'margin': 42, 'section_style': 'underline'},
    'modern': {'accent': '#246b68', 'font': 'Helvetica', 'name_size': 24, 'heading_size': 11, 'leading': 15, 'margin': 42, 'section_style': 'left_bar'},
    'compact': {'accent': '#59645b', 'font': 'Helvetica', 'name_size': 20, 'heading_size': 9, 'body_size': 9, 'leading': 12, 'margin': 34, 'section_style': 'compact', 'section_space': 8, 'heading_space': 4},
    'executive': {'accent': '#343b39', 'font': 'Times-Roman', 'name_size': 24, 'heading_size': 11, 'leading': 15, 'margin': 44, 'title_alignment': 1, 'heading_alignment': 1, 'section_style': 'centered_box'},
    'academic': {'accent': '#7b3b48', 'font': 'Times-Roman', 'name_size': 23, 'heading_size': 11, 'leading': 15, 'margin': 46, 'section_style': 'double_rule', 'section_space': 15},
    'technical': {'accent': '#14726c', 'font': 'Courier', 'name_size': 20, 'heading_size': 10, 'leading': 14, 'margin': 40, 'section_style': 'boxed'},
    'minimalist': {'accent': '#51545a', 'font': 'Helvetica', 'name_size': 21, 'heading_size': 10, 'leading': 16, 'margin': 48, 'section_style': 'plain', 'heading_space': 4, 'section_space': 19},
    'bold': {'accent': '#347047', 'font': 'Helvetica', 'name_size': 25, 'heading_size': 12, 'leading': 15, 'margin': 42, 'section_style': 'filled', 'section_background': '#edf4ee'},
    'elegant': {'accent': '#77516b', 'font': 'Times-Roman', 'name_size': 25, 'heading_size': 11, 'leading': 16, 'margin': 46, 'title_alignment': 1, 'section_style': 'overline', 'section_space': 16},
    'entry-level': {'accent': '#b36d3b', 'font': 'Helvetica', 'name_size': 22, 'heading_size': 11, 'leading': 15, 'margin': 40, 'section_style': 'dotted', 'section_space': 10},
}


class ContactRow(Flowable):
    def __init__(self, contacts, style, accent):
        super().__init__()
        self.contacts = contacts
        self.style = style
        self.accent = colors.HexColor(accent)
        self.icon_size = 9
        self.item_gap = 12
        self.icon_gap = 4
        self.row_gap = 3

    def wrap(self, avail_width, avail_height):
        max_text_width = max(1, avail_width - self.icon_size - self.icon_gap)
        rows = []
        current_row = []
        current_width = 0
        current_height = 0
        for value, icon in self.contacts:
            paragraph = Paragraph(escape(str(value)), self.style)
            natural_width = pdfmetrics.stringWidth(str(value), self.style.fontName, self.style.fontSize)
            text_width = min(max(natural_width, 1), max_text_width)
            _, text_height = paragraph.wrap(text_width, avail_height)
            item_width = self.icon_size + self.icon_gap + text_width
            if current_row and current_width + self.item_gap + item_width > avail_width:
                rows.append((current_row, current_width, current_height))
                current_row = []
                current_width = 0
                current_height = 0
            item_x = current_width + (self.item_gap if current_row else 0)
            current_row.append((paragraph, icon, item_x, text_height, text_width))
            current_width = item_x + item_width
            current_height = max(current_height, self.icon_size, text_height)
        if current_row:
            rows.append((current_row, current_width, current_height))
        self.rows = rows
        self.height = sum(row[2] for row in rows) + max(0, len(rows) - 1) * self.row_gap
        self.width = avail_width
        return self.width, self.height

    def draw(self):
        canvas = self.canv
        top = self.height
        alignment = getattr(self.style, 'alignment', 0)
        for row, row_width, row_height in self.rows:
            left = max(0, (self.width - row_width) / 2) if alignment == 1 else max(0, self.width - row_width) if alignment == 2 else 0
            bottom = top - row_height
            for paragraph, icon, item_x, text_height, text_width in row:
                x = left + item_x
                y = bottom + (row_height - self.icon_size) / 2
                canvas.saveState()
                canvas.setStrokeColor(self.accent)
                canvas.setFillColor(self.accent)
                canvas.setLineWidth(0.8)
                if icon == 'email':
                    canvas.rect(x, y + 1.5, 9, 6, stroke=1, fill=0)
                    canvas.line(x, y + 7.5, x + 4.5, y + 4.5)
                    canvas.line(x + 9, y + 7.5, x + 4.5, y + 4.5)
                elif icon == 'phone':
                    path = canvas.beginPath()
                    path.moveTo(x + 1, y + 7)
                    path.curveTo(x, y + 5, x + 1, y + 1, x + 3, y)
                    path.lineTo(x + 5, y + 2)
                    path.curveTo(x + 4, y + 3, x + 5, y + 5, x + 7, y + 6)
                    path.lineTo(x + 8, y + 4)
                    path.lineTo(x + 9, y + 6)
                    path.curveTo(x + 8, y + 9, x + 4, y + 9, x + 1, y + 7)
                    canvas.drawPath(path, stroke=1, fill=0)
                elif icon == 'location':
                    canvas.circle(x + 4.5, y + 6, 2.5, stroke=1, fill=0)
                    canvas.line(x + 2.8, y + 4.2, x + 4.5, y)
                    canvas.line(x + 6.2, y + 4.2, x + 4.5, y)
                    canvas.circle(x + 4.5, y + 6, 0.7, stroke=0, fill=1)
                elif icon == 'link':
                    canvas.ellipse(x, y + 2, x + 5.5, y + 7, stroke=1, fill=0)
                    canvas.ellipse(x + 3.5, y + 2, x + 9, y + 7, stroke=1, fill=0)
                canvas.restoreState()
                paragraph.drawOn(canvas, x + self.icon_size + self.icon_gap, bottom + (row_height - text_height) / 2)
            top = bottom - self.row_gap


class SectionHeading(Flowable):
    def __init__(self, text, paragraph_style, accent, treatment, background, space_before, space_after):
        super().__init__()
        self.paragraph = Paragraph(escape(text.upper()), paragraph_style)
        self.accent = colors.HexColor(accent)
        self.treatment = treatment
        self.background = colors.HexColor(background) if background else None
        self.spaceBefore = space_before
        self.spaceAfter = space_after
        self.keepWithNext = True

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        self.text_width = max(1, avail_width - (12 if self.treatment == 'left_bar' else 10 if self.treatment in {'centered_box', 'boxed', 'filled'} else 0))
        _, self.text_height = self.paragraph.wrap(self.text_width, avail_height)
        self.height = self.text_height + (8 if self.treatment in {'centered_box', 'boxed', 'filled', 'double_rule'} else 6)
        return self.width, self.height

    def draw(self):
        canvas = self.canv
        treatment = self.treatment
        canvas.saveState()
        canvas.setStrokeColor(self.accent)
        canvas.setFillColor(self.accent)
        canvas.setLineWidth(0.8)
        if treatment == 'underline':
            canvas.line(0, 1, self.width, 1)
        elif treatment == 'left_bar':
            canvas.setLineWidth(3)
            canvas.line(1.5, 2, 1.5, self.height - 2)
        elif treatment in {'centered_box', 'boxed'}:
            canvas.rect(0.5, 1, self.width - 1, self.height - 2, stroke=1, fill=0)
        elif treatment == 'double_rule':
            canvas.line(0, 1, self.width, 1)
            canvas.line(0, 3, self.width, 3)
        elif treatment == 'filled':
            canvas.setFillColor(self.background)
            canvas.rect(0, 1, self.width, self.height - 2, stroke=0, fill=1)
            canvas.setFillColor(self.accent)
            canvas.rect(0, 1, 3, self.height - 2, stroke=0, fill=1)
        elif treatment == 'overline':
            canvas.line(0, self.height - 1, self.width, self.height - 1)
        elif treatment == 'dotted':
            canvas.setDash(1.5, 2)
            canvas.line(0, 1, self.width, 1)
            canvas.setDash()
        canvas.restoreState()
        text_x = 7 if treatment == 'left_bar' else 5 if treatment in {'centered_box', 'boxed', 'filled'} else 0
        self.paragraph.drawOn(canvas, text_x, (self.height - self.text_height) / 2)


def export_resume(data):
    style = TEMPLATE_STYLES[data['template']]
    regular, bold = style['font'], 'Helvetica-Bold'
    font_dir = Path('/usr/share/fonts/truetype/dejavu')
    if (font_dir / 'DejaVuSans.ttf').exists():
        font_files = {
            'DejaVu': 'DejaVuSans.ttf', 'DejaVu-Bold': 'DejaVuSans-Bold.ttf',
            'DejaVuSerif': 'DejaVuSerif.ttf', 'DejaVuSerif-Bold': 'DejaVuSerif-Bold.ttf',
            'DejaVuSansMono': 'DejaVuSansMono.ttf', 'DejaVuSansMono-Bold': 'DejaVuSansMono-Bold.ttf',
        }
        for font_name, filename in font_files.items():
            font_path = font_dir / filename
            if font_path.exists() and font_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
        font_pairs = {
            'Helvetica': ('DejaVu', 'DejaVu-Bold'),
            'Times-Roman': ('DejaVuSerif', 'DejaVuSerif-Bold'),
            'Courier': ('DejaVuSansMono', 'DejaVuSansMono-Bold'),
        }
        regular, bold = font_pairs.get(style['font'], ('DejaVu', 'DejaVu-Bold'))
    out = io.BytesIO()
    body = ParagraphStyle('body', fontName=regular, fontSize=style.get('body_size', 10),
                          leading=style['leading'], spaceAfter=4, splitLongWords=True)
    heading = ParagraphStyle('heading', parent=body, fontName=bold, fontSize=style['heading_size'],
                             textColor=colors.HexColor(style['accent']), alignment=style.get('heading_alignment', 0))
    title = ParagraphStyle('name', parent=body, fontName=bold, fontSize=style['name_size'],
                           leading=style['name_size'] + 5, textColor=colors.HexColor(style['accent']),
                           alignment=style.get('title_alignment', 0), spaceAfter=8)
    role = ParagraphStyle('role', parent=body, fontName=bold, fontSize=12,
                          textColor=colors.HexColor(style['accent']),
                          alignment=style.get('title_alignment', 0), spaceAfter=6)
    subtitle = ParagraphStyle('sub', parent=body, fontName=bold, keepWithNext=True)
    contact_style = ParagraphStyle('contact', parent=body, alignment=style.get('title_alignment', 0))
    doc = SimpleDocTemplate(out, pagesize=A4, rightMargin=style['margin'], leftMargin=style['margin'], topMargin=36, bottomMargin=36,
                            title=f"{data['full_name']} - Resume", author=data['full_name'])
    story = []
    def p(value, style=body):
        return Paragraph(escape(str(value)).replace('\n', '<br/>'), style)
    def section_heading(value):
        return SectionHeading(value, heading, style['accent'], style['section_style'],
                              style.get('section_background'), style.get('section_space', 12),
                              style.get('heading_space', 6))
    story.append(p(data['full_name'] or 'Your name', title))
    if data['role_name']:
        story.append(p(data['role_name'], role))
    contacts = [(data[key], icon) for key, icon in [('email', 'email'), ('phone', 'phone'), ('location', 'location'), ('links', 'link')] if data[key]]
    if contacts:
        story.append(ContactRow(contacts, contact_style, style['accent']))
        story.append(Spacer(1, 2))
    optional_sections = {section['id']: section for section in data.get('optional_sections', [])}
    section_titles = {'summary': 'SUMMARY', 'skills': 'SKILLS', 'experience': 'EXPERIENCE',
                      'projects': 'PROJECTS', 'education': 'EDUCATION', 'certifications': 'CERTIFICATIONS'}
    for section in data.get('section_order', ['summary', 'skills', 'experience', 'projects', 'education', 'certifications']):
        if section == 'summary':
            if data['summary']: story.extend([section_heading(section_titles[section]), p(data['summary'])])
        elif section == 'skills':
            if data['skills']: story.extend([section_heading(section_titles[section]), p(', '.join(data['skills']))])
        elif section in ['experience', 'projects', 'education']:
            if not data[section]: continue
            story.append(section_heading(section_titles[section]))
            for entry in data[section]:
                label = ' - '.join(x for x in [entry['title'], entry['organization']] if x)
                if label: story.append(p(label, subtitle))
                meta = ' | '.join(x for x in [' - '.join(x for x in [entry['start'], entry['end']] if x), entry['location']] if x)
                if meta: story.append(p(meta))
                for line in entry['details'].splitlines():
                    if line.strip(): story.append(p('- ' + line.strip().lstrip('-• ')))
                story.append(Spacer(1, 3))
        elif section == 'certifications':
            if data['certifications']:
                story.append(section_heading(section_titles[section]))
                story.extend(p('- ' + item) for item in data['certifications'])
        elif section in optional_sections:
            extra = optional_sections[section]
            if extra['content'].strip():
                story.extend([section_heading(extra['title']), p(extra['content'])])
    doc.build(story)
    return out.getvalue()
