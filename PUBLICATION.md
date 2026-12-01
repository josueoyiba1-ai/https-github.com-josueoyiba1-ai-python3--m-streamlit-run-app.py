# Publication GitHub et Streamlit
1. Créer un dépôt vide nommé financial-analytics-ai sur https://github.com/new (privé initialement si souhaité). Ne pas initialiser avec README.
2. Dans le dossier décompressé, exécuter :
```bash
git init -b main
git add .
git status
git diff --cached --stat
git commit -m "Release candidate V1.0 - Financial Analytics AI"
git remote add origin https://github.com/VOTRE_IDENTIFIANT/financial-analytics-ai.git
git push -u origin main
```
Remplacer VOTRE_IDENTIFIANT. Vérifier les fichiers avant commit. Authentification GitHub requise. Vérifier Actions et les tests. Aucun dépôt n'a été créé automatiquement.
3. Sur https://share.streamlit.io/ connecter GitHub, créer une application depuis le dépôt, choisir main et app.py. Choisir Python 3.11 si disponible. Ne pas configurer de clé API partagée pour la démonstration publique. Vérifier les journaux et tester l'application avec le classeur fictif. Copier l'URL réellement attribuée.
4. Recette : Excel, PDF textuel, OCR réel, ratios attendus, exports, API réelle avec autorisation et clé personnelle, historique uniquement local. Vérifier que deux sessions publiques ne partagent pas d'historique. Après validation, créer une release GitHub v1.0.0.
