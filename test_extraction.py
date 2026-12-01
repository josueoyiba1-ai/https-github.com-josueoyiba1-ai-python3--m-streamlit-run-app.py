from io import BytesIO
import pandas as pd
import fitz
from extraction import extract_excel,extract_pdf,amount

def test_amount():
    assert amount('1 234,50')==1234.5
    assert amount('(100)')==-100
    assert amount('') is None

def test_excel():
    b=BytesIO(); pd.DataFrame([['Poste',2025,2024],['Total actif',100,90],['Total passif',100,80]]).to_excel(b,index=False,header=False)
    df,w=extract_excel(b.getvalue()); assert len(df)==4; assert w==['2024: bilan déséquilibré']

def test_pdf():
    with fitz.open() as doc:
        p=doc.new_page(); p.insert_text((50,50),'Poste | 2025\nTotal actif | 100\nTotal passif | 100'); data=doc.tobytes()
    df,w=extract_pdf(data); assert len(df)==2; assert not w

def test_scan():
    with fitz.open() as doc:
        doc.new_page(); data=doc.tobytes()
    df,w=extract_pdf(data); assert df.empty; assert any('OCR' in x for x in w)
