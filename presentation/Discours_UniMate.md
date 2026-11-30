# Discours de présentation : UniMate

Version courte : environ 8 à 10 minutes, soit 30 secondes par diapositive.

---

## Diapositive 1 : Couverture

Bonjour à toutes et à tous. Nous présentons UniMate, une application Android réalisée en binôme pour le module de développement mobile, en LSI3. Son but : organiser la vie étudiante dans une seule application.

---

## Diapositive 2 : Contexte

Dans une même semaine, un étudiant gère des révisions, du temps libre, des lieux de travail, un budget et des dates limites. Ces besoins sont liés, mais ses outils ne le sont pas. Nous voulions une seule application où ces informations se croisent.

---

## Diapositive 3 : Problématique

Notre question est la suivante : comment aider un étudiant à savoir quoi faire, quand et où, sans jongler entre plusieurs applications ? Pour y répondre, il faut regrouper les informations, proposer une action expliquée, et laisser l'étudiant décider.

---

## Diapositive 4 : Solution proposée

UniMate fonctionne hors ligne, sans compte ni serveur. L'application compte cinq onglets, et des règles en Java relient les données entre elles. Tout est stocké sur le téléphone, dans SQLite et dans les SharedPreferences.

---

## Diapositive 5 : Fonctionnalités réalisées

Sept modules sont réalisés : les tâches, le planning, l'assistant, les lieux, les opportunités, le budget et le profil. La communauté, les avis et l'historique étaient prévus, mais ne sont pas faits.

---

## Diapositive 6 : Relations entre les activités

Les écrans se passent le relais. Une opportunité devient une tâche, la tâche est planifiée, et les séances validées arrivent dans le planning. L'accueil propose ensuite quoi faire, et ajoute un lieu s'il reste au moins une heure libre. Le profil et le budget influencent ces suggestions.

---

## Diapositive 7 : La concentration

UniMate ne mesure pas la concentration. Il agit sur deux conditions qui la favorisent : un lieu calme et des séances de durée raisonnable.

---

## Diapositive 8 : Graphique du lieu

Le calme compte dans le classement des lieux. Les deux lieux très calmes arrivent en tête avec 96, et le coworking, plus bruyant et plus cher, finit à 70. Ces scores viennent du code et sont ceux affichés dans l'application.

---

## Diapositive 9 : Graphique du temps

Une tâche de trois heures n'est pas proposée d'un seul bloc. L'application la découpe en séances de 90 minutes au plus, avec 15 minutes de pause. Ici, le vrai résultat : deux séances, samedi et dimanche.

---

## Diapositive 10 : Diagramme 1, l'architecture

L'application suit le modèle MVC vu en TP4 : la vue, les contrôleurs, le modèle. Nous avons ajouté un repository, seul endroit où l'on écrit du SQL, et un paquetage d'algorithmes en Java pur, testé avec JUnit.

---

## Diapositive 11 : Diagramme 2, la séquence

Quand l'étudiant enregistre une tâche, le formulaire demande au contrôleur de la valider. Le contrôleur passe ensuite la tâche au repository, qui l'insère dans SQLite. Chaque couche garde son rôle.

---

## Diapositive 12 : Diagramme 3, les données

L'application utilise six tables SQLite. Une séance garde le lien vers sa tâche, et les favoris servent aux lieux comme aux opportunités. Les préférences sont stockées à part.

---

## Diapositive 13 : Diagramme 4, l'activité

Voici l'algorithme de « Que faire maintenant ? ». L'application vérifie les heures d'étude et les événements en cours, puis calcule le temps libre. Elle choisit ensuite la tâche la plus prioritaire, et ajoute un lieu s'il reste au moins une heure.

---

## Diapositive 14 : Lien avec les TP (1/2)

Des TP1 à TP3, nous avons appliqué la structure du projet, les interfaces en XML, findViewById, les écouteurs et Log.i. Certains composants sont comparables, comme la SeekBar, remplacée par un Slider. La traduction en français et android:onClick ne sont pas utilisés.

---

## Diapositive 15 : Lien avec les TP (2/2)

Le TP4 a structuré tout le projet avec le MVC. Le TP5.1 est appliqué, avec startActivity et putExtra. Le TP5.2 n'est que comparable : nous utilisons setResult, mais pas onActivityResult.

---

## Diapositive 16 : Bilan

L'application fonctionne hors ligne, avec un assistant qui propose sans imposer. Il reste des limites : la communauté n'est pas faite, les conflits d'horaires ne sont pas vérifiés dans le formulaire, et il n'y a pas de version française.

---

## Diapositive 17 : Merci

Merci pour votre attention. Avez-vous des questions ? Nous pouvons aussi faire une démonstration sur l'émulateur.
