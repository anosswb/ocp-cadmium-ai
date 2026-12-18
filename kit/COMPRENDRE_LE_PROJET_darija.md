# فهم المشروع ديالك بالدارجة (مع الكلمات بالفرنسية)

---

## 1. القصة ديال المشروع ف 6 جمل

1. **OCP** كتصنع **acide phosphorique** (الحمض الفوسفوري) من الفوسفاط، ومنو كتصنع **engrais** (الأسمدة).
2. الفوسفاط فيه معدن سام سميتو **cadmium** (الكادميوم، Cd). أوروبا كتقبل غير الأسمدة اللي فيها أقل من **60** ديال الكادميوم.
3. باش يحيدو الكادميوم من الحمض، كيخليو بلورات ديال **gypse** (الجبس) تشدو، بحال الإسفنجة.
4. **المشكل:** الكادميوم ما كيختفيش، كيمشي ل واحد الوحل سميتو **boue**. إلا رجعوا هاد الوحل للجبس، الجبس كيولي فيه الكادميوم **5 مرات** أكثر من الحد المسموح.
5. باش يلقاو أحسن **réglage** (الحرارة، الكمية، القوة ديال الحمض…) كيديرو **essais** (تجارب) فالمصنع. كل تجربة كتاخد **نهار كامل** وكتكلف بزاف. اليوم كيديرو تقريبا **30 تجربة** مخططين من قبل، "بالعمى".
6. **البرنامج ديالك:** IA كتقول ليهم شنو هي التجربة الجاية، كتتعلم من كل نتيجة، وكتوصل لأحسن réglage ف **14 تجربة بلاصة 36**. وفنفس الوقت كتحسب **فين مشا الكادميوم**: واش فالحمض، فالجبس ولا فالوحل.

**بجملة وحدة:** « Mon IA aide OCP à trouver le bon réglage avec moins d’essais, et elle montre où va le cadmium. »

---

## 2. واش هادشي ديال البيئة (environnement)؟

**نعم، ولكن بشكل غير مباشر.** البرنامج ما كيحيدش الكادميوم بيدو، هو **أداة باش ياخدو القرار** (outil d’aide à la décision).

ثلاثة ديال الروابط مع البيئة:

| بالدارجة | بالفرنسية (قولها هكا) |
|---|---|
| الأسمدة النقية كتولي أرخص، إذن أقل كادميوم فالأرض والماكلة | « Des engrais plus propres coûtent moins cher à produire, donc moins de cadmium dans les sols et dans l’alimentation. » |
| كيبين أن الوحل خاصو يتعالج بوحدو، وهادشي كينقص 200 طن ديال الكادميوم فالعام فالجبس | « Il montre qu’il faut traiter la boue à part : environ 200 tonnes de cadmium en moins par an dans le gypse. » |
| أقل تجارب = أقل طاقة ومواد كيميائية ضايعة | « Moins d’essais, donc moins d’énergie et de produits chimiques gaspillés. » |

**إلا سولوك:** « Mais votre IA ne retire pas le cadmium ? »
**جاوب:** « C’est vrai, la chimie retire le cadmium. Mon IA choisit les bons réglages et montre où va le cadmium. Elle rend l’option propre moins chère et visible. »

---

## 3. الكلمات الصعيبة، مشروحة

| الكلمة | المعنى بالدارجة | مثال باش تفهم |
|---|---|---|
| **essai** | تجربة فالمصنع | نجربو حرارة 80 درجة ونشوفو شحال حيدنا ديال الكادميوم |
| **réglage** | الإعدادات ديال المصنع | بحال الإعدادات ديال الفرن: الحرارة، الوقت |
| **apprentissage automatique** | تعلم الآلة (machine learning) | البرنامج كيتعلم من الأمثلة بوحدو |
| **modèle hybride** | خليط بجوج حوايج | قاعدة من كتب الكيمياء + تعلم الآلة |
| **barre d’erreur** | هامش الخطأ | بحال النشرة الجوية: « غدا 25 درجة، زايد ولا ناقص 2 » |
| **jumeau numérique** | نسخة رقمية ديال المصنع فالحاسوب | بحال لعبة فيها المصنع، كتجرب فيها بلا ما تخسر فلوس |
| **simulation** | حساب فالحاسوب، ماشي مصنع حقيقي | النتائج ديالك كاملين جاو من الحاسوب |
| **usine test cachée** | مصنع وهمي البرنامج ما كيعرفش القواعد ديالو | بحال امتحان الأسئلة ديالو ما شافهمش البرنامج من قبل |
| **phosphogypse / gypse** | الجبس اللي كيبقى بعد صناعة الحمض | جبل ديال الفضلات، 32 مليون طن فالعام ف الجرف الأصفر |
| **boue** | الوحل اللي فيه الكادميوم المحيد | هنا كيتجمع الكادميوم |
| **limite** | الحد المسموح به قانونيا | 60 فالأسمدة، 1,5 فالجبس |
| **P2O5** | المادة المفيدة فالسماد (الفوسفور) | الأرقام ديال الكادميوم كتحسب "لكل كيلو P2O5" |
| **pilote** | تجربة حقيقية صغيرة ف OCP | الخطوة الجاية ديالك |

### Les barres d’erreur et le réseau de neurones (الحاجة اللي ما فهمتيش)

- **Barre d’erreur (هامش الخطأ):** ملي البرنامج كيقول « غادي نحيدو 70% »، كيزيد « زايد ولا ناقص 5% ». هادي هي barre d’erreur. كتقول **شحال البرنامج متأكد**.
- **"92 %" معناها:** ملي البرنامج كيقول « أنا متأكد 90% »، كيكون صحيح 92% من المرات. يعني **البرنامج صادق: كيعرف إمتى ما عارفش**.
- **Réseau de neurones:** نوع آخر ديال IA مشهور. كيحتاج **بزاف ديال البيانات**. مع 10 تجارب برك، كيغلط وكيكون **واثق فراسو بزاف** (كيقول 90% ويكون صحيح غير 23% من المرات).
- **علاش البرنامج ديالك أحسن؟** حيت كيبدا من قاعدة الكيمياء اللي معروفة، ماشي من الصفر. إذن كيحتاج **تجارب قليلة**.

**إلا ما بغيتيش تدخل فهادشي فالـ pitch، ما تدخلش.** قول غير:
« Mon modèle se trompe 3 fois moins, et il sait quand il n’est pas sûr. »
(البرنامج ديالي كيغلط 3 مرات أقل، وكيعرف إمتى ما متأكدش.)

---

## 4. Pitch مبسط (جمل قصيرة، تقريبا 4 دقايق)

كل جملة بالفرنسية، وتحتها المعنى بالدارجة. **قول الفرنسية، والدارجة غير باش تفهم.**

### Diapo 1: Titre
**FR:** Bonjour. Je m’appelle Anass Kraifa. Je suis étudiant en troisième année de licence. Mon projet s’appelle Cadmium-Fate AI.
**دارجة:** السلام، سميتي أنس، طالب فالسنة الثالثة، المشروع ديالي سميتو Cadmium-Fate AI.

### Diapo 2: Le problème
**FR:** Le phosphate contient un métal toxique : le cadmium. L’Europe limite le cadmium dans les engrais. Pour le retirer, OCP le piège dans des cristaux de gypse. Mais le cadmium ne disparaît pas. Il va dans une boue. Si cette boue retourne dans le gypse, le gypse a 5 fois trop de cadmium.
**دارجة:** الفوسفاط فيه معدن سام. أوروبا محددة الكمية. OCP كتحيدو بالجبس، ولكن الكادميوم كيمشي للوحل، وإلا رجع للجبس كيلوثو 5 مرات.

### Diapo 3: Aujourd’hui et mon IA
**FR:** Pour trouver le bon réglage, on fait des essais à l’usine. Un essai, c’est une journée entière. Aujourd’hui, on fait environ 30 essais, décidés à l’avance. Mon IA fait autrement : elle essaie, elle apprend, et elle choisit le prochain essai. Elle utilise la chimie des livres, plus l’apprentissage automatique. Et elle calcule où va le cadmium.
**دارجة:** باش يلقاو الإعدادات كيديرو تجارب، كل وحدة نهار. اليوم 30 تجربة مخططة. البرنامج ديالي كيجرب، كيتعلم، وكيختار التجربة الجاية، وكيحسب فين مشا الكادميوم.

### Diapo 4: Les preuves
**FR:** Je n’ai pas les données d’OCP. Alors j’ai fait un test honnête : une usine simulée, que mon IA ne connaît pas. Résultat : mon IA trouve le bon réglage en 14 essais, au lieu de 36. Elle se trompe 3 fois moins que les autres méthodes. Et elle sait quand elle n’est pas sûre.
**دارجة:** ما عنديش البيانات ديال OCP، دابا درت امتحان نزيه فالحاسوب. النتيجة: 14 تجربة بلاصة 36، كتغلط 3 مرات أقل، وكتعرف إمتى ما متأكداش.

### Diapo 5: La valeur
**FR:** Pour OCP : environ 20 dollars de moins par tonne. Pour une ligne de production, ça fait environ 9 millions de dollars par an. Pour l’environnement : si la boue est traitée à part, c’est 200 tonnes de cadmium en moins par an dans le gypse de Jorf Lasfar. Ce sont des chiffres de simulation.
**دارجة:** ل OCP: 9 مليون دولار فالعام. للبيئة: 200 طن كادميوم أقل فالجبس. هادو أرقام ديال الحاسوب.

### Diapo 6: Le prototype
**FR:** Ce n’est pas une idée sur papier. L’application marche aujourd’hui. Vous pouvez l’essayer avec ce QR code.
**دارجة:** ماشي غير فكرة، البرنامج خدام، جربوه بالـ QR code.

### Diapo 7: Conclusion
**FR:** En résumé : moins d’essais, moins de dépenses, et une vue claire sur où va le cadmium. La prochaine étape : un test réel chez OCP. Merci. Je suis prêt pour vos questions.
**دارجة:** الخلاصة: تجارب أقل، فلوس أقل، ونعرفو فين مشا الكادميوم. الخطوة الجاية: تجربة حقيقية ف OCP. شكرا.

---

## 5. كيفاش تتدرب

1. **اليوم:** قرا الجزء 1 والجزء 3 حتى تفهمهم مزيان.
2. **غدا:** قرا الـ pitch بصوت عالي **5 مرات**، وكل مرة شوف الدارجة إلا نسيتي المعنى.
3. **من بعد:** قولو بلا ما تقرا، غير بالصور ديال الـ slides. إلا نسيتي جملة، ماشي مشكل، قول المعنى بكلماتك.
4. **حفظ غير 4 أرقام:** **14 بلاصة 36**، **3 مرات أقل غلط**، **9 مليون دولار**، **200 طن**.
5. **إلا ما فهمتيش سؤال:** « Pouvez-vous répéter la question, s’il vous plaît ? » (عاود السؤال عافاك.) هادشي عادي.
6. **إلا ما عرفتيش الجواب:** « Bonne question. Je n’ai pas encore la réponse, c’est une prochaine étape. » (سؤال مزيان، ما عنديش الجواب دابا، هادي خطوة جاية.)
