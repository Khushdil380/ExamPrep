const NOTES_INDEX_PATH = 'notes/index.json';

export async function loadCatalog() {
  const response = await fetch(NOTES_INDEX_PATH, { cache: 'no-cache' });
  if (!response.ok) {
    throw new Error(`Could not load notes catalog (${response.status}).`);
  }

  const catalog = await response.json();
  if (!catalog || !Array.isArray(catalog.subjects)) {
    throw new Error('The notes catalog has an invalid format. Run scripts/sync_notes_index.py.');
  }

  return catalog.subjects;
}

export function getNoteCount(subjects) {
  return subjects.reduce((total, subject) =>
    total + (subject.chapters || []).reduce((chapterTotal, chapter) =>
      chapterTotal + (chapter.notes || []).length, 0), 0);
}
