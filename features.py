import sqlite3, json, io, datetime
from xml.sax.saxutils import escape
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.platypus import SimpleDocTemplate, Paragraph, LongTable, TableStyle, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

def history_save(path, name, results, report=''):
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY, created TEXT, name TEXT, results TEXT, report TEXT)')
        db.execute('INSERT INTO analyses(created,name,results,report) VALUES (?,?,?,?)',(datetime.datetime.now(datetime.timezone.utc).isoformat(),name,results.to_json(orient='records',force_ascii=False),report))

def history_list(path):
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY, created TEXT, name TEXT, results TEXT, report TEXT)')
        return db.execute('SELECT id,created,name,results,report FROM analyses ORDER BY id DESC').fetchall()

def history_delete(path, ident):
    with sqlite3.connect(path) as db:
        db.execute('DELETE FROM analyses WHERE id=?',(ident,))

def excel_export(results, source, report=''):
    wb=Workbook(); wb.remove(wb.active)
    for name,df in [('Indicateurs',results),('Données sources',source),('Diagnostic IA',pd.DataFrame({'Rapport à vérifier':report.splitlines() or ['Non généré']}))]:
        ws=wb.create_sheet(name); ws.append(list(df.columns))
        for row in df.itertuples(index=False,name=None):
            ws.append([None if pd.isna(v) else v for v in row])
            for cell in ws[ws.max_row]:
                if isinstance(cell.value,str): cell.data_type='s'
                elif isinstance(cell.value,float): cell.number_format='#,##0.00'
        for c in ws[1]: c.fill=PatternFill('solid',fgColor='14263D'); c.font=Font(color='FFFFFF',bold=True)
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(85,max(16,max(len(str(c.value or '')) for c in col)+2))
    out=io.BytesIO(); wb.save(out); return out.getvalue()

def pdf_export(results, report=''):
    out=io.BytesIO(); styles=getSampleStyleSheet(); styles['Title'].textColor=colors.HexColor('#14263D')
    story=[Paragraph('Financial Analytics AI',styles['Title']),Paragraph('Rapport financier | Montants dans l’unité source',styles['Normal']),Spacer(1,12)]
    rows=[['Exercice','Indicateur','Valeur','Unité']]
    for r in results.itertuples(): rows.append([str(r.exercice),Paragraph(escape(str(r.indicateur)),styles['Normal']),'N/C' if pd.isna(r.valeur) else f'{r.valeur:,.2f}',str(r.unite)])
    table=LongTable(rows,colWidths=[55,215,100,65],repeatRows=1); table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#14263D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EDF2F7')]),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.extend([table,Spacer(1,16),Paragraph('Diagnostic IA — à vérifier',styles['Heading2'])]); story.extend(Paragraph(escape(line),styles['BodyText']) for line in (report or 'Non généré').splitlines() if line.strip()); SimpleDocTemplate(out,pagesize=A4).build(story); return out.getvalue()
