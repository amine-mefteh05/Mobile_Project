# UniMate : discours à deux voix (présentation v5)

Fichier : `UniMate_Presentation_v5.pptx`. Phrases courtes, à dire avec vos mots. Remplacez « Étudiant 1 » et « Étudiant 2 » par vos prénoms.

| Qui | Diapositives | Temps de parole |
| --- | --- | --- |
| Étudiant 1 | 1 à 6, puis 10 | environ 3 min (plus 2 min 50 de vidéo) |
| Étudiant 2 | 11 à 15 | environ 2 min 30 |

Les diapositives 7, 8 et 9 sont masquées : ce sont des démos de secours, à utiliser seulement si la vidéo ne marche pas.

---

## Partie 1 : Étudiant 1

### Diapositive 1 : UniMate
**Étudiant 1** · 20 s

Bonjour. Nous sommes Amine Mefteh et Chedi Dammek, en LSI3.

Voici UniMate, notre application Android pour le cours de Développement mobile, avec Madame Rim Magdich.

Son but : aider un étudiant à savoir quoi faire, quand et où.

> **Transition :** Commençons par un exemple.

### Diapositive 2 : Le problème
**Étudiant 1** · 30 s

Il est 11 h 15. Le prochain cours est à 14 h.

On a un examen samedi, un projet vendredi, et peu d'argent.

Alors, on fait quoi ? Et où ?

Pour répondre, il faut ouvrir plein d'applications. Elles ne sont pas reliées. Donc on hésite, et on perd du temps.

> **Transition :** Voici notre solution.

### Diapositive 3 : La solution
**Étudiant 1** · 30 s

UniMate fait trois choses.

Il vous dit quoi faire maintenant, et pourquoi.

Il propose un planning pour la semaine. Vous validez.

Il trouve un lieu pour travailler : calme, avec Wi-Fi, pas cher.

Et tout est relié : une opportunité devient une tâche, puis un planning, puis une réponse : « que faire ? ».

L'application marche sans internet et sans compte.

> **Transition :** Le plus simple, c'est de vous la montrer.

### Diapositive 4 : Démonstration
**Étudiant 1** · 10 s

Voici une vidéo de l'application réelle. Elle dure un peu moins de trois minutes.

> **Transition :** *(cliquer)* Regardons.

### Diapositive 5 : Vidéo
**Étudiant 1** · 2 min 50

Ne rien dire. La vidéo démarre seule et passe à la suite toute seule.

### Diapositive 6 : Relations entre les activités
**Étudiant 1** · 40 s

Ce schéma résume la vidéo. Chaque case est un écran. Chaque flèche montre ce qu'un écran donne au suivant.

On lit de gauche à droite.

Une opportunité devient une tâche.

La tâche sert à « Plan my week », qui propose des séances.

Les séances vont dans le planning, si vous validez.

Puis l'accueil vous dit quoi faire maintenant. Si vous avez une heure ou plus, il propose aussi un lieu.

En bas : le profil donne vos heures d'étude et vos critères. Le budget aide à choisir le lieu.

> **Transition :** Mais pourquoi ces choix de lieu et de durée ?

### Diapositive 10 : La concentration
**Étudiant 1** · 30 s

Pour aider à se concentrer. Attention : l'application ne mesure pas la concentration.

À gauche, le lieu : les endroits calmes ont la meilleure note. Le coworking bruyant est dernier.

À droite, le temps : jamais trois heures d'affilée. Au maximum 90 minutes, puis 15 minutes de pause. Et les cours ne bougent jamais.

> **Transition :** Voilà ce que fait UniMate. Mon binôme va expliquer comment c'est construit.

---

## Partie 2 : Étudiant 2

### Diapositive 11 : Intent
**Étudiant 2** · 30 s

Merci. Pour passer d'un écran à l'autre, on utilise un Intent.

Exemple : on touche un lieu. L'Intent ouvre l'écran du lieu et envoie son numéro, avec putExtra.

Le nouvel écran lit ce numéro avec getLongExtra. Puis il cherche le lieu dans la base.

Comme ça, l'information est toujours à jour.

> **Transition :** Et derrière chaque écran, le code est organisé avec le MVC.

### Diapositive 12 : Le MVC
**Étudiant 2** · 35 s

Nous avons repris le MVC du TP4. Exemple : on enregistre une tâche.

La Vue, c'est l'écran. Elle demande au Contrôleur de vérifier.

S'il y a une erreur, elle s'affiche sous le champ.

Sinon, le Contrôleur enregistre la tâche avec le Repository.

Le Repository écrit dans la base SQLite. C'est notre ajout par rapport au TP.

Le Patient du TP4 est devenu notre Task.

> **Transition :** Et les autres TP ?

### Diapositive 13 : Des TP au projet
**Étudiant 2** · 30 s

Chaque TP nous a servi.

TP2 : les écrans en XML.

TP3 : les écouteurs. La SeekBar est devenue nos curseurs de préférences.

TP4 : le MVC.

TP5 : les Intents.

Nous avons aussi ajouté une base SQLite, des listes, des rappels et des tests.

> **Transition :** Pour finir.

### Diapositive 14 : Conclusion
**Étudiant 2** · 20 s

À retenir : une seule application pour tout. Une réponse claire : quoi faire maintenant. Et c'est toujours l'étudiant qui décide.

Savoir quoi faire, quand et où, dans une seule application.

> **Transition :** Merci.

### Diapositive 15 : Merci
**Étudiant 2** · 10 s

Merci pour votre attention. Avez-vous des questions ? Nous pouvons aussi montrer l'application en direct.

---

## Seulement si la vidéo ne marche pas (Étudiant 1)

Pendant le diaporama, tapez le numéro de la diapositive puis Entrée.

- **Diapositive 7 : Que faire maintenant ?** — « Il est 11 h 15. L'accueil propose une tâche, explique pourquoi, et conseille un lieu. »
- **Diapositive 8 : De l'opportunité à la tâche** — « Un atelier ferme dans cinq jours. Un clic sur "Add to tasks", et c'est dans mes tâches. »
- **Diapositive 9 : Proposer sans imposer** — « Plan week propose sept séances. Je valide, et le planning se remplit. Les cours ne bougent pas. »

## Si on vous pose une question

- **La concentration est-elle mesurée ?** Non. L'application aide seulement avec le lieu et la durée.
- **Pourquoi envoyer seulement le numéro ?** Le nouvel écran relit l'information dans la base. Elle est donc à jour.
- **Les limites ?** La distance n'est pas encore calculée. « Plan my week » ne regarde pas l'heure actuelle. L'interface est en anglais.
- **La voix de la vidéo ?** C'est une voix de synthèse (Henri, de Microsoft). Les écrans viennent de la vraie application.
