const DailyPractice = (() => {
  const ALL_SUBJECTS = '*';
  const LANGUAGE_KEY = 'ep_daily_practice_language';
  let _subjects = [];
  let _selectedSubject = ALL_SUBJECTS;
  let _search = '';
  let _language = 'en';
  let _previousPage = 'exam';
  let _initialized = false;

  function _element(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function _ordered(items) {
    return [...items].sort((first, second) =>
      (first.order || Number.MAX_SAFE_INTEGER) - (second.order || Number.MAX_SAFE_INTEGER) ||
      first.name.localeCompare(second.name)
    );
  }

  function _renderLanguage() {
    document.querySelectorAll('[data-practice-language]').forEach(button => {
      const selected = button.dataset.practiceLanguage === _language;
      button.classList.toggle('active', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
  }

  function _renderSubjects() {
    const filter = document.getElementById('practice-subject-filter');
    filter.replaceChildren();
    const options = [
      { id: ALL_SUBJECTS, name: 'All subjects' },
      ..._ordered(_subjects).map(subject => ({ id: subject.id, name: subject.name })),
    ];

    options.forEach(subject => {
      const button = _element('button', 'practice-filter-chip', subject.name);
      button.type = 'button';
      button.setAttribute('aria-pressed', String(_selectedSubject === subject.id));
      button.classList.toggle('active', _selectedSubject === subject.id);
      button.addEventListener('click', () => {
        _selectedSubject = subject.id;
        _renderSubjects();
        _renderSets();
      });
      filter.appendChild(button);
    });
  }

  function _makeSetCard(subject, set) {
    const card = _element('article', 'practice-set-card');
    const top = _element('div', 'practice-set-top');
    const icon = _element('span', 'practice-set-icon', '✓');
    icon.setAttribute('aria-hidden', 'true');
    const heading = _element('div', 'practice-set-heading');
    const topicCount = set.topics.length;
    heading.append(
      _element('h3', '', set.name),
      _element(
        'span',
        '',
        `${set.questionCount} questions · ${topicCount} ${topicCount === 1 ? 'topic' : 'topics'}`
      )
    );
    top.append(icon, heading);

    const topics = _element('div', 'practice-set-topics');
    set.topics.slice(0, 3).forEach(topic => topics.appendChild(_element('span', '', topic)));
    if (set.topics.length > 3) {
      topics.appendChild(_element('span', 'practice-topic-more', `+${set.topics.length - 3} more`));
    }

    const footer = _element('div', 'practice-set-footer');
    if (set.imageCount) {
      footer.appendChild(_element(
        'span',
        'practice-image-count',
        `▧ ${set.imageCount} visual questions`
      ));
    } else {
      footer.appendChild(_element('span', 'practice-image-count', 'Mixed practice'));
    }
    const start = _element('button', 'btn btn-primary practice-start-btn', 'Start set →');
    start.type = 'button';
    start.addEventListener('click', () => { void _startSet(subject, set, start); });
    footer.appendChild(start);

    card.append(top, topics, footer);
    return card;
  }

  function _renderSets() {
    const host = document.getElementById('practice-set-list');
    host.replaceChildren();
    const query = _search.trim().toLocaleLowerCase();
    const subjects = _ordered(_subjects).filter(subject =>
      _selectedSubject === ALL_SUBJECTS || subject.id === _selectedSubject
    );
    let visibleSets = 0;

    subjects.forEach(subject => {
      const matchingSets = _ordered(subject.sets).filter(set =>
        `${subject.name} ${set.name} ${(set.topics || []).join(' ')}`
          .toLocaleLowerCase().includes(query)
      );
      if (!matchingSets.length) return;
      visibleSets += matchingSets.length;

      const section = _element('section', 'practice-subject-section');
      const title = _element('div', 'practice-section-heading');
      title.append(
        _element('h2', '', subject.name),
        _element('span', '', `${matchingSets.length} ${matchingSets.length === 1 ? 'set' : 'sets'}`)
      );
      const grid = _element('div', 'practice-set-grid');
      matchingSets.forEach(set => grid.appendChild(_makeSetCard(subject, set)));
      section.append(title, grid);
      host.appendChild(section);
    });

    document.getElementById('practice-set-count').textContent =
      `${visibleSets} ${visibleSets === 1 ? 'set' : 'sets'}`;
    if (!visibleSets) {
      const empty = _element('div', 'practice-empty');
      empty.append(
        _element('h2', '', query ? 'No matching sets' : 'No practice sets yet'),
        _element(
          'p',
          '',
          query
            ? 'Try another search or subject.'
            : 'Add subject-wise JSON sets to practice-sets/<subject-id>/sets/, then run scripts/sync_practice_sets.py.'
        )
      );
      host.appendChild(empty);
    }
  }

  async function _startSet(subject, set, button) {
    button.disabled = true;
    button.textContent = 'Loading…';
    try {
      const storedQuestions = await DailyPracticeData.getSet(set);
      const questions = DailyPracticeData.getQuestionsForLanguage(
        storedQuestions,
        _language,
        subject.name
      );
      UI.showPage('exam');
      Exam.start({
        questions,
        mode: 'practice',
        timerSeconds: 0,
        label: `${subject.name} · ${set.name}`,
      });
    } catch (error) {
      console.error('Could not start daily practice set:', error);
      UI.toast(error.message || 'Could not load this practice set.', 'error', 5000);
    } finally {
      button.disabled = false;
      button.textContent = 'Start set →';
    }
  }

  function _initializeControls() {
    if (_initialized) return;
    _initialized = true;
    try {
      _language = localStorage.getItem(LANGUAGE_KEY) === 'hi' ? 'hi' : 'en';
    } catch (error) {
      console.warn('Could not read the preferred practice language:', error);
    }

    document.querySelectorAll('[data-practice-language]').forEach(button => {
      button.addEventListener('click', () => {
        _language = button.dataset.practiceLanguage;
        try {
          localStorage.setItem(LANGUAGE_KEY, _language);
        } catch (error) {
          console.warn('Could not save the preferred practice language:', error);
        }
        _renderLanguage();
      });
    });
    document.getElementById('practice-search').addEventListener('input', event => {
      _search = event.target.value;
      _renderSets();
    });
    document.getElementById('practice-back').addEventListener('click', close);
  }

  async function open() {
    const activePage = document.querySelector('.page.active');
    if (activePage && activePage.id !== 'page-daily-practice') {
      _previousPage = activePage.id.replace(/^page-/, '');
    }

    _initializeControls();
    UI.showPage('daily-practice');
    const host = document.getElementById('practice-set-list');
    if (!_subjects.length) {
      host.replaceChildren(_element('p', 'practice-loading', 'Loading practice sets…'));
    }

    try {
      _subjects = await DailyPracticeData.getSubjects();
      _renderLanguage();
      _renderSubjects();
      _renderSets();
    } catch (error) {
      console.error('Could not load the daily practice library:', error);
      host.replaceChildren(_element(
        'p',
        'practice-empty',
        `${error.message} Check the practice-sets folder and its generated index.`
      ));
    }
  }

  function close() {
    UI.showPage(_previousPage);
  }

  return { open, close };
})();
