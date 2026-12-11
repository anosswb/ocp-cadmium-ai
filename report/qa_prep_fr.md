# Préparation aux questions (FR)

Réponses courtes, à dire en 20 à 40 secondes.

**1. OCP produit déjà des engrais sous 20 mg de Cd. À quoi sert votre IA ?**
À le faire au meilleur coût par tonne, à garder ce réglage quand le minerai ou la limite change (2027, 2028, 2030), et à suivre où va le cadmium retiré. Le Cd retiré de l’acide finit dans le gypse ou dans une boue : c’est là que se joue la suite.

**2. Vous n’avez pas de données d’usine OCP. Pourquoi vous croire ?**
Nous avons testé sur une usine cachée construite pour nous contredire (autres constantes, chimie absente de notre formule, 3 % de bruit, 30 répétitions), puis sur quatre études publiées réelles. Ce que nous demandons, justement, ce sont des essais pilotes pour valider sur une vraie ligne.

**3. Pourquoi pas un réseau de neurones ou du deep learning ?**
Un essai coûte une journée de réacteur : on aura 10 à 40 essais, pas des milliers. Avec 10 essais, le réseau fait 8,3 points d’erreur contre 2,5 pour l’hybride, et ses barres d’erreur ne couvrent la vérité que 23 % du temps au lieu de 90 %.

**4. C’est quoi, l’optimisation bayésienne, en une phrase ?**
Une méthode qui choisit l’essai suivant en pesant ce qu’il peut rapporter et ce qu’on ne sait pas encore : un réglage incertain mais prometteur est testé, un réglage sûrement mauvais est ignoré.

**5. D’où viennent les 9 M$ par an ?**
De la simulation : environ 20 $ économisés par tonne de P2O5 sur une ligne de 1 200 t/j et 330 j/an (≈ 7,9 M$), plus 44 essais évités par an à 20 000 $ (≈ 0,9 M$). Tous les prix sont modifiables dans l’onglet « Valeur ».

**6. La formule seule extrapole mieux que l’hybride (3,8 contre 4,1). Pourquoi l’hybride alors ?**
Parce que dans la zone où l’usine travaille, l’hybride est huit fois plus précis (2,5 contre 19,4), et qu’il donne une barre d’erreur fiable. Hors zone, il reste proche de la physique : c’est pour cela que la physique est au cœur du modèle.

**7. Le gypse à 1,32 mg/kg est conforme. Où est le problème ?**
Au kilo, oui. Mais le gypse s’épand à la tonne : à 2 t/ha il apporte 2,6 g de Cd par hectare, plus que l’engrais. Pour rester sous 3 g/ha, il faut au plus 2,3 t/ha. Précision : ce plafond vise les engrais minéraux, je l’utilise comme repère.

**8. Et le radium ?**
C’est une limite physique que je ne cache pas : même au meilleur réglage, le gypse de Khouribga reste vers 598 Bq/kg de Ra-226, au-dessus des 370 de l’EPA. Aucun réglage chimique ne règle ça ; l’IA l’affiche pour chaque réglage.

**9. Que se passe-t-il si le minerai change ?**
L’IA réutilise ce qu’elle a appris. Après 10 essais sur un minerai à 28 mg Cd/kg, elle est à 8,7 $/t du meilleur, contre 19,5 en repartant de zéro et 64 pour une boîte noire. La RSM, elle, refait 30 essais.

**10. Faut-il un serveur ou une carte graphique ?**
Non. Chaque décision prend environ une seconde sur un portable, hors ligne : les données de l’usine restent chez OCP.

**11. Qu’est-ce qui est nouveau par rapport à la littérature ?**
Les études sur le Cd et le phosphogypse planifient leurs essais à l’avance (RSM). Les travaux 2026 sur l’optimisation guidée par la physique ne traitent pas l’acide phosphorique. Nous faisons le lien, et nous suivons le Cd à la fois dans l’acide et dans le gypse.

**12. Quelle est la prochaine étape ?**
Brancher l’IA sur l’historique d’une ligne ou sur une campagne pilote de deux semaines, un essai par jour.
