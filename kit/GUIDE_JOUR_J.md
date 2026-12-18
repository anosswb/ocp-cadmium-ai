# Competition kit: Monday 9:30 and the final on the 23rd

The teacher asked you to bring four things on Monday at 9:30 to the conference room. All four are in `kit/out/`:

| What they asked for | File | What to do with it |
|---|---|---|
| Prototype | the app, live at https://ocp-cadmium-ai.streamlit.app/ + `Demo_secours_Cadmium-Fate_AI.mp4` | The app is online (its QR code is on the poster and slide 6). The video is your backup if the Wi-Fi fails. |
| 5-minute presentation | `Pitch_5min_Cadmium-Fate_AI.pdf` (7 slides) + `../script_pitch_5min.md` | Rehearse it 5 times with a stopwatch. |
| Poster | `Poster_A0_Cadmium-Fate_AI.pdf` | Print it on Saturday (section 2). |
| Project-holder sheet ("fiche descriptive du porteur de projet") | `Fiche_porteur_de_projet_Cadmium-Fate_AI.pdf` (and `.docx`) | Already filled in. Print 3 copies, write the date, sign them. |

The 23rd: full day, scientific day, final presentation, top 3 chosen. Be free the whole day.

---

## 1. Prototype

The app is online at https://ocp-cadmium-ai.streamlit.app/ (checked: it loads). If it says "app is sleeping", press the button and wait about 1 minute. Open it the morning of the event so it's awake.

**Backups, in this order:** the online app on your phone's 4G hotspot, then the MP4 video, then the screenshots in the slides. Put all the PDFs and the video on a USB stick as well as on your laptop.

If your laptop has Python 3.12, you can also run the app with no internet. Download the repo as a ZIP from GitHub while logged in, unzip it, and double-click `lancer_demo.bat`. The first run installs things, so do it at home, never on the day.

## 2. Poster: printing

- The PDF is A0 (84 × 119 cm), vector, sharp. It also prints at **A1 (59 × 84 cm)** with no change, which is cheaper and still readable. Ask the venue which size they expect. If nobody knows, A1 is the safe choice.
- Ask for **matte paper**, colour, "impression grand format". Give them the PDF, not a screenshot.
- Check the print before you leave the shop: the blue must be blue, and the small text at the bottom must be readable.
- Bring **4 pieces of tape or Patafix**.

## 3. Project-holder sheet

Already filled in: name, phone, e-mail, filière, faculty, no supervisor. Print 3 copies, write the date and sign them.

## 4. Monday 9:30: bag checklist

- [ ] Laptop **charged**, plus the charger
- [ ] Phone charged, with data for a hotspot
- [ ] USB stick: the pitch PDF, the poster PDF, the sheet PDF, the MP4 video
- [ ] Printed poster, plus tape
- [ ] 3 signed copies of the sheet
- [ ] Before entering: open the app once (the first load takes about 30 s), press **Nouvelle campagne** once, then leave it open in a tab

## 5. Live demo at the stand (2 minutes, French)

1. **Onglet « Jumeau de l’usine ».** « Ici, l’usine est réglée à l’optimum publié par l’UM6P. L’acide passe sous 20 : très bien. Mais regardez le gypse : 7,5, cinq fois la limite. Le cadmium a été déplacé, pas éliminé. » Click **Séparées**: « Si on traite la boue à part, le gypse redescend à 1,3, pour environ 10 dollars de plus par tonne. »
2. **Onglet « Optimiseur IA ».** Point at the red box: « Réglée avec la formule des manuels, l’usine réelle donne 28 mg au lieu de 20. » Press **IA : 5 essais de plus** two or three times: « À chaque essai, l’IA apprend et choisit le suivant. Après une vingtaine d’essais, elle atteint la cible, à quelques dollars du meilleur réglage. Une méthode classique en demande plus de 30. » Then show **Consignes recommandées**: « Voilà ce qu’on envoie à l’usine. »
   - **Then switch the Mode button to « Usine réelle ».** Say: « Voilà comment OCP l’utiliserait : l’ingénieur fait l’essai proposé, tape le résultat du labo ici, clique « Enregistrer et apprendre », et l’IA réapprend sur tous les essais et propose le suivant. » If there is no lab value to type, click « Pas de labo ? Le mesurer sur l’usine simulée ». Switch back to « Démo » after.
3. **Onglet « Valeur ».** « Environ 20 dollars de moins par tonne de P2O5, soit environ 9 millions par an pour une ligne. Ce sont des chiffres de simulation, et tous les prix sont modifiables. »
4. To finish: « Tout tourne en une seconde sur ce portable, hors ligne. »

## 6. What a jury scores, and how you answer each point

| Criterion | Your one-line answer |
|---|---|
| Real problem | EU limit, OCP already under 20 for Europe, 32 Mt of gypsum a year at Jorf Lasfar |
| Innovation | First tool that chooses the next plant test **and** tracks where the cadmium goes, in the acid and the gypsum |
| Working prototype | Live app, in French and English, offline |
| Proof | 14 tests instead of 36, 3× more accurate, 92 % honest error bars, 4 published studies |
| Impact / value | ≈ 9 M$ a year per line, 200 t of Cd a year out of the gypsum (simulation) |
| Feasibility / next step | A 14-test pilot on one OCP line, no new equipment, runs on a laptop |
| Honesty | You state the limits yourself, before they ask |

## 7. Short answers to the questions you'll get (in French)

- **« Vous avez des données OCP ? »** « Pas encore. C’est pour ça que je l’ai testée contre une usine cachée conçue pour contredire mon modèle, et sur quatre études publiées. La prochaine étape, c’est un pilote avec de vraies données. »
- **« Pourquoi pas juste un réseau de neurones ? »** « Avec 10 à 20 essais, un réseau de neurones devine mal et il est trop sûr de lui : ses barres d’erreur ne sont justes que 23 % du temps, contre 92 % pour notre modèle. La chimie apporte ce que les données ne disent pas encore. »
- **« Combien ça coûte à déployer ? »** « Presque rien en matériel : un ordinateur portable, pas de carte graphique, pas de cloud. Le coût, ce sont les essais, et l’IA en économise une vingtaine par campagne. »
- **« Le modèle économique ? »** « Une licence par ligne de production, plus l’accompagnement des campagnes d’essais. Un seul essai évité coûte déjà environ 20 000 dollars. »
- **« Vous êtes seul ? »** « Oui, j’ai conçu et développé tout le projet seul, en parallèle de mon travail. Je cherche justement des partenaires : un encadrant en génie des procédés, et un accès à des données OCP. »
- **« Et le radium ? »** « C’est une limite que je montre moi-même : avec la roche de Khouribga, aucun réglage ne fait passer le radium sous 370. C’est une question de choix du minerai, pas de réglage, et l’outil le dit avant qu’on dépense de l’argent. »
- **« Comment marche l’IA exactement ? »** Stay general: « Un modèle hybride : une loi de chimie connue donne la forme, l’apprentissage automatique corrige l’écart et mesure son incertitude, et une optimisation bayésienne choisit l’essai suivant. » Don't give constants or code. If they insist: « Je peux le détailler sous accord de confidentialité, dans le cadre d’un pilote. »

More answers: `report/qa_prep_fr.md`.

## 8. Plan until the 23rd

| Day | To do |
|---|---|
| Fri 18 | Read the script out loud twice. |
| Sat 19 | Print the poster and 3 copies of the sheet. Rehearse 3 times with a stopwatch. Scan the poster's QR code with your phone to check it. |
| Sun 20 | Do a full dress rehearsal: pitch plus demo plus 5 questions, with someone at home. Charge everything. |
| Mon 21 | 9:15 on site. Bring the poster, the sheet, the laptop and the USB stick. |
| 22 | Make the fixes the jury asked for on Monday (send them to me). |
| Wed 23 | Final, all day. Same kit. |
