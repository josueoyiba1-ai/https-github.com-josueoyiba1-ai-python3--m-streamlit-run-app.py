import pandas as pd
import math
EXTRA = ['Ressources stables','Actif circulant hors trésorerie','Passif circulant hors trésorerie','Actif circulant','Dettes à court terme','Trésorerie passive','Charges d’intérêts','Capitaux employés','Taux d’impôt (%)','Dotations non décaissables','Reprises non encaissables','Valeur nette des actifs cédés','Produits de cession','Quotes-parts de subventions virées au résultat']

def analyze(df):
    rows=[]
    previous=None; previous_year=None
    for year,g in df.groupby('exercice',sort=True):
        d={k:float(v.iloc[0]) for k,v in g.groupby('poste').montant if len(v)==1 and math.isfinite(float(v.iloc[0]))}
        def get(k): return d.get(k)
        def calc(fn,*keys):
            vals=[get(k) for k in keys]
            return fn(*vals) if all(v is not None for v in vals) else None
        def ratio(a,b,scale=1): return a/b*scale if a is not None and b is not None and b>0 else None
        def add(name,value,unit='montant'):
            rows.append(dict(exercice=year,indicateur=name,valeur=value,unite=unit,statut='Calculé' if value is not None else 'Non calculable'))
        fr=calc(lambda a,b:a-b,'Ressources stables','Actif immobilisé'); bfr=calc(lambda a,b:a-b,'Actif circulant hors trésorerie','Passif circulant hors trésorerie')
        add('FRNG',fr); add('BFR',bfr); add('Trésorerie nette',fr-bfr if fr is not None and bfr is not None else None)
        ca=get('Chiffre d’affaires'); cp=get('Capitaux propres'); actif=get('Total actif'); rn=get('Résultat net'); ebit=get('Résultat d’exploitation'); debt=get('Dettes financières'); cash=get('Trésorerie active')
        for name,a,b in [('ROE',rn,cp),('ROA',rn,actif),('Marge brute',get('Marge brute'),ca),('Marge EBITDA',get('EBITDA'),ca),('Marge opérationnelle',ebit,ca),('Marge nette',rn,ca),('Autonomie financière',cp,actif)]: add(name,ratio(a,b,100),'%')
        tax=get('Taux d’impôt (%)'); add('ROCE',ratio(ebit*(1-tax/100) if ebit is not None and tax is not None and 0<=tax<=100 else None,get('Capitaux employés'),100),'%')
        add('Croissance du CA',ratio(ca-previous if ca is not None and previous is not None and int(year)==int(previous_year)+1 else None,previous,100),'%')
        previous=ca; previous_year=year
        add('Gearing net',ratio(debt-cash if debt is not None and cash is not None else None,cp,100),'%')
        for name,a,b in [('Levier financier',actif,cp),('Dette financière / EBITDA',debt,get('EBITDA')),('Couverture des intérêts',ebit,get('Charges d’intérêts')),('Liquidité générale',get('Actif circulant'),get('Dettes à court terme')),('Liquidité réduite',calc(lambda a,b:a-b,'Actif circulant','Stocks'),get('Dettes à court terme')),('Liquidité immédiate',cash,get('Dettes à court terme'))]: add(name,ratio(a,b),'x')
        add('CAF',calc(lambda a,b,c,d,e,f:a+b-c+d-e-f,'Résultat net','Dotations non décaissables','Reprises non encaissables','Valeur nette des actifs cédés','Produits de cession','Quotes-parts de subventions virées au résultat'))
    return pd.DataFrame(rows,columns=['exercice','indicateur','valeur','unite','statut'])
