import fitz
import re

def extract_pdf_text(path):
    doc = fitz.open(path)
    pages = []
    for page in doc:
        pages.append(page.get_text("text"))
    return "\n".join(pages).strip()

def classify_document(text, filename=""):
    sample = (filename + " " + text[:5000]).lower()
    patterns = [
        ("Notice d'utilisation", ["notice", "instructions for use", "mode d'emploi", "utilisation prévue"]),
        ("Description technique", ["description technique", "spécifications", "technical description", "modèle"]),
        ("Rapport de gestion des risques", ["gestion des risques", "risk management", "danger", "risque résiduel"]),
        ("Rapport de validation", ["validation", "vérification", "protocole d'essai", "résultat d'essai"]),
        ("Procédure qualité", ["procédure", "système de management", "version", "approbation"]),
        ("Fiche de non-conformité", ["non-conformité", "non conformité", "cause racine", "action corrective"])
    ]
    for label, words in patterns:
        if any(w in sample for w in words):
            return label
    return "Type à confirmer"

def analyze_text(text, doc_type):
    t = text or ""
    lower = t.lower()
    findings = []

    checks = [
        ("Identification du fabricant", ["fabricant", "manufacturer"]),
        ("Identification / référence du dispositif", ["référence", "modèle", "model", "reference"]),
        ("Destination prévue", ["destination prévue", "usage prévu", "intended purpose", "utilisation prévue"]),
        ("Version du document", ["version", "révision", "revision"]),
        ("Date du document", ["date", "émis le", "issued"])
    ]
    for title, keywords in checks:
        if not any(k in lower for k in keywords):
            findings.append({
                "title": f"Information potentiellement absente : {title}",
                "level": "À vérifier",
                "description": f"Aucun terme associé à « {title} » n'a été détecté par le contrôle lexical. Cela ne prouve pas que l'information est absente.",
                "evidence": "Aucun passage correspondant détecté."
            })

    # Basic metadata inconsistency heuristic
    versions = re.findall(r'\b(?:version|révision|revision)\s*[:#-]?\s*([A-Za-z0-9._-]+)', t, flags=re.I)
    if len(set(versions)) > 1:
        findings.append({
            "title": "Plusieurs versions détectées",
            "level": "Incohérence potentielle",
            "description": "Plusieurs identifiants de version semblent apparaître dans le document. Vérifier s'il s'agit d'une incohérence ou d'un historique de révisions.",
            "evidence": ", ".join(sorted(set(versions))[:8])
        })

    if len(t.strip()) < 120:
        findings.append({
            "title": "Contenu extrait très court",
            "level": "Alerte extraction",
            "description": "Le texte extrait est très court. Le PDF peut être scanné, vide ou contenir principalement des images.",
            "evidence": t[:250]
        })

    if not findings:
        findings.append({
            "title": "Aucune anomalie lexicale détectée",
            "level": "Information",
            "description": "Les contrôles simples n'ont pas repéré de terme manquant selon les règles actuelles. Cela ne constitue pas une preuve de conformité.",
            "evidence": "Contrôles lexicaux élémentaires exécutés."
        })
    return findings
