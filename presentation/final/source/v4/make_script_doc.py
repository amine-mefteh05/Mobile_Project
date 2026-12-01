# -*- coding: utf-8 -*-
"""Write the French voice-over script (Markdown) from narration.py and the final SRT timings.
usage: python make_script_doc.py <video.srt> <out.md> <video_seconds>
"""
import re, sys
from narration import SCENES, spoken, fr

srt, out, total = sys.argv[1], sys.argv[2], float(sys.argv[3])
import os
BASE = os.path.basename(srt).replace(".fr.srt", "")
VOICE = os.environ.get("VOICE_DOC", "« Microsoft Julie » (voix Windows, synthèse locale)")
cues = []
for block in open(srt, encoding="utf-8").read().strip().split("\n\n"):
    ln = block.split("\n")
    a, b = ln[1].split(" --> ")
    cues.append((a[3:8], b[3:8], " ".join(ln[2:])))

VIS = {
    "title": "Titre : logo, « UniMate », accroche ; l'écran d'accueil réel entre par la droite.",
    "problem": "« 11:15 » en grand, prochain cours 14:00, trois contraintes ; sept outils séparés apparaissent puis s'écartent.",
    "audience": "Écran d'accueil réel (léger zoom) ; trois points : pas de compte, données sur le téléphone, hors ligne.",
    "tabs": "Les cinq écrans réels côte à côte, mis en avant à tour de rôle ; la chaîne Opportunité → … → Que faire ? se construit.",
    "whatnow": "Démo 1 : enregistrement réel de l'émulateur à 11:15 (accueil, tâche, lieu, comparaison).",
    "opportunity": "Démo 2 : enregistrement réel (Discover → atelier → « Add to tasks » → onglet Tasks), accéléré ×1,6.",
    "planweek": "Démo 3 : enregistrement réel à 07:50 (« Plan week », 7 séances, validation, Planner), accéléré ×1,2.",
    "places": "Discover (scores encadrés), puis Budget (montant encadré) ; frise 90 min + pause 15 min.",
    "relations": "Le schéma « Relations entre les activités » se construit au rythme de la voix ; bandeau Intent à la fin.",
    "closing": "« L'application propose, l'étudiant décide. », puis logo, accroche et noms ; fondu de fin.",
}
NAMES = {"title": "Ouverture", "problem": "Le problème", "audience": "Pour qui", "tabs": "La solution : cinq espaces",
         "whatnow": "Démo 1 · Que faire maintenant ?", "opportunity": "Démo 2 · De l'opportunité à la tâche",
         "planweek": "Démo 3 · Proposer sans imposer", "places": "Lieux, budget, concentration",
         "relations": "Relations entre les activités", "closing": "Conclusion"}

m, s = divmod(int(round(total)), 60)
words = sum(len(spoken(c).split()) for sc in SCENES for c in sc["chunks"])
L = [f"# UniMate : script de la voix off (vidéo de {m} min {s:02d})", "",
     f"Langue : français. {words} mots prononcés. **Voix de synthèse** : {VOICE}. Pas de musique ni de bruitage. "
     "Son normalisé à −16 LUFS (ffmpeg loudnorm, deux passes). "
     f"Sous-titres : `{BASE}.fr.srt` / `.vtt`, mêmes phrases, minutages tirés des repères de mots de la synthèse.", "",
     "Le texte ci-dessous est exactement celui des sous-titres. Les nombres sont lus en toutes lettres (« onze heures quinze »). "
     "Les noms d'interface en anglais (« Add to tasks », « Plan week ») sont montrés à l'écran mais pas prononcés.", "",
     "## Réenregistrer avec une vraie voix", "",
     "La vidéo est calée sur la voix de synthèse. Pour la remplacer par une voix humaine :", "",
     "1. Enregistrer chaque scène en suivant la colonne « Début » (même rythme, une prise par scène).",
     "2. Dans un éditeur vidéo (Clipchamp, fourni avec Windows, suffit), couper le son d'origine de "
     f"`{BASE}.mp4` et poser les prises aux mêmes minutages.",
     "3. Les sous-titres restent valables tant que le rythme est proche ; sinon, les décaler dans Subtitle Edit.", ""]
k = 0
for sc in SCENES:
    L += [f"## {NAMES[sc['key']]}", "", f"*À l'écran :* {VIS[sc['key']]}", "", "| Début | Fin | Texte |", "| --- | --- | --- |"]
    for c in sc["chunks"]:
        a, b, t = cues[k]; k += 1
        L.append(f"| {a} | {b} | {t} |")
    L.append("")
assert k == len(cues), (k, len(cues))
L += ["## Texte continu (pour une lecture à voix haute)", ""]
for sc in SCENES:
    L.append(fr(" ".join(c[0] for c in sc["chunks"])))
    L.append("")
open(out, "w", encoding="utf-8").write("\n".join(L))
print("written", out, words, "mots")
