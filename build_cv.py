"""Build both one-page CV downloads from index.html (requires lxml and reportlab)."""
from html import escape
from pathlib import Path
from shutil import copyfile

from lxml import html
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
LEFT, RIGHT = 42, 570
WIDTH = RIGHT - LEFT
INK, BURGUNDY, MUTED, LINE = "#191919", "#8B1E22", "#4C4C4C", "#DED8D2"
WEBSITE = "https://yonghaos.github.io/"

def norm(el):
    return " ".join(el.text_content().split())

def node(el, xpath):
    result = el.xpath(xpath)
    if len(result) != 1:
        raise ValueError(f"Expected one match for {xpath!r}; found {len(result)}")
    return result[0]

def draw(c, markup, x, y, width, size=9, leading=10.4, face="Helvetica", color=INK):
    style = ParagraphStyle("entry", fontName=face, fontSize=size, leading=leading,
                           textColor=HexColor(color), alignment=TA_LEFT, splitLongWords=0)
    para = Paragraph(markup, style)
    _, height = para.wrap(width, 1000)
    para.drawOn(c, x, y-height)
    return y-height

def link(text, url):
    return f'<a href="{escape(url,quote=True)}" color="{BURGUNDY}">{escape(text)}</a>'

def section(c, text, y):
    y -= 3.8
    c.setFillColor(HexColor(BURGUNDY)); c.setFont("Helvetica-Bold", 11.4)
    c.drawString(LEFT, y-9, text)
    start = LEFT+stringWidth(text, "Helvetica-Bold", 11.4)+10
    c.setLineWidth(.5); c.setStrokeColor(HexColor(LINE)); c.line(start,y-5.5,RIGHT,y-5.5)
    return y-15

def dated(c, el, y):
    date = norm(node(el,"./span"))
    title = norm(node(el,"./strong"))
    detail = norm(node(el,"./p[1]"))
    col = 135
    date_end = draw(c, escape(date), LEFT,y,col-8,8.1,9.4,color=MUTED)
    body_end = draw(c, "<b>"+escape(title)+"</b> · "+escape(detail), LEFT+col,y,WIDTH-col,8.7,10.1)
    for more in el.xpath("./p[position()>1]"):
        body_end=draw(c,escape(norm(more)),LEFT+col,body_end,WIDTH-col,8.1,9.1,color=MUTED)
    return min(date_end,body_end)-2.4

def build():
    doc = html.fromstring((ROOT/"index.html").read_bytes(),parser=html.HTMLParser(encoding="utf-8"))
    assets = ROOT/"static/assets"; assets.mkdir(parents=True,exist_ok=True)
    out = assets/"Yonghao_Shi_CV_2026.pdf"
    c=Canvas(str(out),pagesize=letter,invariant=1)
    c.setTitle("Yonghao Shi | Curriculum Vitae"); c.setAuthor("Yonghao Shi")
    c.setSubject("Research, publications, awards, and experience")
    c.setFont("Helvetica-Bold",27); c.setFillColor(HexColor(INK)); c.drawString(LEFT,743,"Yonghao Shi")
    email=node(doc,'//*[@id="contact"]//a[starts-with(@href,"mailto:")]')
    for i,(txt,url) in enumerate(((norm(email),email.get("href")),("yonghaos.github.io",WEBSITE))):
        baseline=750-i*13
        c.setFont("Helvetica",9.5); c.setFillColor(HexColor(BURGUNDY)); c.drawRightString(RIGHT,baseline,txt)
        c.linkURL(url,(RIGHT-stringWidth(txt,"Helvetica",9.5),baseline-2,RIGHT,baseline+9))
    y=draw(c,"Ph.D. Student in Computing Science · Simon Fraser University",LEFT,729,WIDTH,11.4,14)
    overview=" ".join(norm(p) for p in doc.xpath('//*[@id="overview"]/p'))
    y=draw(c,escape(overview),LEFT,y-5,WIDTH,9.5,12)
    y=section(c,"Publications",y)
    for article in doc.xpath('//*[@id="publications"]//article'):
        title=norm(node(article,"./h3")); authors=norm(node(article,'./p[@class="pub-authors"]'))
        doi=node(article,'.//a[@class="doi"]')
        venue=norm(node(article,'.//span[@class="venue-label"]'))
        kind=norm(node(article,'.//span[@class="pub-kind"]'))
        details=norm(node(article,'.//span[@class="pub-details"]'))
        x=LEFT+92; w=RIGHT-x
        label_end=draw(c,escape(venue),LEFT,y,85,8.6,10.2,face="Helvetica-Bold",color=BURGUNDY)
        label_end=draw(c,escape(kind),LEFT,label_end-1,85,8.0,9.3,color=MUTED)
        body=draw(c,f'<a href="{escape(doi.get("href"),quote=True)}"><b>{escape(title)}</b></a>',x,y,w,9.6,11.1)
        body=draw(c,escape(authors).replace("Yonghao Shi","<b>Yonghao Shi</b>"),x,body,w,8.8,10.3)
        body=draw(c,escape(details)+" · "+link(norm(doi),doi.get("href")),x,body,w,8.4,10.0,color=MUTED)
        y=min(body,label_end)-2.5
    preprints=doc.xpath('//*[@id="preprints"]//article')
    if preprints:
        y=section(c,"Preprints",y)
        for article in preprints:
            title=norm(node(article,"./h3"))
            authors=norm(node(article,'./p[@class="pub-authors"]'))
            venue=norm(node(article,'.//span[@class="venue-label"]'))
            record=node(article,'.//a[@class="arxiv"]')
            url=record.get("href")
            label_end=draw(c,escape(venue),LEFT,y,85,8.6,10.2,face="Helvetica-Bold",color=BURGUNDY)
            label_end=draw(c,link(norm(record),url),LEFT,label_end-1,85,8.0,9.3)
            body=draw(c,f'<a href="{escape(url,quote=True)}"><b>{escape(title)}</b></a>',LEFT+92,y,WIDTH-92,9.2,11.1)
            body=draw(c,escape(authors).replace("Yonghao Shi","<b>Yonghao Shi</b>"),LEFT+92,body,WIDTH-92,8.8,10.3)
            y=min(body,label_end)-2.5
    manuscripts=doc.xpath('//*[@id="submissions"]//h3')
    if manuscripts:
        y=section(c,"Manuscripts",y)
        for item in manuscripts:
            y=draw(c,escape(norm(item)),LEFT,y,WIDTH,8.9,10.5)
    y=section(c,"Honors & Awards",y)
    for i,article in enumerate(doc.xpath('//*[@id="awards"]//article')):
        h=node(article,"./h3")
        a=h.find("a")
        title=link(norm(h),a.get("href")) if a is not None else escape(norm(h))
        if a is not None:
            project=node(article,'./p[@class="award-project"]')
            y=draw(c,title+" · <i>"+escape(norm(project))+"</i>",LEFT,y,WIDTH,8.7,10.1)
        else:
            y=draw(c,title,LEFT,y,WIDTH,8.7,10.1)
    y=section(c,"Talks & Presentations",y)
    for article in doc.xpath('//*[@id="talks"]//article'):
        label=norm(node(article,"./span")); title=norm(node(article,"./h3")).split(":",1)[0]
        a=article.xpath('.//a[normalize-space(.)="paper"]')
        suffix=" · "+link("paper",a[0].get("href")) if a else ""
        left_end=draw(c,escape(label),LEFT,y,140,8.2,9.6,color=MUTED)
        right_end=draw(c,escape(title)+suffix,LEFT+148,y,WIDTH-148,8.8,10.2)
        y=min(left_end,right_end)-2.6
    for heading,ident in (("Professional Experience","work-history"),("Education","education-history")):
        y=section(c,heading,y)
        for item in doc.xpath(f'//*[@id="{ident}"]/li'):
            y=dated(c,item,y)
    if y<32:
        raise ValueError(f"CV exceeds the one-page layout: {y:.1f} pt remaining")
    c.showPage(); c.save()
    copyfile(out,assets/"Yonghao_Shi_CV.pdf")
    print(f"CV generated: one page; bottom margin {y:.1f} pt")
if __name__=="__main__":
    build()

