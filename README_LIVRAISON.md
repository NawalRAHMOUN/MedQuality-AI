# MedQuality AI

## Présentation
MedQuality AI est un prototype académique d'aide à la qualité et à la
conformité réglementaire des dispositifs médicaux.

Il associe une application Streamlit, une API FastAPI, un modèle
Qwen 2.5 1.5B Instruct et un système RAG fondé sur un corpus
réglementaire, notamment le règlement européen MDR 2017/745.

## Fonctionnalités
- Tableau de bord
- Gestion des dispositifs médicaux
- Import et analyse exploratoire de documents PDF
- Assistant réglementaire avec recherche RAG
- Suivi des constats qualité et CAPA
- Accès aux sources réglementaires
- Génération de rapports PDF

## Architecture
- app.py : interface Streamlit unifiée
- api_medquality.py : API du moteur IA
- modules/database.py : stockage SQLite
- modules/analyzer.py : analyse documentaire exploratoire
- modules/report_generator.py : génération des rapports PDF

## Lancement dans un environnement Python
Installer les dépendances :
    pip install -r requirements_deploiement.txt

Démarrer l'API :
    uvicorn api_medquality:app --host 0.0.0.0 --port 8000

Dans un second terminal, démarrer l'interface :
    streamlit run app.py

L'API doit être accessible à l'adresse configurée dans l'application.

## Modèle et données
Le modèle Qwen 2.5 1.5B Instruct est pré-entraîné.
Le projet utilise un mécanisme RAG pour rechercher des passages
réglementaires avant de générer les réponses.

Les jeux de données préparés ne signifient pas qu'un fine-tuning
du modèle a été effectué.

## Limites
Prototype académique non certifié.
Les analyses documentaires sont exploratoires et heuristiques.
Les réponses générées peuvent comporter des erreurs ou omissions.
Toute interprétation réglementaire doit être validée par un humain.
La veille quotidienne automatisée n'est pas intégrée à cette version.