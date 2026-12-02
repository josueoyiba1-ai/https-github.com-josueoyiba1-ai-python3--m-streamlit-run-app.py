import streamlit as st
import os, hashlib
import pandas as pd
import plotly.express as px
from features import history_save, history_list, history_delete, excel_export, pdf_export
from ai_analysis import generate_report
from extraction import extract_excel,extract_pdf
st.set_page_config(page_title='Analyse financière IA',layout='wide')

st.markdown("""
<style>
.stApp {
    background: #101024;
    color: #F1F5F9;
}
[data-testid="stSidebar"] {
    background: #19192F;
}
[data-testid="stHeader"] {
    background: #101024;
}
[data-testid="stMetric"] {
    background: #252540;
    border: 1px solid #3B3B60;
    border-top: 3px solid #2DD4BF;
    border-radius: 14px;
    padding: 20px;
}
.stButton > button,
.stDownloadButton > button {
    background: #7C3AED;
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
}
.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #6D28D9;
    color: white;
}
[data-testid="stFileUploaderDropzone"] {
    background: #252540;
    border: 1px dashed #8B5CF6;
    border-radius: 14px;
}
h1, h2, h3 {
    color: #F1F5F9 !important;
}
.fintech-hero {
    background: linear-gradient(120deg, #252540, #4C1D95);
    border: 1px solid #8B5CF6;
    border-radius: 20px;
    padding: 35px;
    margin-bottom: 30px;
}
.fintech-label {
    color: #2DD4BF;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 3px;
}
.fintech-title {
    color: #FFFFFF;
    font-size: 42px;
    font-weight: 800;
    margin: 12px 0;
}
.fintech-subtitle {
    color: #D8C8FF;
    font-size: 16px;
}
</style>

<div class="fintech-hero">
    <div class="fintech-label">
        FINTECH INTELLIGENCE / V2.0
    </div>
    <div class="fintech-title">
        Financial Analytics AI
    </div>
    <div class="fintech-subtitle">
        Analyse financière intelligente · Automatisation · Reporting
    </div>
</div>
""", unsafe_allow_html=True)
db=os.getenv('FINANCE_DB','analyses.sqlite3')
history_enabled=os.getenv('FINANCE_ENABLE_HISTORY','0')=='1'
with st.sidebar:
    st.header('Espace analyste')
    ocr=st.checkbox('Activer OCR pour PDF scannés')
    st.caption('Historique local non chiffré.' if history_enabled else 'Historique désactivé sur les serveurs partagés.')
    for ident,created,name,raw,report in (history_list(db) if history_enabled else []):
        with st.expander(f'{name} · {created[:10]} · #{ident}'):
            st.download_button('Résultats JSON',raw,f'analyse_{ident}.json',key=f'dl{ident}')
            if report: st.write(report)
            if st.button('Supprimer',key=f'del{ident}'):
                history_delete(db,ident); st.rerun()
st.caption('Extraction et contrôle des états financiers. Montants dans l’unité du document source.')

from pathlib import Path
from io import BytesIO

st.subheader("Votre espace d'analyse")

c1, c2, c3, c4 = st.columns(4)

c1.info("Analyse financière")
c2.info("Diagnostic IA")
c3.info("Extraction OCR")
c4.info("Reporting PDF / Excel")

st.markdown("### Commencer une analyse")

demo_mode = st.checkbox(
    "Lancer une démonstration avec des données fictives"
)

f = st.file_uploader(
    "Importer un fichier Excel ou PDF",
    type=["xlsx", "pdf"]
)

if demo_mode and f is None:
    demo_path = Path(__file__).parent / "demo" / "etats_fictifs.xlsx"

    if demo_path.exists():
        f = BytesIO(demo_path.read_bytes())
        f.name = "etats_fictifs.xlsx"
        st.success("Données de démonstration chargées.")
    else:
        st.error("Fichier de démonstration introuvable.")
if f:
    try:
        df,warnings=extract_pdf(f.getvalue(),ocr=ocr) if f.name.lower().endswith('.pdf') else extract_excel(f.getvalue())
        for w in warnings: st.warning(w)
        st.dataframe(df,use_container_width=True)
        st.caption('Vérifier les montants, les exercices et les unités avant toute analyse.')
        if not df.empty:
            from finance import analyze
            if st.checkbox('Je confirme les montants, unités, périmètres et exercices'):
                if df.duplicated(['poste','exercice']).any() or any('déséquilibré' in w for w in warnings):
                    st.error('Corriger les doublons ou le déséquilibre avant analyse.')
                else:
                    results=analyze(df)
                    st.subheader('Diagnostic financier — ratios et montants')
                    latest=results[results.exercice==results.exercice.max()]
                    for col,indicator in zip(st.columns(4),['ROE','Marge nette','Autonomie financière','Dette financière / EBITDA']):
                        r=latest[latest.indicateur==indicator].iloc[0]; col.metric(indicator,'N/C' if pd.isna(r.valeur) else f'{r.valeur:.2f} {r.unite}')
                    st.dataframe(results,use_container_width=True)
                    choice=st.selectbox('Indicateur à visualiser',results.indicateur.unique())
                    series=results[results.indicateur==choice].dropna(subset=['valeur']).set_index('exercice').valeur
                    if not series.empty: st.plotly_chart(px.line(series.reset_index(),x="exercice",y="valeur",markers=True,template="plotly_white"),use_container_width=True)
                    else: st.info('Données insuffisantes pour cet indicateur.')
                    st.download_button('Exporter les résultats CSV',results.to_csv(index=False).encode('utf-8-sig'),'analyse.csv','text/csv')
                    st.subheader('Diagnostic intelligent — OpenAI')
                    st.info('Seuls les ratios et montants calculés, leurs libellés et exercices sont envoyés à OpenAI. Ne transmettez pas de données confidentielles sans autorisation. Des frais API peuvent s’appliquer.')
                    key=st.text_input('Clé API (facultative si OPENAI_API_KEY est configurée)',type='password')
                    model=st.text_input('Modèle API',value=os.getenv('OPENAI_MODEL','gpt-5.5'))
                    consent=st.checkbox('J’autorise cet envoi de données financières à OpenAI')
                    fingerprint=hashlib.sha256(results.to_csv(index=False).encode()).hexdigest()
                    if st.button('Générer le diagnostic IA',disabled=not consent):
                        st.session_state.pop('ai_report',None)
                        try:
                            with st.spinner('Analyse en cours…'):
                                report=generate_report(results,key or None,model)
                            st.session_state['ai_report']=(fingerprint,report)
                        except ValueError as e:
                            st.error(str(e))
                        except Exception:
                            st.error('Échec API : vérifiez la clé, le modèle, le crédit et la connexion, puis réessayez.')
                    saved=st.session_state.get('ai_report')
                    if consent and saved and saved[0]==fingerprint:
                        st.caption('Rapport IA à vérifier : les conclusions peuvent comporter des erreurs.')
                        st.markdown(saved[1])
                        st.download_button('Exporter le rapport Markdown',saved[1],'diagnostic.md','text/markdown')
                    report=saved[1] if consent and saved and saved[0]==fingerprint else ''
                    st.subheader('Exports et archivage')
                    a,b=st.columns(2)
                    a.download_button('Rapport PDF',pdf_export(results,report),'analyse.pdf','application/pdf')
                    b.download_button('Classeur Excel',excel_export(results,df,report),'analyse.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                    if history_enabled and st.button('Enregistrer dans l’historique local'):
                        history_save(db,f.name,results,report); st.rerun()
    except Exception as e: st.error(f'Extraction impossible : {e}')
