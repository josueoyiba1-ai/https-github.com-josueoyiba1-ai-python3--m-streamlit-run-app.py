import streamlit as st
import os, hashlib
import pandas as pd
import plotly.express as px
from features import history_save, history_list, history_delete, excel_export, pdf_export
from ai_analysis import generate_report
from extraction import extract_excel,extract_pdf
st.set_page_config(page_title='Analyse financière IA',layout='wide')
st.markdown("""<style>.stApp {background:#f4f6fa;color:#14263d} [data-testid="stSidebar"] {background:#e8edf5} [data-testid="stMetric"] {background:white;border:1px solid #dce3ed;border-top:3px solid #b89a56;padding:16px;border-radius:10px} h1,h2,h3 {color:#14263d}</style>""",unsafe_allow_html=True)
st.title('Financial Analytics AI')
st.caption('FINANCE INTELLIGENCE  /  V1.0')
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
f=st.file_uploader('Importer un fichier Excel ou PDF',type=['xlsx','pdf'])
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
