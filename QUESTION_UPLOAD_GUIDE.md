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

## Mock tests

Mock test ke liye **Settings → Sample JSON → Mock Test** template use karein. File yahan banayein:

`mock-tests/<exam-id>/<test-id>.json`

Naye mock test ya exam ko `mock-tests/index.json` mein manually register karna hota hai. Practice index script mock-test index ko nahi badalti.

## Read Notes PDFs

Read Notes mein PDF add karne ke liye project ke `notes` folder mein subject aur chapter ke naam se folders banayein. PDF ko chapter folder ke andar seedha rakhein:

`notes/<subject-id>/<chapter-id>/<note-name>.pdf`

Example:

`notes/dsa/arrays-fundamental/arrays-quick-revision.pdf`

Folder aur PDF filename ko simple English letters, numbers, hyphens, ya underscores mein rakhein. Phir catalog banayein:

```cmd
python scripts\sync_notes_index.py
```

Generated `notes/index.json` mein `subjectName`, `chapterName`, aur `title` badal kar website par dikhne wale naam customize kar sakte hain. Dobara script chalane par ye custom names preserve rahenge. PDFs ko deploy karne ke baad **📚 Read Notes** kholein, subject/chapter chunein, phir page buttons, slider, ya keyboard ke ←/→ arrows se padhein. Reader ek waqt par zaroori PDF page fetch/render karta hai, page progress isi browser mein save hoti hai, aur PDF tabhi download hoti hai jab aap **Download** chunein.

Yeh GitHub Pages par static library hai: project mein add kiye PDFs deployed website par publicly accessible/downloadable honge. Sirf wahi material commit karein jise publish karne ka aapko adhikar ho. PDF.js reader library pehli baar PDF kholte waqt CDN se load hoti hai, isliye PDF reader ko internet connection chahiye.

## Changes live karna

CMD mein project folder kholkar script aur publish commands chalayein:

```cmd
cd /d D:\StudyNotes\TestSeries
python scripts\sync_question_indexes.py
python scripts\sync_notes_index.py
git add questions mock-tests notes scripts/sync_notes_index.py scripts/test_sync_notes_index.py index.html css/notes js/notes QUESTION_UPLOAD_GUIDE.md && git commit -m "Update study content" && git push origin main
```

Har question ka unique `id` rakhein. JSON mein `correctAnswer` option ID (`A`, `B`, `C`, `D`) se match hona chahiye. GitHub Actions deploy ke baad site update hogi: https://khushdil380.github.io/ExamPrep/


local run
python -m http.server 8000
http://localhost:8000/


