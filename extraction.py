import re, unicodedata, math
from io import BytesIO
import pandas as pd
import fitz

def normalize(s):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c)).split())

LABELS = {normalize(x):x for x in ['Actif immobilisé','Stocks','Créances clients','Trésorerie active','Capitaux propres','Dettes financières','Dettes fournisseurs','Total actif','Total passif',"Chiffre d’affaires","Charges d’exploitation",'Marge brute','EBITDA',"Résultat d’exploitation",'Charges financières','Résultat net','Impôt sur les bénéfices']}
LABELS.update({"chiffre d'affaires":"Chiffre d’affaires", "charges d'exploitation":"Charges d’exploitation", "resultat d'exploitation":"Résultat d’exploitation"})

from finance import EXTRA
LABELS.update({normalize(x):x for x in EXTRA})
LABELS.update({normalize(x.replace("’", "'")):x for x in EXTRA})

def amount(x):
    if pd.isna(x): return None
    s=str(x).strip().replace(' ','').replace('\u202f','').replace('\xa0','').replace('€','').replace('−','-')
    if s.startswith('(') and s.endswith(')'): s='-'+s[1:-1]
    if ',' in s: s=s.replace('.','').replace(',','.')
    try:
        v=float(s)
        return v if math.isfinite(v) else None
    except ValueError: return None

def extract_excel(data):
    rows=[]; warnings=[]
    for sheet, df in pd.read_excel(BytesIO(data),sheet_name=None,header=None,engine='openpyxl').items():
        years={}
        for i,row in df.iterrows():
            vals=row.tolist()
            if not vals: continue
            header={j:str(int(float(v))) for j,v in enumerate(vals[1:],1) if re.fullmatch(r'(?:19|20)\d{2}(?:\.0)?',str(v).strip())}
            if normalize(vals[0]) in ('poste','libelle','rubrique','exercice') and header:
                years=header; continue
            label=LABELS.get(normalize(vals[0]))
            if not label: continue
            if not years: warnings.append(f'{sheet}, ligne {i+1}: en-tête des exercices absent'); continue
            for j,year in years.items():
                v=amount(vals[j]) if j<len(vals) else None
                if v is not None: rows.append((label,year,v,f'{sheet}:{i+1}'))
                else: warnings.append(f'{sheet}:{i+1}, {year}: montant absent ou invalide')
    return finalize(rows,warnings)

def extract_pdf(data, ocr=False):
    rows=[]; warnings=[]
    with fitz.open(stream=data,filetype='pdf') as doc:
        for i,page in enumerate(doc,1):
            text=page.get_text()
            if not text.strip() and ocr:
                try:
                    import pytesseract
                    from PIL import Image
                    pix=page.get_pixmap(dpi=250,alpha=False)
                    text=pytesseract.image_to_string(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),lang='fra+eng',config='--psm 6 -c preserve_interword_spaces=1')
                    warnings.append(f'Page {i}: OCR utilisé, vérifier chaque montant')
                except Exception:
                    warnings.append(f'Page {i}: OCR indisponible ou en échec (Tesseract fra+eng requis)')
            if not text.strip(): warnings.append(f'Page {i}: texte absent, OCR requis'); continue
            years=[]
            for line in text.splitlines():
                parts=re.split(r'\s{2,}|\t|\s*\|\s*',line.strip())
                if normalize(parts[0]) in ('poste','libelle','rubrique','exercice'):
                    years=[v for v in parts[1:] if re.fullmatch(r'(?:19|20)\d{2}',v)]; continue
                label=LABELS.get(normalize(parts[0]))
                if not label: continue
                if not years or len(parts)-1!=len(years): warnings.append(f'Page {i}: colonnes ambiguës pour {label}'); continue
                for year,raw in zip(years,parts[1:]):
                    v=amount(raw)
                    if v is not None: rows.append((label,year,v,f'Page {i}'))
                    else: warnings.append(f'Page {i}: montant invalide {label} {year}')
    return finalize(rows,warnings)

def finalize(rows,warnings):
    df=pd.DataFrame(rows,columns=['poste','exercice','montant','source'])
    if df.empty: warnings.append('Aucune donnée reconnue. Vérifier le format.'); return df,warnings
    for year,g in df.groupby('exercice'):
        if g.poste.duplicated().any(): warnings.append(f'{year}: postes en double, validation manuelle nécessaire'); continue
        d=g.set_index('poste').montant.to_dict()
        if 'Total actif' in d and 'Total passif' in d:
            if not math.isclose(d['Total actif'],d['Total passif'],rel_tol=0,abs_tol=.01): warnings.append(f'{year}: bilan déséquilibré')
        else: warnings.append(f'{year}: contrôle du bilan impossible (totaux manquants)')
    return df,warnings
