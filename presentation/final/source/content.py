# -*- coding: utf-8 -*-
"""Single source of truth: slide titles + French presenter script (short, story-driven version).
Both build_deck.py and build_script.py import this module."""

SLIDES = [
    dict(
        key="cover", section="Ouverture", duration="0:20",
        title="UniMate",
        visual="Couverture : le nom, vos noms, et l'écran d'accueil réel.",
        speech=(
            "Bonjour. Nous sommes Amine Mefteh et Chedi Dammek, en LSI3. Voici UniMate, notre application Android "
            "pour la matière Développement mobile, avec Madame Rim Magdich.\n\n"
            "Une seule idée : qu'un étudiant sache toujours quoi faire ensuite."
        ),
        tech=None,
    ),
    dict(
        key="problem", section="Le problème", duration="0:45",
        title="Il est 11 h 15. Vous avez du temps libre. Vous faites quoi ?",
        visual="La question en grand ; à droite, cinq outils séparés qui ne se parlent pas.",
        speech=(
            "Imaginez : il est 11 h 15, votre prochain cours est à 14 h. Vous avez un examen samedi, un projet à rendre "
            "vendredi, et un budget serré. Vous faites quoi, et où ?\n\n"
            "Pour répondre, il faut ouvrir l'agenda, les notes, la liste de tâches, les cartes… Aucun de ces outils ne "
            "parle aux autres. Alors on hésite, et on perd du temps.\n\n"
            "Notre question : comment aider l'étudiant à savoir quoi faire, quand et où, dans une seule application ?"
        ),
        tech=None,
    ),
    dict(
        key="solution", section="La solution", duration="0:40",
        title="UniMate relie tout, et répond à votre place",
        visual="Trois promesses, la chaîne des fonctionnalités, et trois écrans réels.",
        speech=(
            "UniMate regroupe les tâches, le planning, les lieux pour travailler, les opportunités et le budget. "
            "Et surtout, ces modules se parlent : une opportunité devient une tâche, la tâche est planifiée, et "
            "l'accueil vous dit quoi faire maintenant.\n\n"
            "Le tout fonctionne hors ligne, sans compte. Et l'application propose, mais c'est toujours l'étudiant "
            "qui décide.\n\n"
            "Le plus simple, c'est de vous le montrer."
        ),
        tech="Hors ligne : SQLite (6 tables) et SharedPreferences. Cinq onglets : Home, Planner, Discover, Tasks, Profile.",
    ),
    dict(
        key="demo1", section="Démonstration", video="demo_whatnow", duration="0:35",
        title="« Que faire maintenant ? »",
        visual="Vidéo réelle de l'émulateur.",
        speech=(
            "Il est 11 h 15. Dès l'ouverture, UniMate répond : travaille sur ton projet Android. Priorité haute, "
            "à rendre vendredi, et tu es libre jusqu'à 14 h. Comme il reste plus d'une heure, il propose même un lieu : "
            "la bibliothèque, notée 96 sur 100.\n\n"
            "Un clic ouvre la tâche, un autre ouvre le lieu, et on peut le comparer à un autre."
        ),
        short="« 11 h 15… il me dit quoi faire, pourquoi, et où. … J'ouvre la tâche. … Le lieu conseillé, et la comparaison. »",
        tech="RecommendationEngine.whatNow() : heures d'étude → événement en cours → temps libre → tâche prioritaire → lieu si au moins 60 min.",
    ),
    dict(
        key="demo2", section="Démonstration", video="demo_opportunity", duration="0:35",
        title="De l'opportunité à la tâche",
        visual="Vidéo : Discover, l'atelier, « Add to tasks », puis l'onglet Tasks.",
        speech=(
            "Un atelier Android ferme dans cinq jours. Avant, on l'aurait noté quelque part… et oublié.\n\n"
            "Ici : on ouvre l'atelier, « Add to tasks », et c'est fait. La date limite devient une tâche, déjà dans "
            "la liste."
        ),
        short="« Un atelier qui ferme bientôt… un clic… et c'est dans mes tâches. »",
        tech="OpportunityController.addDeadlineAsTask() crée la tâche « Apply: … » et l'insère via TaskRepository.",
    ),
    dict(
        key="demo3", section="Démonstration", video="demo_planweek", duration="0:35",
        title="Proposer sans imposer",
        visual="Vidéo : « Plan week », 7 séances proposées, validation, planning mis à jour.",
        speech=(
            "Dernière étape : organiser la semaine. « Plan week » place sept séances dans le temps libre, avant chaque "
            "échéance, et on y retrouve l'atelier qu'on vient d'ajouter.\n\n"
            "Rien n'est enregistré sans votre accord. On valide, et le planning se remplit autour des cours, qui "
            "eux ne bougent jamais."
        ),
        short="« Sept séances proposées… je valide… et ma semaine est prête, sans toucher aux cours. »",
        tech="ScheduleOptimizer.planWeek() : créneaux libres entre 08:00 et 20:00, séances de 90 min au plus, 15 min de pause.",
    ),
    dict(
        key="focus", section="La concentration", duration="0:45",
        title="Deux conditions qui favorisent la concentration",
        visual="À gauche, le classement des lieux ; à droite, la vraie journée planifiée.",
        speech=(
            "Pourquoi ces choix ? Pour la concentration. UniMate ne la mesure pas, mais il agit sur deux choses.\n\n"
            "Le lieu : le calme compte dans le classement. Les lieux très calmes arrivent en tête, le coworking bruyant "
            "finit dernier.\n\n"
            "Le temps : pas de bloc de trois heures. La révision est découpée, 90 minutes au maximum, avec une vraie "
            "pause."
        ),
        tech="Score = moyenne pondérée calme, Wi-Fi, prix, distance ; calme = (6 − bruit) × 20. Budget dépensé à 80 % ou plus : le poids du prix double.",
    ),
    dict(
        key="intent", section="Sous le capot", duration="0:50",
        title="Changer d'écran en emportant une donnée",
        visual="La liste des lieux, la fiche ouverte, et le code réel de l'Intent.",
        speech=(
            "Passons sous le capot. Toutes les démos reposent sur un même mécanisme : l'Intent.\n\n"
            "Quand on touche un lieu, on crée un Intent vers l'écran de détail, on y glisse l'identifiant du lieu avec "
            "putExtra, puis startActivity. De l'autre côté, l'écran récupère cet identifiant avec getLongExtra et relit "
            "le lieu dans la base. Simple, et toujours à jour."
        ),
        tech="Intent explicite (classe nommée), activité déclarée dans le Manifest. 20 appels à startActivity, 10 à putExtra. Au retour, onResume() recharge les données.",
    ),
    dict(
        key="mvc", section="Sous le capot", duration="0:50",
        title="Le MVC du TP4, appliqué à « Enregistrer une tâche »",
        visual="La chaîne Vue → Contrôleur → Repository → SQLite, avec le code réel.",
        speech=(
            "Pour l'organisation du code, nous avons repris le MVC du TP4.\n\n"
            "Quand on enregistre une tâche, l'écran ne décide rien : il demande au contrôleur de valider. S'il y a une "
            "erreur, elle s'affiche sous le bon champ. Sinon, le contrôleur enregistre la tâche via le repository, "
            "le seul endroit où l'on écrit du SQL.\n\n"
            "Le Patient du TP4 est devenu notre Task, et le Controller notre TaskController."
        ),
        tech="Paquetages : model, view, controller, repository, database, intelligence (Java pur, testé avec JUnit).",
    ),
    dict(
        key="tps", section="Lien avec les TP", duration="0:40",
        title="Des TP au projet",
        visual="Quatre cartes : un TP, une notion, ce qu'elle est devenue dans UniMate.",
        speech=(
            "En résumé, chaque TP a trouvé sa place. Le TP2 : les interfaces en XML. Le TP3 : les écouteurs, comme la "
            "SeekBar devenue nos curseurs de préférences. Le TP4 : le MVC. Et les Intents pour naviguer.\n\n"
            "Et nous sommes allés plus loin : base SQLite, listes RecyclerView, rappels et tests automatiques."
        ),
        tech="26 layouts XML, 7 tests JUnit, AlarmManager pour les rappels, RecyclerView avec DiffUtil.",
    ),
    dict(
        key="conclusion", section="Conclusion", duration="0:30",
        title="Savoir quoi faire, quand et où",
        visual="Le message final et les trois idées à retenir.",
        speech=(
            "Pour conclure : un étudiant n'a plus besoin de cinq applications. UniMate relie tout, propose une action "
            "claire au bon moment, et le laisse décider.\n\n"
            "Savoir quoi faire, quand et où, dans une seule application."
        ),
        tech=None,
    ),
    dict(
        key="thanks", section="Clôture", duration="0:10",
        title="Merci",
        visual="Remerciements.",
        speech="Merci pour votre attention. Vos questions sont les bienvenues, et nous pouvons faire une démo en direct.",
        tech=None,
    ),
]

QA = [
    ("Pourquoi des activités secondaires et pas seulement des fragments ?",
     "Les onglets sont des fragments, car ils partagent la barre du bas. Les formulaires et les fiches sont des activités : elles se ferment avec finish() et ont leur propre animation."),
    ("Pourquoi passer seulement l'identifiant dans l'Intent ?",
     "L'écran de destination relit la donnée à jour dans SQLite ; pas besoin de rendre les objets Parcelable."),
    ("Quelles sont les limites ?",
     "La distance vaut 85 pour tous les lieux ; « Plan my week » ne tient pas compte de l'heure actuelle (d'où la démo à 7 h 50) ; pas de détection de chevauchement dans le formulaire d'événement ; interface en anglais."),
    ("La concentration est-elle mesurée ?",
     "Non : UniMate agit sur le lieu et la durée des séances, sans mesurer l'attention."),
]
