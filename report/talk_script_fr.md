# Script de présentation (FR)
Généré à partir des notes de la présentation française (`slides/project_fr`). Environ 20 diapositives, 10 à 12 minutes.

## 1. Cadmium-Fate AI

Bonjour. Je vais vous présenter une IA qui aide OCP à retirer le cadmium de l’acide phosphorique avec le moins d’essais possible à l’usine, et qui suit où ce cadmium finit. Elle tourne sur un ordinateur portable ordinaire, sans carte graphique. Je commence par expliquer pourquoi ce sujet devient urgent maintenant.

## 2. Les limites de cadmium se resserrent vite

Pourquoi en parler maintenant ? La France vient de fixer un calendrier : 60 milligrammes de cadmium par kilo de P2O5 en 2027, 40 en 2028, 20 en 2030, plus un plafond de 3 grammes par hectare et par an. OCP a pris de l’avance : depuis 2025, OCP Nutricrops propose déjà des engrais sous 20 milligrammes. Donc la question n’est plus « peut-on le faire ? ». Elle devient : à quel coût par tonne, avec quel minerai, et où va le cadmium retiré ? Et à Jorf Lasfar, le phosphogypse, environ 32 millions de tonnes par an, ne partira plus en mer. Ce qui est dans le gypse compte désormais.

## 3. Nettoyer l’acide salit le gypse

Voici le cœur du problème. Le phosphogypse marocain contient aujourd’hui environ 1,32 milligramme de cadmium par kilo, juste sous la limite européenne de 1,5 pour un usage agricole. La façon la moins chère de nettoyer l’acide, c’est de faire grandir des cristaux de gypse qui piègent le cadmium. Mais ce cadmium se retrouve dans une boue. Si on remet cette boue avec le reste du gypse, le gypse monte à environ 7,5 milligrammes : cinq fois la limite. On a déplacé le cadmium, on ne l’a pas éliminé. Notre IA suit donc les deux à la fois : l’acide et le gypse.

## 4. Le gypse peut apporter plus de Cd que l’engrais

C’est un point que notre recherche a fait ressortir. On parle toujours en milligrammes par kilo. Mais au champ, ce qui compte, c’est les grammes par hectare. Un engrais à 20 milligrammes, à 60 kilos de P2O5 par hectare, apporte 1,2 gramme. Le gypse, lui, s’épand à la tonne : à 1,32 milligramme et 2 tonnes par hectare, il apporte 2,6 grammes, plus que l’engrais. Et si la boue est mélangée au gypse, on monte à 15 grammes. Pour rester sous 3 grammes, il ne faut pas dépasser 2,3 tonnes de gypse par hectare. Précision honnête : le plafond de 3 grammes vise les engrais minéraux ; je l’utilise comme repère.

## 5. Aujourd’hui : 30 essais planifiés à l’aveugle

Comment règle-t-on ce procédé aujourd’hui ? Avec la méthode des surfaces de réponse, la RSM, utilisée depuis les années 1990 et encore dans des articles de 2026. On fixe une grille d’une trentaine d’essais à l’avance, on les lance tous, on ajuste une équation en forme de colline, et on lit le sommet. Trois défauts. C’est à l’aveugle : aucun résultat n’aide à choisir le suivant. C’est générique : une colline ne sait pas représenter la saturation du cadmium dans le cristal. Et c’est jetable : si le minerai ou la limite change, on recommence tout.

## 6. Un scientifique artificiel : essayer, apprendre, décider

Notre approche, c’est une boucle, comme un scientifique. Un : on fait un essai, à l’usine ou au labo, et on mesure le cadmium retiré et le rendement. Deux : le modèle apprend, il met à jour sa prédiction et surtout sa barre d’erreur. Trois : il décide quel essai faire ensuite. Et on recommence. Chaque tour prend une seconde sur un portable. En parallèle, un calculateur d’usine, un bilan matière, suit où vont le cadmium, le radium, l’uranium et les terres rares : dans l’acide, dans le gypse ou dans la boue.

## 7. Formule des manuels + apprentissage = hybride

Le cerveau du système, c’est un modèle hybride. D’un côté, la loi de co-cristallisation des manuels : le cadmium entre dans le cristal comme dans une éponge, vite au début, puis ça sature. On recale ses 5 constantes sur les données. De l’autre, un processus gaussien, une méthode d’apprentissage qui apprend seulement l’erreur de la formule, et qui donne une barre d’erreur. Ensemble : la physique donne la forme, l’apprentissage corrige les détails. Résultat après 10 essais : 2,5 points d’erreur, contre 8,5 pour l’apprentissage seul et 19 pour la formule seule.

## 8. Quel essai vaut une journée de réacteur ?

Comment l’IA décide-t-elle ? Elle regarde 4 000 réglages possibles : température, dose de cristaux, sulfate, force de l’acide, silice, cendres volantes. Pour chacun, elle imagine 64 versions de l’usine, toutes compatibles avec ce qu’on a déjà mesuré. Chaque version passe dans le calculateur d’usine, qui donne le coût par tonne, et on ne garde que les réglages qui respectent la limite de cadmium. Le réglage avec le meilleur gain attendu part au réacteur. L’idée clé : un réglage incertain mais prometteur vaut la peine d’être essayé ; un réglage sûrement mauvais, non.

## 9. Une usine test cachée, qui nous contredit

Comment savoir si ça marche, sans données d’usine OCP ? Nous avons construit une usine test cachée, qui ne suit pas notre formule : autres constantes, et de la chimie que notre formule ignore, comme la vitesse de réaction, un changement de phase du cristal et un plafond de 97 %. Chaque mesure a 3 % de bruit, et tout est répété 30 fois. Un détail important : notre première usine test était bâtie sur notre propre formule, et notre modèle y était presque parfait. On l’a jetée, parce que ce n’était pas un test honnête.

## 10. 3 fois plus précis après 10 essais

Premier résultat : la précision. Après 10 essais, voici l’erreur moyenne pour prédire le pourcentage de cadmium retiré. La formule seule : 19 points. XGBoost, la méthode à arbres des articles récents : 13,7. Le processus gaussien seul : 8,5. Un réseau de neurones : 8,3. Notre hybride : 2,5. Trois fois plus précis. Sur des conditions jamais essayées, l’hybride fait 4,1, le réseau 11, XGBoost plus de 30. La formule seule fait 3,8 : je le dis franchement, la physique extrapole bien. C’est exactement pour ça qu’on la garde au cœur du modèle.

## 11. Elle sait quand elle ne sait pas

Deuxième résultat, moins visible mais essentiel : l’honnêteté des barres d’erreur. Quand l’IA dit « 90 % de chances que ce soit entre ici et là », est-ce vrai 90 % du temps ? Le réseau de neurones : seulement 23 %, il est beaucoup trop sûr de lui. Notre première version : 55 %. Après une correction, le jackknife, où l’on recale la formule en retirant un essai à la fois, on arrive à 92 %. Pourquoi c’est important : l’optimiseur mise des journées de réacteur sur ces barres. Si elles mentent, il se trompe d’endroit.

## 12. 14 essais pour le meilleur réglage, pas 36

Troisième résultat, celui qui compte pour l’usine : combien d’essais pour trouver un bon réglage. La courbe montre le surcoût du meilleur réglage trouvé, en fonction du nombre d’essais. Notre IA, en bleu, arrive à moins de 5 dollars par tonne du vrai meilleur en 14 essais en médiane, et 80 % des séries y arrivent. La RSM classique en demande 36, et seulement 3 % des séries y arrivent en 40 essais. Un optimiseur purement apprentissage en demande environ 31. Chaque essai, c’est une journée de réacteur : ce sont des semaines gagnées, à chaque changement.

## 13. Le minerai change : elle s’en souvient

Quatrième résultat. Le minerai change, d’une couche de la mine à l’autre. Ici, il porte soudain presque deux fois plus de cadmium et moins de silice. Notre IA peut réutiliser ce qu’elle a appris sur l’ancien minerai. Après 10 essais, elle est en médiane à 8,7 dollars par tonne du meilleur réglage, contre 19,5 en repartant de zéro et 64 pour l’optimiseur boîte noire. Je reste honnête : passer sous 5 dollars n’arrive que dans 40 % des séries en 15 essais. Mais la RSM, elle, n’a aucune mémoire : nouveau minerai, nouvelle campagne de trente essais.

## 14. Quatre études publiées, une même leçon

Cinquième résultat : des données réelles, publiées. Sur l’étude UM6P de Mahloub en 2026, notre formule calée sur un point prédit l’autre à 4 points près. Sur trois jeux de données plus anciens, on fait un test honnête : on cache un essai et on essaie de le prédire. Le modèle de l’article de Bounou fait pire que la simple moyenne. La RSM à 15 termes de Bchitou aussi. Et sur Hajem, un modèle à 3 termes bat la RSM à 15 termes, le processus gaussien et le réseau de neurones. La leçon : avec peu d’essais, il faut de la physique, pas un modèle très souple.

## 15. ≈ 9 M$ par an par ligne (simulation)

Que vaut tout cela pour OCP ? En simulation, le réglage trouvé par l’IA coûte environ 20 dollars de moins par tonne de P2O5 que la recette trouvée par RSM, pour le même cadmium. Sur une ligne de 1 200 tonnes par jour et 330 jours, ça fait près de 8 millions de dollars par an. Ajoutez 44 essais évités par an, à 20 000 dollars l’essai : environ 9 millions au total. Je le dis clairement : c’est une simulation, avec des prix d’exemple. Dans l’application, tous les prix se changent, et l’estimation s’exporte en français ou en anglais.

## 16. Jorf Lasfar : 200 t de Cd par an en jeu

Maintenant, l’échelle d’OCP. Jorf Lasfar produit environ 32 millions de tonnes de phosphogypse par an. Si la boue riche en cadmium est mélangée au gypse, ce sont environ 240 tonnes de cadmium par an qui partent dans le gypse. Si elle est traitée à part, 42 tonnes. Deux cents tonnes de différence, pour un surcoût d’au plus 10 dollars par tonne de P2O5. Et une limite que je ne cache pas : le radium. Même au meilleur réglage, le gypse de Khouribga reste à 598 becquerels par kilo, au-dessus des 370 de l’EPA américaine. Aucun réglage chimique ne règle ça.

## 17. Deux mondes qui ne se parlaient pas

Où se situe notre travail ? D’un côté, la chimie du procédé : des études solides, dont celle de l’UM6P en 2026, sur le retrait du cadmium et la purification du gypse. Mais elles planifient leurs essais à l’avance, avec la RSM. De l’autre, les méthodes d’IA : en 2026, plusieurs travaux montrent que l’optimisation bayésienne guidée par la physique marche bien en chimie. Mais aucun ne traite l’acide phosphorique, le cadmium et le gypse. Notre apport est à la jonction : une IA qui choisit l’essai suivant, et qui suit en même temps le cadmium dans l’acide et dans le gypse.

## 18. Un essai par jour, réponse en 2 semaines

Concrètement, chez OCP : on charge l’historique de la ligne ou quelques essais pilotes. Chaque matin, l’IA propose un réglage. Le labo mesure, l’IA se met à jour en une seconde. Au bout d’environ deux semaines, elle rend le réglage conforme le moins cher, avec sa barre d’erreur et la qualité du gypse. Pas besoin de carte graphique : on apprend de quelques dizaines d’essais, pas de millions. Ça tourne hors ligne, donc les données restent chez OCP. Et l’application est en français et en anglais, avec six onglets, dont un nouveau sur les cibles et échéances françaises.

## 19. Limites

Je préfère dire les limites moi-même. Un : nous n’avons pas encore de données d’usine OCP ; l’avantage est prouvé sur une usine test conçue pour nous contredire. Deux : les coûts sont des exemples, modifiables. Trois : sur deux vieux jeux de données publiés, aucun modèle ne bat nettement le plus simple. Quatre : certains repères sont des approximations, comme le plafond par hectare, qui vise les engrais, ou le cadmium du minerai, que nous déduisons de deux bilans publiés.

## 20. Moins d’essais, des réponses honnêtes, et une vue claire sur où va le cadmium.

Pour conclure, en une phrase : moins d’essais, des réponses honnêtes, et une vue claire sur où va le cadmium. 2,5 points d’erreur après 10 essais. 14 essais jusqu’au meilleur réglage au lieu de 36. Une seconde par décision, sur un portable. Ce que nous demandons : l’accès à des données d’essais pilotes, pour valider l’IA sur une vraie ligne d’OCP. Merci, je suis prêt pour vos questions.
