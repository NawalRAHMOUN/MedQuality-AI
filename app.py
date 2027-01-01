
import streamlit as st
import requests
import uuid
from pathlib import Path
from datetime import datetime

from modules import database
from modules.analyzer import classify_document, analyze_text
from modules.report_generator import create_report
import pymupdf

BASE = Path(__file__).parent
UPLOAD_DIR = BASE / "data" / "documents"
REPORT_DIR = BASE / "06_Rapports"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

API_URL = "http://127.0.0.1:8000/question"

st.set_page_config(
    page_title="MedQuality AI",
    page_icon="🩺",
    layout="wide"
)

database.init_db()

st.markdown("""
<style>
.main {background-color: #F5F8FC;}
.block-container {padding-top: 1.5rem;}
h1, h2, h3 {color: #153B50;}
</style>
""", unsafe_allow_html=True)

st.sidebar.title("🩺 MedQuality AI")
st.sidebar.caption("Qualité • Réglementation • Vigilance")

page = st.sidebar.radio(
    "Navigation",
    [
        "Tableau de bord",
        "Dispositifs médicaux",
        "Documents & analyses",
        "Assistant réglementaire",
        "Assurance qualité & CAPA",
        "Veille réglementaire",
        "Historique & rapports"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Prototype académique — M2")

# --------------------------------------------------
# TABLEAU DE BORD
# --------------------------------------------------

if page == "Tableau de bord":
    st.title("MedQuality AI")
    st.subheader(
        "Plateforme d'aide à l'assurance qualité et "
        "à la conformité réglementaire des dispositifs médicaux"
    )

    devices = database.get_devices()
    documents = database.get_documents()
    analyses = database.get_analyses()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Dispositifs enregistrés", len(devices))
    c2.metric("Documents analysés", len(analyses))
    c3.metric("Passages réglementaires", "781")
    c4.metric("Composantes juridiques", "94")

    st.info(
        "Bienvenue dans MedQuality AI, prototype académique "
        "combinant gestion documentaire, contrôles qualité "
        "et intelligence artificielle réglementaire."
    )

    st.subheader("Modules de la plateforme")
    a, b, c = st.columns(3)

    with a:
        st.markdown("### ⚖️ Assistant réglementaire")
        st.write("Interrogation du corpus MDR avec Qwen et RAG.")

    with b:
        st.markdown("### 🛡️ Assurance qualité & CAPA")
        st.write("Contrôles documentaires et suivi des constats.")

    with c:
        st.markdown("### 🔔 Veille réglementaire")
        st.write("Espace de suivi des sources réglementaires.")

    st.caption(
        "Les résultats sont exploratoires et nécessitent "
        "une validation humaine."
    )

# --------------------------------------------------
# DISPOSITIFS MEDICAUX
# --------------------------------------------------

elif page == "Dispositifs médicaux":
    st.title("🩺 Gestion des dispositifs médicaux")

    with st.form("device_form"):
        st.subheader("Enregistrer un dispositif")

        name = st.text_input("Nom du dispositif *")
        category = st.text_input("Catégorie")
        manufacturer = st.text_input("Fabricant")
        device_class = st.selectbox(
            "Classe du dispositif",
            ["Non renseignée", "Classe I", "Classe IIa",
             "Classe IIb", "Classe III"]
        )
        purpose = st.text_area("Destination prévue")

        submitted = st.form_submit_button("Enregistrer")

        if submitted:
            if name.strip():
                database.add_device(
                    name.strip(),
                    category,
                    manufacturer,
                    device_class,
                    purpose
                )
                st.success("Dispositif enregistré.")
                st.rerun()
            else:
                st.error("Le nom du dispositif est obligatoire.")

    st.divider()
    st.subheader("Dispositifs enregistrés")

    devices = database.get_devices()

    if devices:
        st.dataframe(
            [
                {
                    "Nom": d["name"],
                    "Catégorie": d["category"],
                    "Fabricant": d["manufacturer"],
                    "Classe": d["device_class"],
                    "Destination": d["intended_purpose"]
                }
                for d in devices
            ],
            use_container_width=True
        )
    else:
        st.info("Aucun dispositif enregistré pour le moment.")

# --------------------------------------------------
# DOCUMENTS ET ANALYSES
# --------------------------------------------------

elif page == "Documents & analyses":
    st.title("📄 Gestion documentaire et analyses")

    devices = database.get_devices()

    if not devices:
        st.warning(
            "Enregistrez d'abord un dispositif dans "
            "la rubrique « Dispositifs médicaux »."
        )
    else:
        device_options = {
            f'{d["name"]} — {d["device_class"]} (ID {d["id"]})': d["id"]
            for d in devices
        }

        with st.form("document_form"):
            selected_device = st.selectbox(
                "Dispositif associé",
                list(device_options.keys())
            )
            uploaded = st.file_uploader(
                "Importer un document PDF",
                type=["pdf"]
            )
            submitted = st.form_submit_button(
                "Importer et analyser le document"
            )

        if submitted:
            if uploaded is None:
                st.error("Veuillez sélectionner un PDF.")
            else:
                try:
                    with st.spinner("Extraction et contrôles documentaires..."):
                        filename = Path(uploaded.name).name
                        unique_name = f"{uuid.uuid4().hex}_{filename}"
                        saved_path = UPLOAD_DIR / unique_name
                        saved_path.write_bytes(uploaded.getvalue())

                        doc = pymupdf.open(saved_path)
                        extracted_text = "\n".join(
                            p.get_text("text") for p in doc
                        ).strip()
                        doc.close()

                        doc_type = classify_document(
                            extracted_text, filename
                        )
                        findings = analyze_text(
                            extracted_text, doc_type
                        )

                        database.add_document(
                            device_options[selected_device],
                            filename,
                            str(saved_path),
                            doc_type,
                            extracted_text
                        )

                        documents = database.get_documents()
                        document_id = documents[0]["id"]

                        database.save_analysis(
                            document_id,
                            filename,
                            doc_type,
                            findings
                        )

                    st.success(
                        f"Document importé. {len(extracted_text)} "
                        "caractères extraits."
                    )
                    st.write("Type documentaire proposé :", doc_type)
                    st.write("Nombre de constats :", len(findings))

                    for finding in findings:
                        with st.container(border=True):
                            st.markdown(f"**{finding['title']}**")
                            st.write(finding["description"])
                            st.caption(
                                f"Niveau : {finding['level']}"
                            )

                    if not extracted_text:
                        st.warning(
                            "Aucun texte extrait. Le PDF peut être "
                            "scanné ou contenir principalement des images."
                        )

                    st.info(
                        "Les contrôles réalisés sont exploratoires "
                        "et ne constituent pas une preuve de conformité."
                    )

                except Exception as e:
                    st.error(f"Erreur lors du traitement : {e}")

    st.divider()
    st.subheader("Documents enregistrés")

    documents = database.get_documents()

    if documents:
        st.dataframe(
            [
                {
                    "Document": d["filename"],
                    "Dispositif": d["device_name"],
                    "Type proposé": d["doc_type"],
                    "Date": d["created_at"]
                }
                for d in documents
            ],
            use_container_width=True
        )
    else:
        st.info("Aucun document importé.")

# --------------------------------------------------
# ASSISTANT REGLEMENTAIRE
# --------------------------------------------------

elif page == "Assistant réglementaire":
    st.title("⚖️ Assistant réglementaire IA")
    st.write(
        "Interrogez le corpus réglementaire des dispositifs médicaux "
        "à l'aide du modèle génératif Qwen et du système RAG."
    )

    question = st.text_area(
        "Votre question réglementaire",
        placeholder=(
            "Ex. : Quelles sont les obligations du fabricant "
            "concernant l'article 10 §9 du MDR ?"
        ),
        height=110
    )

    if st.button("Générer la réponse", type="primary"):
        if not question.strip():
            st.warning("Veuillez saisir une question.")
        else:
            try:
                with st.spinner("Interrogation du moteur IA..."):
                    response = requests.post(
                        API_URL,
                        json={"question": question},
                        timeout=300
                    )

                if response.ok:
                    data = response.json()

                    st.subheader("Réponse de MedQuality AI")
                    st.markdown(data.get("reponse", ""))

                    st.divider()
                    st.subheader("Traçabilité des sources")

                    for source in data.get("sources", []):
                        with st.container(border=True):
                            st.markdown(
                                f"**{source.get('reference', 'Source réglementaire')}**"
                            )

                            for key, label in [
                                ("document", "Document"),
                                ("article", "Article"),
                                ("paragraphe", "Paragraphe"),
                                ("type_source", "Nature de la source")
                            ]:
                                if source.get(key):
                                    st.write(f"{label} : {source[key]}")

                    st.warning(
                        "Prototype académique : les réponses générées "
                        "peuvent comporter des erreurs ou omissions. "
                        "Une validation humaine est indispensable."
                    )
                else:
                    st.error(
                        f"Erreur API : HTTP {response.status_code}"
                    )

            except requests.RequestException as e:
                st.error(
                    f"Connexion au moteur IA impossible : {e}. "
                    "Vérifiez que l'API est démarrée."
                )

# --------------------------------------------------
# ASSURANCE QUALITE ET CAPA
# --------------------------------------------------

elif page == "Assurance qualité & CAPA":
    st.title("🛡️ Assurance qualité & CAPA")
    st.write(
        "Consultation des constats issus des contrôles documentaires "
        "et suivi de leur statut de revue."
    )

    analyses = database.get_analyses()

    if not analyses:
        st.info(
            "Aucune analyse disponible. Importez d'abord un document PDF."
        )
    else:
        for analysis in analyses:
            with st.expander(
                f"{analysis['filename']} — {analysis['created_at']}"
            ):
                st.write("Type documentaire :", analysis["doc_type"])

                for finding in analysis["findings"]:
                    st.markdown(f"**{finding['title']}**")
                    st.write(finding["description"])
                    st.caption(
                        f"Niveau : {finding['level']} | "
                        f"Statut : {finding['review_status']}"
                    )

                    with st.form(
                        f"status_{finding['id']}"
                    ):
                        new_status = st.selectbox(
                            "Statut de revue",
                            [
                                "À examiner",
                                "En cours",
                                "Validé",
                                "Non retenu"
                            ],
                            index=[
                                "À examiner",
                                "En cours",
                                "Validé",
                                "Non retenu"
                            ].index(finding["review_status"])
                            if finding["review_status"] in [
                                "À examiner", "En cours",
                                "Validé", "Non retenu"
                            ] else 0
                        )

                        if st.form_submit_button("Mettre à jour"):
                            database.update_finding_status(
                                finding["id"], new_status
                            )
                            st.success("Statut mis à jour.")
                            st.rerun()

# --------------------------------------------------
# VEILLE REGLEMENTAIRE
# --------------------------------------------------

elif page == "Veille réglementaire":
    st.title("🔔 Veille réglementaire")
    st.write(
        "Espace de suivi des textes européens et français "
        "relatifs aux dispositifs médicaux."
    )

    st.markdown("### Sources de référence")

    st.markdown(
        "- [EUR-Lex — Législation de l'Union européenne]"
        "(https://eur-lex.europa.eu/)\n"
        "- [Commission européenne — Dispositifs médicaux]"
        "(https://health.ec.europa.eu/medical-devices-sector_en)\n"
        "- [ANSM — Dispositifs médicaux]"
        "(https://ansm.sante.fr/)"
    )

    st.info(
        "La consultation des sources est proposée ici. "
        "La collecte automatique quotidienne et l'analyse "
        "des changements réglementaires ne sont pas encore intégrées."
    )

    st.caption(
        "Sources à vérifier régulièrement par l'utilisateur."
    )

# --------------------------------------------------
# HISTORIQUE ET RAPPORTS
# --------------------------------------------------

elif page == "Historique & rapports":
    st.title("📊 Historique des analyses et rapports")

    analyses = database.get_analyses()

    if not analyses:
        st.info("Aucune analyse enregistrée.")
    else:
        for analysis in analyses:
            with st.expander(
                f"{analysis['filename']} — {analysis['created_at']}"
            ):
                st.write("Type :", analysis["doc_type"])
                st.write(
                    "Nombre de constats :",
                    len(analysis["findings"])
                )

                if st.button(
                    "Générer le rapport PDF",
                    key=f"report_{analysis['id']}"
                ):
                    try:
                        report_path = REPORT_DIR / (
                            f"rapport_analyse_{analysis['id']}.pdf"
                        )

                        create_report(
                            report_path,
                            analysis["filename"],
                            analysis["doc_type"],
                            analysis["findings"]
                        )

                        st.success("Rapport PDF généré.")

                        st.download_button(
                            "Télécharger le rapport",
                            data=report_path.read_bytes(),
                            file_name=report_path.name,
                            mime="application/pdf",
                            key=f"download_{analysis['id']}"
                        )

                    except Exception as e:
                        st.error(f"Erreur de génération : {e}")

st.sidebar.divider()
st.sidebar.caption("MedQuality AI — Prototype académique M2")
