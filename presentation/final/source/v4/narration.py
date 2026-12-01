# -*- coding: utf-8 -*-
"""French voice-over for the UniMate video (single source of truth).

Each scene holds a list of subtitle chunks. A chunk is (display, spoken):
- display: the subtitle exactly as shown (French typography, digits, app labels);
- spoken: what the voice reads (numbers in words, English UI labels avoided).
If spoken is None, the display text is read as is.
Chunks of one scene are synthesised as one utterance, so the voice keeps a natural flow;
the subtitle boundaries come from the synthesiser's own word timestamps.

Every claim is taken from content.py (v3 script, already checked against the code) or re-checked in
app/src/main: RecommendationEngine (60 min rule), ScheduleOptimizer (90 min, 15 min pause),
BudgetAnalyzer (80 %), BudgetActivity ("Free study spots will rank higher"), SeedData.
"""
NB = " "  # no-break space before ? ! : ; and inside « »


def fr(t):
    t = t.replace("« ", "«" + NB).replace(" »", NB + "»")
    for p in "?!:;":
        t = t.replace(" " + p, NB + p)
    return t


SCENES = [
    dict(key="title", chunks=[
        ("UniMate, c'est l'application Android qui aide un étudiant", None),
        ("à savoir quoi faire, quand, et où.", None),
    ]),
    dict(key="problem", chunks=[
        ("Imaginez. Il est 11 h 15,", "Imaginez. Il est onze heures quinze,"),
        ("et votre prochain cours n'est qu'à 14 h.", "et votre prochain cours n'est qu'à quatorze heures."),
        ("Un examen samedi, un projet à rendre vendredi, un budget serré…", None),
        ("Alors, vous faites quoi ? Et surtout, où ?", None),
        ("Pour répondre, il faut ouvrir l'agenda, les notes, la liste de tâches, les cartes…", None),
        ("Des outils qui ne se parlent pas.", None),
        ("Résultat ? On hésite… et on perd du temps.", None),
    ]),
    dict(key="audience", chunks=[
        ("UniMate s'adresse aux étudiants.", None),
        ("Tout reste sur le téléphone : ni compte, ni serveur,", None),
        ("et l'application fonctionne hors ligne.", None),
    ]),
    dict(key="tabs", chunks=[
        ("Elle regroupe cinq espaces : l'accueil, le planning,", None),
        ("Découvrir, les tâches et le profil.", None),
        ("Et surtout, ces modules se passent le relais.", None),
    ]),
    dict(key="whatnow", clip="demo_whatnow", chunks=[
        ("Dès l'ouverture, l'accueil répond à une question : que faire maintenant ?", None),
        ("Ici, il conseille de finir le projet Android : priorité haute, à rendre vendredi,", None),
        ("et vous êtes libre jusqu'à 14 h.", "et vous êtes libre jusqu'à quatorze heures."),
        ("Comme il reste plus d'une heure, il propose aussi un lieu :", None),
        ("la bibliothèque du campus.", None),
        ("Un clic ouvre la tâche, un autre ouvre le lieu,", None),
        ("et on peut le comparer à un autre.", None),
    ]),
    dict(key="opportunity", clip="demo_opportunity", chunks=[
        ("Dans Découvrir, un atelier Android ferme dans cinq jours.", None),
        ("D'habitude, on le note quelque part… et on l'oublie.", None),
        ("Ici, on ouvre l'atelier, on l'ajoute aux tâches en un clic,", None),
        ("et sa date limite devient une tâche.", None),
    ]),
    dict(key="planweek", clip="demo_planweek", chunks=[
        ("Reste à organiser la semaine.", None),
        ("L'application propose sept séances de travail dans le temps libre,", None),
        ("avant chaque échéance ; on y retrouve même l'atelier.", "avant chaque échéance. On y retrouve même l'atelier."),
        ("Rien n'est enregistré sans votre accord.", None),
        ("Vous validez, et le planning se remplit autour des cours,", None),
        ("qui, eux, ne bougent jamais.", None),
    ]),
    dict(key="places", chunks=[
        ("Pour choisir où travailler, les lieux sont classés", None),
        ("selon le calme, le Wi-Fi, le prix et la distance.", "selon le calme, le wifi, le prix, et la distance."),
        ("Quand 80 % du budget de la semaine est dépensé,", "Quand quatre-vingts pour cent du budget de la semaine est dépensé,"),
        ("les lieux gratuits remontent dans le classement.", None),
        ("Et pour rester concentré : 90 minutes de travail au plus,", "Et pour rester concentré : quatre-vingt-dix minutes de travail au plus,"),
        ("puis une vraie pause.", None),
    ]),
    dict(key="relations", chunks=[
        ("Tout est relié : une opportunité devient une tâche,", None),
        ("la tâche est planifiée,", None),
        ("et l'accueil vous dit quoi faire maintenant, avec un lieu adapté.", None),
        ("Le profil fixe vos heures d'étude et vos critères ;", "Le profil fixe vos heures d'étude et vos critères."),
        ("le budget pèse sur le choix du lieu.", "Le budget pèse sur le choix du lieu."),
        ("Et pour changer d'écran, l'application ouvre le suivant", None),
        ("en lui transmettant l'identifiant de la donnée.", None),
    ]),
    dict(key="closing", chunks=[
        ("UniMate propose, mais c'est toujours l'étudiant qui décide.", None),
        ("Savoir quoi faire, quand et où, dans une seule application.", None),
    ]),
]


def spoken(chunk):
    return chunk[1] if chunk[1] is not None else chunk[0]


def word_count():
    return sum(len(spoken(c).split()) for s in SCENES for c in s["chunks"])


if __name__ == "__main__":
    print(word_count(), "mots prononcés")
