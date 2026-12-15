import { getNoteCount, loadCatalog } from './catalog.js';
import { createReader } from './reader.js';

const SUBJECT_FILTER_ALL = '*';

function compareOrder(first, second, nameKey) {
  return (first.order || Number.MAX_SAFE_INTEGER) - (second.order || Number.MAX_SAFE_INTEGER) ||
    first[nameKey].localeCompare(second[nameKey]);
}

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return 'PDF';
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getResumePage(path) {
  try {
    const progress = JSON.parse(localStorage.getItem('ep_notes_progress_v1') || '{}');
    return Number.isSafeInteger(progress[path]) && progress[path] > 1 ? progress[path] : null;
  } catch (error) {
    console.warn('Could not read saved notes page:', error);
    return null;
  }
}

function createNoteButton(note, subject, chapter) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'note-card';
  button.setAttribute('aria-label', `Read ${note.title}`);

  const icon = document.createElement('span');
  icon.className = 'note-card-icon';
  icon.textContent = 'PDF';

  const copy = document.createElement('span');
  copy.className = 'note-card-copy';
  const title = document.createElement('span');
  title.className = 'note-card-title';
  title.textContent = note.title;
  const meta = document.createElement('span');
  meta.className = 'note-card-meta';
  meta.textContent = formatBytes(note.sizeBytes);
  copy.append(title, meta);

  button.append(icon, copy);
  const resumePage = getResumePage(note.file);
  if (resumePage) {
    const resume = document.createElement('span');
    resume.className = 'note-resume';
    resume.textContent = `Continue · p. ${resumePage}`;
    button.append(resume);
  }

  button.addEventListener('click', () => {
    void reader.open({
      ...note,
      subjectName: subject.subjectName,
      chapterName: chapter.chapterName,
    });
  });
  return button;
}

function createChapterCard(subject, chapter, query) {
  const matchingNotes = [...(chapter.notes || [])]
    .sort((first, second) => compareOrder(first, second, 'title'))
    .filter(note =>
      `${subject.subjectName} ${chapter.chapterName} ${note.title}`.toLocaleLowerCase().includes(query)
    );
  if (!matchingNotes.length) return null;

  const details = document.createElement('details');
  details.className = 'notes-chapter';
  details.open = Boolean(query);
  const summary = document.createElement('summary');
  const name = document.createElement('span');
  name.textContent = chapter.chapterName;
  const count = document.createElement('span');
  count.className = 'chapter-note-count';
  count.textContent = `${matchingNotes.length} ${matchingNotes.length === 1 ? 'note' : 'notes'}`;
  summary.append(name, count);

  const noteList = document.createElement('div');
  noteList.className = 'chapter-notes';
  matchingNotes.forEach(note => noteList.appendChild(createNoteButton(note, subject, chapter)));
  details.append(summary, noteList);
  return details;
}

let reader;
let subjects = [];
let selectedSubject = SUBJECT_FILTER_ALL;
let searchQuery = '';

function renderLibrary(interfaces) {
  const host = interfaces.content;
  host.replaceChildren();
  const visibleSubjects = subjects
    .slice()
    .sort((first, second) => compareOrder(first, second, 'subjectName'))
    .filter(subject =>
      selectedSubject === SUBJECT_FILTER_ALL || subject.subjectId === selectedSubject
    );
  let visibleNoteCount = 0;

  visibleSubjects.forEach(subject => {
    const chapterCards = [...(subject.chapters || [])]
      .sort((first, second) => compareOrder(first, second, 'chapterName'))
      .map(chapter => createChapterCard(subject, chapter, searchQuery))
      .filter(Boolean);
    if (!chapterCards.length) return;

    const total = chapterCards.reduce((sum, chapter) =>
      sum + chapter.querySelectorAll('.note-card').length, 0);
    visibleNoteCount += total;
    const section = document.createElement('section');
    section.className = 'notes-subject';
    const heading = document.createElement('div');
    heading.className = 'notes-subject-heading';
    const title = document.createElement('h2');
    title.textContent = subject.subjectName;
    const count = document.createElement('span');
    count.textContent = `${total} ${total === 1 ? 'note' : 'notes'}`;
    heading.append(title, count);
    const grid = document.createElement('div');
    grid.className = 'notes-chapter-grid';
    chapterCards.forEach(card => grid.appendChild(card));
    section.append(heading, grid);
    host.appendChild(section);
  });

  interfaces.count.textContent = `${visibleNoteCount} ${visibleNoteCount === 1 ? 'note' : 'notes'}`;
  if (!visibleNoteCount) {
    const empty = document.createElement('div');
    empty.className = 'notes-empty';
    const title = document.createElement('h2');
    const message = document.createElement('p');
    if (searchQuery || selectedSubject !== SUBJECT_FILTER_ALL) {
      title.textContent = 'No matching notes';
      message.textContent = 'Try a different search or subject filter.';
    } else {
      title.textContent = 'Your notes library is ready';
      message.append(
        'Add PDFs to ',
        Object.assign(document.createElement('code'), { textContent: 'notes/<subject>/<chapter>/' }),
        ' in the project, then run ',
        Object.assign(document.createElement('code'), { textContent: 'python scripts\\sync_notes_index.py' }),
        '. Commit and deploy the changes to see them here.'
      );
    }
    empty.append(title, message);
    host.appendChild(empty);
  }
}

function renderFilters(host, interfaces) {
  host.replaceChildren();
  const options = [{ id: SUBJECT_FILTER_ALL, name: 'All subjects' }, ...subjects
    .slice()
    .sort((first, second) => compareOrder(first, second, 'subjectName'))
    .map(subject => ({
      id: subject.subjectId,
      name: subject.subjectName,
    }))];

  options.forEach(option => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'notes-filter-chip';
    button.classList.toggle('active', selectedSubject === option.id);
    button.textContent = option.name;
    button.setAttribute('aria-pressed', String(selectedSubject === option.id));
    button.addEventListener('click', () => {
      selectedSubject = option.id;
      renderFilters(host, interfaces);
      renderLibrary(interfaces);
    });
    host.appendChild(button);
  });
}

export async function initializeNotes() {
  const elements = {
    content: document.getElementById('notes-library-content'),
    count: document.getElementById('notes-count'),
    filters: document.getElementById('notes-subject-filter'),
    search: document.getElementById('notes-search'),
    reader: document.getElementById('notes-reader'),
    book: document.getElementById('reader-book'),
    status: document.getElementById('reader-status'),
    title: document.getElementById('reader-title'),
    location: document.getElementById('reader-location'),
    download: document.getElementById('reader-download'),
    pageLabel: document.getElementById('reader-page-label'),
    slider: document.getElementById('reader-page-slider'),
    previous: document.getElementById('reader-prev'),
    next: document.getElementById('reader-next'),
  };
  reader = createReader(elements);

  const interfaces = { content: elements.content, count: elements.count };
  elements.search.addEventListener('input', () => {
    searchQuery = elements.search.value.trim().toLocaleLowerCase();
    renderLibrary(interfaces);
  });
  document.getElementById('reader-back').addEventListener('click', () => reader.close());

  try {
    subjects = await loadCatalog();
    const count = getNoteCount(subjects);
    elements.count.textContent = `${count} ${count === 1 ? 'note' : 'notes'}`;
    renderFilters(elements.filters, interfaces);
    renderLibrary(interfaces);
  } catch (error) {
    console.error('Could not initialize the notes library:', error);
    elements.content.replaceChildren();
    const empty = document.createElement('div');
    empty.className = 'notes-empty';
    const title = document.createElement('h2');
    title.textContent = 'Notes catalog could not be loaded';
    const message = document.createElement('p');
    message.textContent = error.message;
    empty.append(title, message);
    elements.content.appendChild(empty);
    elements.count.textContent = '';
  }

  return {
    openReader: note => reader.open(note),
    closeReader: () => reader.close(),
    readerIsOpen: () => reader.isOpen(),
  };
}
