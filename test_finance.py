import pandas as pd
from finance import analyze

def data(d,year='2025'):
    return pd.DataFrame([(k,year,v) for k,v in d.items()],columns=['poste','exercice','montant'])
def test_ratios():
    r=analyze(data({'Résultat net':10,'Capitaux propres':60,'Total actif':180,'Chiffre d’affaires':200,'EBITDA':25,'Dettes financières':40,'Trésorerie active':10})).set_index('indicateur').valeur
    assert abs(r['ROE']-100/6)<1e-8 and r['Marge nette']==5 and r['Dette financière / EBITDA']==1.6 and r['Gearing net']==50
    assert pd.isna(r['CAF'])
def test_balance():
    r=analyze(data({'Ressources stables':100,'Actif immobilisé':80,'Actif circulant hors trésorerie':50,'Passif circulant hors trésorerie':35})).set_index('indicateur').valeur
    assert r['FRNG']==20 and r['BFR']==15 and r['Trésorerie nette']==5

def test_growth_and_zero():
    r=analyze(pd.concat([data({'Chiffre d’affaires':100},'2024'),data({'Chiffre d’affaires':120,'Capitaux propres':0,'Résultat net':5})])).set_index(['exercice','indicateur']).valeur
    assert r['2025','Croissance du CA']==20 and pd.isna(r['2025','ROE'])
