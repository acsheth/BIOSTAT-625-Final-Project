"""Apply compact, plain Word styles after rendering the shared R Markdown source."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH

path=Path(__file__).resolve().parent/'final_report.docx'
doc=Document(path)
for section in doc.sections:
    section.top_margin=section.bottom_margin=Inches(.65)
    section.left_margin=section.right_margin=Inches(.7)
for style in doc.styles:
    if style.type==1:
        style.font.name='Times New Roman'
        style.font.size=Pt(10)
        style.font.color.rgb=RGBColor(0,0,0)
        style.font.underline=False
        for border in list(style.element.iter(qn('w:pBdr'))):
            border.getparent().remove(border)
doc.styles['Normal'].paragraph_format.space_after=Pt(5)
doc.styles['Normal'].paragraph_format.line_spacing=1.0
doc.styles['Title'].font.size=Pt(16)
for style in doc.styles:
    if style.name in ['Heading 1','Heading 2','Heading 3']:
        style.font.size=Pt(11)
        style.font.bold=True
        style.paragraph_format.space_before=Pt(8)
        style.paragraph_format.space_after=Pt(4)
figure_number=table_number=0
for p in doc.paragraphs:
    for border in list(p._p.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    if p.style.name=='Image Caption':
        figure_number+=1
        if not p.text.startswith('Figure '):
            p.runs[0].text=f'Figure {figure_number}. '+p.runs[0].text
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    if p.style.name=='Table Caption':
        table_number+=1
        if not p.text.startswith('Table '):
            p.runs[0].text=f'Table {table_number}. '+p.runs[0].text
        p.paragraph_format.keep_with_next=True
    if p.style.name=='Captioned Figure':
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next=True
    if p.text.strip().startswith(('Figure ','Table ')):
        p.paragraph_format.space_before=Pt(2)
        p.paragraph_format.space_after=Pt(5)
        for run in p.runs:
            run.font.size=Pt(9)
for ti,table in enumerate(doc.tables):
    table.autofit=False
    widths=([1.3,1.75,.6,1.45,.8] if ti==0 else [1.5,.85,1.2,1.1,.7])
    for col,width in zip(table.columns,widths):
        col.width=Inches(width)
    for ri,row in enumerate(table.rows):
        row.height=None
        row.height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for ci,cell in enumerate(row.cells):
            cell.width=Inches(widths[ci])
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next=(ri < len(table.rows)-1)
                p.paragraph_format.space_after=Pt(2)
                p.paragraph_format.space_before=Pt(2)
                for run in p.runs:
                    run.font.size=Pt(9)
doc.save(path)
print(path)
