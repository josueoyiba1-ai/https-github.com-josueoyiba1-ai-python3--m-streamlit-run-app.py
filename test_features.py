import pandas as pd, io, fitz
from openpyxl import load_workbook
from features import *
def sample(): return pd.DataFrame([dict(exercice='2025',indicateur='ROE',valeur=12.5,unite='%',statut='Calculé')])
def test_history(tmp_path):
    p=tmp_path/'db.sqlite3'; history_save(p,'test',sample(),'rapport'); r=history_list(p); assert r[0][2]=='test'; history_delete(p,r[0][0]); assert not history_list(p)
def test_excel():
    wb=load_workbook(io.BytesIO(excel_export(sample(),pd.DataFrame({'poste':['=1+1']}),'rapport'))); assert wb['Indicateurs']['C2'].value==12.5; assert wb['Données sources']['A2'].data_type=='s'
def test_pdf():
    with fitz.open(stream=pdf_export(sample(),'rapport'),filetype='pdf') as d: assert 'ROE' in d[0].get_text()
