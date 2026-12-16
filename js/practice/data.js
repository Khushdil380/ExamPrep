const DailyPracticeData = (() => {
  const INDEX_PATH = 'practice-sets/index.json';
  let _indexPromise = null;
  const _setCache = new Map();
  const _setLoads = new Map();

  async function _fetchJSON(path) {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`Could not load ${path} (${response.status}).`);
    return response.json();
  }

  async function getSubjects() {
    if (!_indexPromise) {
      _indexPromise = _fetchJSON(INDEX_PATH).then(index => {
        if (!index || !Array.isArray(index.subjects)) {
          throw new Error('Daily practice catalog is invalid. Run scripts/sync_practice_sets.py.');
        }
        return index.subjects;
      }).catch(error => {
        _indexPromise = null;
        throw error;
      });
    }
    return _indexPromise;
  }

  async function getSet(set) {
    if (_setCache.has(set.file)) return _setCache.get(set.file);
    if (!_setLoads.has(set.file)) {
      const request = _fetchJSON(set.file).then(questions => {
        if (!Array.isArray(questions) || !questions.length) {
          throw new Error(`${set.name} does not contain any questions.`);
        }
        const normalized = questions.map((question, index) => {
          if (!question || !question.id || !question.options || !question.answer) {
            throw new Error(`${set.name} question ${index + 1} has an invalid format.`);
          }
          return {
            ...question,
            question: question._selectedQuestion || question.question_en || question.question_hi,
            _questionHtml: question._selectedQuestionHtml || null,
            options: Object.entries(question.options).map(([id, text]) => ({
              id,
              text: String(text),
            })),
            correctAnswer: question.answer,
            difficulty: String(question.difficulty || 'medium').toLowerCase(),
          };
        });
        _setCache.set(set.file, normalized);
        return normalized;
      }).finally(() => _setLoads.delete(set.file));
      _setLoads.set(set.file, request);
    }
    return _setLoads.get(set.file);
  }

  function getQuestionsForLanguage(questions, language, subjectName) {
    return questions.map(question => {
      const selectedQuestion = language === 'hi'
        ? question.question_hi || question.question_en
        : question.question_en || question.question_hi;
      const hasMarkup = /<\/?(?:br|table|thead|tbody|tr|th|td)\b/i.test(selectedQuestion);
      return {
        ...question,
        question: selectedQuestion,
        _questionHtml: hasMarkup ? selectedQuestion : null,
        _subject: subjectName,
        _chapterName: question.topic,
        _categoryName: question.sub_topic,
        _imagePrompt: question.imagePrompt || null,
      };
    });
  }

  return { getSubjects, getSet, getQuestionsForLanguage };
})();
