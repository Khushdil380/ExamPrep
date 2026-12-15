import { initializeNotes } from './library.js';

let library;
let initialization;
let previousPage = 'exam';

async function open() {
  try {
    if (!initialization) initialization = initializeNotes();
    library = await initialization;
    const activePage = document.querySelector('.page.active');
    previousPage = activePage && activePage.id !== 'page-notes'
      ? activePage.id.replace(/^page-/, '')
      : previousPage;
    UI.showPage('notes');
  } catch (error) {
    initialization = null;
    console.error('Could not open Read Notes:', error);
    UI.toast('Could not open the notes library. Please refresh and try again.', 'error', 5000);
  }
}

async function close() {
  if (library && library.readerIsOpen()) {
    await library.closeReader();
  }
  UI.showPage(previousPage);
}

window.addEventListener('keydown', event => {
  if (!library || !library.readerIsOpen()) return;

  if (event.key === 'Escape') {
    void library.closeReader();
  } else if (event.key === 'ArrowRight' && !event.target.matches('input, textarea, select')) {
    event.preventDefault();
    document.getElementById('reader-next').click();
  } else if (event.key === 'ArrowLeft' && !event.target.matches('input, textarea, select')) {
    event.preventDefault();
    document.getElementById('reader-prev').click();
  }
});

window.NotesApp = { open, close };
