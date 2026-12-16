# Questions add/update karne ka simple tareeqa

## Practice questions

1. App ke **Settings → Sample JSON → Practice / Subject** se template download karein.
2. Naya subject ho to `questions` ke andar subject ID ka folder banayein. Naya chapter ho to subject folder ke andar chapter ID ka folder banayein.
3. Topic ki JSON file chapter folder mein rakhein:

   `questions/<subject-id>/<chapter-id>/<category-id>.json`

   Example: `questions/general-science/human-body/digestive-system.json`
4. Script chalayen:

   ```cmd
   python scripts\sync_question_indexes.py
   ```

Script folders aur JSON filenames se main aur subject indexes khud update karegi. `subject-id`, `chapter-id`, aur JSON filename ka naam default roop se app mein dikhne wala naam hoga. Naam alag chahiye to index mein `subjectName`, `chapterName`, ya `categoryName` badal dein; dobara script chalane par yeh naam preserve rahenge.

Subjects, chapters, aur topics/categories ke `order` field se display order control karein. Chhota number pehle dikhega; har list ke andar order number unique positive integer rakhein:

```json
{
  "subjectId": "software-eng",
  "subjectName": "Software Engineering",
  "file": "questions/software-eng/index.json",
  "order": 4
}
```

Subject ka `order` `questions/index.json` mein badlein. Chapter aur topic/category ka `order` unke subject ke `index.json` mein badlein. Maujooda entries mein `order` na ho to script unka current index order preserve karke number degi; naye subjects, chapters, ya topics ko us list ke end mein agla order number milega. Order badalne ke baad script dobara chalayen; app indexes mein `order` ke mutabik dikhayegi.

Existing topic ke questions badalne par wahi JSON file edit karein. Naya topic add karne par nayi JSON file rakhein aur script chalayen. Kisi topic ki JSON file delete karne par script uski index entry bhi hata degi.

Website shuru mein sirf ek random subject ke questions load karti hai; baaki subject indexes tab load hote hain jab aap Settings mein unhe select karte hain. Selected question files parallel load aur cache hote hain, isliye dobara use karne par phir se download nahi hote. Upload karne ka tareeqa badalne ki zaroorat nahi hai.

## Daily Practice: mixed 30-question sets

Mixed-topic practice sets normal `questions/<subject>/<chapter>/` library se alag rakhe jaate hain. 30 questions ki ek file is folder mein rakhein:

`practice-sets/<subject-id>/sets/<set-name>.json`

Aptitude ke 26 sets ab yahan hain:

`practice-sets/aptitude/sets/aptitude_set_01.json`

`data/sample-daily-practice-set.json` bilingual format dikhata hai: `question_en`, `question_hi`, A–D keys wala `options` object, `answer`, `topic`, `sub_topic`, aur `explanation`. English- ya Hindi-only set mein doosri language ka question text `null` ho sakta hai; UI available text par fallback karti hai. Naya subject—jaise `general-awareness`, `hindi`, `english`, ya `reasoning`—add karne ke liye usi format ki JSON files us subject ke `sets` folder mein rakhein. UI subject ko folder se aur set ko JSON filename se identify karti hai. Har set ke andar question IDs unique rakhein.

### Question images

Har set ke images is separate, subject/set-wise folder mein rakhein:

`practice-sets/images/<subject-id>/<set-name>/<question-id>.svg`

Ya PNG/JPG file use karein. Question ke `image` field mein uska repository-relative path, jaise `practice-sets/images/reasoning/set_01/Q01.png`, rakhein. Visual ka original description `imagePrompt` mein rakh sakte hain. Image ki zaroorat na ho to `"image": null` rakhein.

Aptitude sets ke chart prompts se sync script 15 reusable, labeled SVG charts banati hai. Reasoning sets ke supported dice, cube-net, mirror/water-image, embedded-figure, figure-series, analogy, paper-folding, classification, completion, aur counting-diagram prompts se set-wise SVG diagrams bante hain. Dono ke original prompts `imagePrompt` mein preserve hote hain. Naye reasoning prompt format ko renderer support na kare to script clear error degi; us case mein diagram manually banakar upar wale folder mein rakhein aur `image` field mein local path set karein.

Naye ya edit kiye sets ke baad catalog aur prompt-based SVG images update karein:

```cmd
python scripts\sync_practice_sets.py
```

Script `practice-sets/index.json` banati hai aur customized subject/set names ko dobara chalane par preserve karti hai. Website mein **Daily Practice** kholkar English/Hindi chunein aur set start karein. Har answer ke baad answer aur explanation turant dikhte hain; set ke end par review/score milta hai.

## Mock tests

Mock test ke liye **Settings → Sample JSON → Mock Test** template use karein. File yahan banayein:

`mock-tests/<exam-id>/<test-id>.json`

Naye mock test ya exam ko `mock-tests/index.json` mein manually register karna hota hai. Practice index script mock-test index ko nahi badalti.

## Changes live karna

CMD mein project folder kholkar script aur publish commands chalayein:

```cmd
cd /d D:\StudyNotes\TestSeries
python scripts\sync_question_indexes.py
python scripts\sync_practice_sets.py
git add questions mock-tests practice-sets data/sample-daily-practice-set.json scripts/sync_question_indexes.py scripts/sync_practice_sets.py scripts/practice_charts.py scripts/test_sync_practice_sets.py js/practice css/practice index.html js/exam.js js/results.js js/ui.js QUESTION_UPLOAD_GUIDE.md && git commit -m "Add daily practice sets" && git push origin main
```

Har question ka unique `id` rakhein. JSON mein `correctAnswer` option ID (`A`, `B`, `C`, `D`) se match hona chahiye. GitHub Actions deploy ke baad site update hogi: https://khushdil380.github.io/ExamPrep/


local run
python -m http.server 8000
http://localhost:8000/


