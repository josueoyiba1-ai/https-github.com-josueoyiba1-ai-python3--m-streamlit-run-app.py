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
                    
                    st.subheader("Tableau de bord financier")

                    years = sorted(results["exercice"].unique(), reverse=True)

                    selected_year = st.selectbox(
                        "Sélectionner un exercice comptable",
                        years
                    )

                    latest = results[results.exercice == selected_year]

                    previous_years = [y for y in years if y < selected_year]
                    previous_year = max(previous_years) if previous_years else None

                    st.caption(f"Vue d'ensemble financière — {selected_year}")

                    def get_value(label, year, raw=False):
                        if raw:
                            rows = df[
                                (df["poste"] == label) &
                                (df["exercice"] == year)
                            ]
                            field = "montant"
                        else:
                            rows = results[
                                (results["indicateur"] == label) &
                                (results["exercice"] == year)
                            ]
                            field = "valeur"

                        if rows.empty or pd.isna(rows.iloc[0][field]):
                            return None

                        return float(rows.iloc[0][field])

                    kpis = [
                        ("Chiffre d’affaires", "Chiffre d’affaires", True, ""),
                        ("EBITDA", "EBITDA", True, ""),
                        ("Résultat net", "Résultat net", True, ""),
                        ("ROE", "ROE", False, "%"),
                        ("Marge nette", "Marge nette", False, "%"),
                        ("Trésorerie nette", "Trésorerie nette", False, "")
                    ]

                    for start in range(0, len(kpis), 3):
                        cols = st.columns(3)

                        for col, item in zip(cols, kpis[start:start+3]):
                            label, source, raw, unit = item

                            value = get_value(source, selected_year, raw)
                            old = get_value(source, previous_year, raw) if previous_year is not None else None

                            delta = None

                            if value is not None and old is not None:
                                if unit == "%":
                                    delta = f"{value-old:+.2f} pts"
                                elif old != 0:
                                    delta = f"{(value-old)/abs(old)*100:+.2f} %"

                            display = "N/C" if value is None else f"{value:,.2f} {unit}".strip()

                            col.metric(
                                label,
                                display,
                                delta=delta,
                                delta_color="off"
                            )

                    st.divider()
                    st.subheader("Financial Performance Analytics")

                    def premium_chart(fig):
                        fig.update_layout(
                            template="plotly_dark",
                            paper_bgcolor="#252540",
                            plot_bgcolor="#252540",
                            font_color="#F1F5F9",
                            height=350,
                            margin=dict(l=25, r=25, t=55, b=25),
                            showlegend=False
                        )
                        st.plotly_chart(
                            fig,
                            use_container_width=True
                        )
                    col1, col2 = st.columns(2)

                    with col1:
                        ca = df[
                        df["poste"] == "Chiffre d’affaires"
                    ].dropna(subset=["montant"]).sort_values("exercice")

                        if not ca.empty:
                            fig = px.bar(
                                ca,
                                x="exercice",
                                y="montant",
                                title="Évolution du chiffre d'affaires",
                                text_auto=".2f",
                                color_discrete_sequence=["#8B5CF6"]
                            )
                            fig.update_xaxes(type="category")
                            premium_chart(fig)
                        else:
                            st.info("Chiffre d'affaires indisponible.")

                    with col2:
                        roe = results[
                            results["indicateur"] == "ROE"
                        ].dropna(subset=["valeur"]).sort_values("exercice")
    
                        if not roe.empty:
                            fig = px.line(
                                roe,
                                x="exercice",
                                y="valeur",
                                markers=True,
                                title="Rentabilité financière — ROE",
                                color_discrete_sequence=["#2DD4BF"]
                            )
                            fig.update_traces(
                                line=dict(width=4),
                                marker=dict(size=10)
                            )
                            fig.update_xaxes(type="category")
                            fig.update_yaxes(ticksuffix=" %")
                            premium_chart(fig)
                        else:
                            st.info("ROE indisponible.")

                    col3, col4 = st.columns(2)

                    with col3:
                        equity = get_value(
                            "Capitaux propres", selected_year, True
                        )
                        assets = get_value(
                            "Total actif", selected_year, True
                        )
    
                        if (
                            equity is not None
                            and assets is not None
                            and assets > 0
                            and 0 <= equity <= assets
                        ):
                            fig = px.pie(
                                names=[
                                    "Capitaux propres",
                                    "Autres passifs"
                                ],
                                values=[equity, assets - equity],
                                hole=0.65,
                                title=f"Structure financière — {selected_year}",
                                color_discrete_sequence=[
                                    "#2DD4BF", "#8B5CF6"
                                ]
                            )
                            fig.update_traces(
                                textinfo="label+percent"
                            )
                            premium_chart(fig)
                        else:
                            st.info("Structure financière indisponible.")

                    with col4:
                        cash = results[
                            results["indicateur"] == "Trésorerie nette"
                        ].dropna(subset=["valeur"]).sort_values("exercice")
    
                        if not cash.empty:
                            fig = px.bar(
                                cash,
                                x="exercice",
                                y="valeur",
                                title="Évolution de la trésorerie nette",
                                text_auto=".2f",
                                color_discrete_sequence=["#2DD4BF"]
                            )
                            fig.update_xaxes(type="category")
                            premium_chart(fig)
                        else:
                            st.info("Trésorerie nette indisponible.")      
                    st.divider()
                    st.subheader("Financial Health Score")
                    st.caption(f"Évaluation financière — {selected_year}")

                    def score_ratio(name, low, high, inverse=False):
                        value = get_value(name, selected_year)
                        if value is None or pd.isna(value):
                            return None
                        score = (value - low) / (high - low)
                        score = max(0, min(1, score))
                        return 100 * (1 - score if inverse else score)

                    def average_score(values):
                        if any(v is None for v in values):
                            return None
                        return sum(values) / len(values)

                    dimensions = [
                        ("Rentabilité", 25, average_score([
                            score_ratio("ROE", 0, 20),
                            score_ratio("Marge nette", 0, 15)
                        ])),
                        ("Liquidité", 20, average_score([
                            score_ratio("Liquidité générale", 0.5, 2),
                            score_ratio("Liquidité réduite", 0.3, 1.2)
                        ])),
                        ("Solvabilité", 20,
                         score_ratio("Autonomie financière", 10, 50)),
                        ("Endettement", 20, average_score([
                            score_ratio("Gearing net", 0, 150, True),
                            score_ratio("Dette financière / EBITDA", 0, 5, True)
                        ])),
                        ("Croissance", 15,
                         score_ratio("Croissance du CA", -10, 20))
                    ]

                    available = [
                        (name, weight, score)
                        for name, weight, score in dimensions
                        if score is not None
                    ]

                    coverage = sum(w for _, w, _ in available)

                    if coverage == 100:
                        health_score = sum(
                            w * s for _, w, s in available
                        ) / 100

                        if health_score >= 80:
                            status = "Excellente santé financière"
                            color = "#22C55E"
                        elif health_score >= 65:
                            status = "Bonne santé financière"
                            color = "#2DD4BF"
                        elif health_score >= 50:
                            status = "Situation financière intermédiaire"
                            color = "#EAB308"
                        elif health_score >= 35:
                            status = "Fragilité financière"
                            color = "#F97316"
                        else:
                            status = "Risque financier élevé"
                            color = "#EF4444"

                        import plotly.graph_objects as go

                        score_col, detail_col = st.columns(2)

                        with score_col:
                            fig = go.Figure(go.Indicator(
                                mode="gauge+number",
                                value=health_score,
                                number={"suffix": " / 100"},
                                gauge={
                                    "axis": {"range": [0, 100]},
                                    "bar": {"color": color},
                                    "bgcolor": "#252540",
                                    "borderwidth": 0,
                                    "steps": [
                                        {"range": [0, 35], "color": "#512C38"},
                                        {"range": [35, 50], "color": "#61432E"},
                                        {"range": [50, 65], "color": "#62562E"},
                                        {"range": [65, 80], "color": "#234E50"},
                                        {"range": [80, 100], "color": "#24523B"}
                                    ]
                                }
                            ))
                            premium_chart(fig)
                            st.markdown(f"**{status}**")

                        with detail_col:
                            for name, weight, score in dimensions:
                                st.write(f"{name} — {score:.1f}/100")
                                st.progress(score / 100)

                    else:
                        st.warning(
                            f"Score global non calculable : "
                            f"couverture des données {coverage}%."
                        )
                        for name, weight, score in dimensions:
                            if score is not None:
                                st.write(f"{name} — {score:.1f}/100")
                                st.progress(score / 100)
                            else:
                                st.write(f"{name} — Non calculable")

                    st.caption(
                        "Notation indicative interne, non sectorielle. "
                        "Ne constitue pas une notation de crédit."
                    )

                    st.divider()                    
                    st.subheader("Indicateurs financiers détaillés")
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
