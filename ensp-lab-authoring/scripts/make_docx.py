# -*- coding: utf-8 -*-
"""
make_docx.py — generate standard "实验 XXX" tutorial docx via python-docx.

Exports a Doc helper class wrapping H/P/CMD/TBL/PIC/CAP so authoring a new
lab tutorial becomes fill-in-the-blank.

Usage:
    from make_docx import Doc
    d = Doc("实验XXX.docx")
    d.title("实验 XXX", "subtitle")
    d.H(1, "一、实验目的与意义")
    d.P("本实验通过 ...")
    d.CMD(["[AC1]vlan batch 10 101 104", "[AC1]capwap source interface Vlanif 10"])
    d.TBL([["设备","端口"], ["AR2","2003"]])
    d.PIC("拓扑图.png", w_cm=16)
    d.CAP("图1：实验组网图")
    d.save()
"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


class Doc:
    def __init__(self, out_path, font="Microsoft YaHei", size=11):
        self.out = out_path
        self.doc = Document()
        s = self.doc.styles["Normal"]
        s.font.name = font
        s.font.size = Pt(size)

    # ---- title / subtitle ----
    def title(self, main, sub=None, main_pt=22, sub_pt=16):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(main)
        r.bold = True; r.font.size = Pt(main_pt); r.font.name = "Microsoft YaHei"
        if sub:
            p2 = self.doc.add_paragraph()
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r2 = p2.add_run(sub)
            r2.bold = True; r2.font.size = Pt(sub_pt); r2.font.name = "Microsoft YaHei"
            r2.font.color.rgb = RGBColor(0x3A, 0x6F, 0xB0)

    # ---- heading ----
    def H(self, level, text):
        p = self.doc.add_heading(text, level=level)
        for r in p.runs:
            r.font.name = "Microsoft YaHei"
        return p

    # ---- paragraph ----
    def P(self, text, bold=False):
        p = self.doc.add_paragraph()
        r = p.add_run(text)
        r.font.name = "Microsoft YaHei"
        r.font.size = Pt(11)
        if bold: r.bold = True
        return p

    # ---- command block (single-line mono) ----
    def CMD_line(self, text):
        p = self.doc.add_paragraph()
        r = p.add_run(text)
        r.font.name = "Consolas"
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(0x2B, 0x57, 0x97)
        return p

    def CMD(self, lines):
        for ln in lines:
            self.CMD_line(ln)

    # ---- picture ----
    def PIC(self, path, w_cm=15):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        r.add_picture(path, width=Cm(w_cm))
        return p

    # ---- caption ----
    def CAP(self, text):
        p = self.doc.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.size = Pt(10); r.font.name = "Microsoft YaHei"
            r.font.color.rgb = RGBColor(0x70, 0x70, 0x70)
        return p

    # ---- table ----
    def TBL(self, rows, header=True, style="Light Grid Accent 1"):
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = style
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                cell = t.cell(i, j)
                cell.text = str(v)
                for para in cell.paragraphs:
                    for r in para.runs:
                        r.font.name = "Microsoft YaHei"
                        r.font.size = Pt(10)
                        if i == 0 and header: r.bold = True
        return t

    # ---- save ----
    def save(self, path=None):
        self.doc.save(path or self.out)
        return path or self.out


if __name__ == "__main__":
    # minimal self-test
    d = Doc("demo.docx")
    d.title("演示", "python-docx helper class")
    d.H(1, "一、标题")
    d.P("这是一段正文。")
    d.CMD(["[R1]sysname R1", "[R1]interface GigabitEthernet 0/0/0"])
    d.TBL([["设备", "端口"], ["AR1", "2002"]])
    d.save()
    print("demo.docx saved")
