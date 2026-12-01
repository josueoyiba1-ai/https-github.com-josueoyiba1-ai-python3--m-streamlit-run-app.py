# Financial Analytics AI — V1.0 (candidate à la publication)

Projet académique MSc 2 Finance d’entreprise et ingénierie financière — IA et automatisation.

## Objectif
Transformer des états financiers Excel ou PDF en ratios contrôlés, graphiques et diagnostic IA facultatif. Python calcule, OpenAI interprète, l'utilisateur valide.

## Installation locale (Python 3.11 recommandé)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```
Sur Mac, pour OCR : `brew install tesseract tesseract-lang`. Pour activer l'historique exclusivement en local individuel : `FINANCE_ENABLE_HISTORY=1 python -m streamlit run app.py`.

## Démonstration
Importer `demo/etats_fictifs.xlsx` (données fictives, millions d'euros). Vérifier les montants puis confirmer. Résultats 2025 attendus : ROE 16,67 %, marge nette 5 %, dette/EBITDA 1,6x, FRNG 25, BFR 15, trésorerie nette 10. Les agrégats sont simplifiés pour illustrer le calcul. Les postes manquants restent non calculables. Tester les exports PDF et Excel. L'IA est facultative.

## Architecture
`app.py` interface ; `extraction.py` lecture et contrôles ; `finance.py` ratios ; `ai_analysis.py` API Responses ; `features.py` exports et SQLite. Tests `test_*.py`, workflow GitHub Actions. `packages.txt` installe Tesseract sur Streamlit Cloud.

## Publication
Créer un dépôt GitHub vide, puis suivre les instructions dans PUBLICATION.md. Sur Streamlit Community Cloud, sélectionner ce dépôt, branche main et app.py. L'historique est désactivé par défaut pour éviter la divulgation entre visiteurs. Ne pas l'activer sur un serveur partagé. Utiliser uniquement des données fictives sur la démonstration publique. Ne jamais publier de clé API, de fichier confidentiel ou de base SQLite. Pour l'IA, chaque utilisateur fournit sa propre clé dans le champ masqué ; facturation API distincte. Modèle configurable selon accès. Aucun appel réel vérifié.

## Conventions et limites
Excel : première colonne Poste, colonnes suivantes années. PDF : lignes séparées par | ou espaces multiples, en-tête Poste et années. OCR limité aux pages sans texte, à vérifier manuellement. ROE/ROA/ROCE sur soldes de clôture ; taux en pourcentage, montants dans l'unité source ; dette brute et trésorerie disponible ; dénominateurs non positifs non calculables. CAF selon postes explicites. Exports Excel en valeurs. SQLite non chiffré, local individuel. Le rapport IA peut contenir des erreurs ; validation humaine obligatoire. Ne pas utiliser seul pour une décision financière. Interface, OCR réel et déploiement à vérifier. Dépendances non verrouillées ; CI à confirmer après publication.
