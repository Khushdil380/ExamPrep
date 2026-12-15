import { openPdf, renderPage } from './pdf-service.js';

const READING_PROGRESS_KEY = 'ep_notes_progress_v1';
const TURN_DURATION_MS = 440;

export function createReader(elements) {
  let documentProxy = null;
  let loadingTask = null;
  let note = null;
  let pageNumber = 1;
  let activeCanvas = 0;
  let busy = false;
  let renderRequest = 0;
  let sessionId = 0;

  const canvases = [...elements.book.querySelectorAll('.book-page')];
  if (canvases.length !== 2) {
    throw new Error('The notes reader requires two page canvases.');
  }

  function setStatus(message = '', isError = false) {
    elements.status.textContent = message;
    elements.status.classList.toggle('error', isError);
  }

  function updateControls() {
    const total = documentProxy ? documentProxy.numPages : 0;
    elements.pageLabel.textContent = total ? `Page ${pageNumber} of ${total}` : 'Page — of —';
    elements.slider.max = String(Math.max(total, 1));
    elements.slider.value = String(total ? pageNumber : 1);
    elements.previous.disabled = busy || pageNumber <= 1;
    elements.next.disabled = busy || !total || pageNumber >= total;
    elements.slider.disabled = busy || !total;
    if (total) canvases[activeCanvas].setAttribute('aria-label', `Page ${pageNumber} of ${total}`);
  }

  function readProgress(path) {
    try {
      const progress = JSON.parse(localStorage.getItem(READING_PROGRESS_KEY) || '{}');
      return progress && Number.isSafeInteger(progress[path]) && progress[path] > 0 ? progress[path] : 1;
    } catch (error) {
      console.warn('Could not read notes progress:', error);
      return 1;
    }
  }

  function saveProgress() {
    if (!note) return;
    try {
      const progress = JSON.parse(localStorage.getItem(READING_PROGRESS_KEY) || '{}') || {};
      progress[note.file] = pageNumber;
      localStorage.setItem(READING_PROGRESS_KEY, JSON.stringify(progress));
    } catch (error) {
      console.warn('Could not save notes progress:', error);
    }
  }

  async function renderInto(canvasIndex, targetPage, requestSession = sessionId) {
    if (!documentProxy) return false;
    const request = ++renderRequest;
    const bounds = elements.book.getBoundingClientRect();
    const maxWidth = Math.max(120, bounds.width - 24);
    const maxHeight = Math.max(180, bounds.height - 18);

    await renderPage(documentProxy, targetPage, canvases[canvasIndex], maxWidth, maxHeight);
    return request === renderRequest && requestSession === sessionId;
  }

  async function showPage(targetPage, direction = 0) {
    if (!documentProxy || busy || targetPage < 1 || targetPage > documentProxy.numPages || targetPage === pageNumber) {
      return;
    }

    busy = true;
    const requestSession = sessionId;
    const previousPageNumber = pageNumber;
    updateControls();
    setStatus('Loading page…');

    const underCanvas = 1 - activeCanvas;
    try {
      const rendered = await renderInto(underCanvas, targetPage, requestSession);
      if (!rendered) return;
      pageNumber = targetPage;
      saveProgress();

      const turnDirection = direction || Math.sign(targetPage - previousPageNumber);
      if (turnDirection && requestSession === sessionId) {
        const activePage = canvases[activeCanvas];
        activePage.classList.remove('is-active', 'turn-forward', 'turn-backward');
        activePage.classList.add(turnDirection > 0 ? 'turn-forward' : 'turn-backward');
        await new Promise(resolve => window.setTimeout(resolve, TURN_DURATION_MS));
      }

      if (requestSession !== sessionId) return;
      canvases[activeCanvas].classList.remove('turn-forward', 'turn-backward', 'is-active');
      canvases[activeCanvas].classList.add('is-under');
      activeCanvas = underCanvas;
      canvases[activeCanvas].classList.remove('is-under');
      canvases[activeCanvas].classList.add('is-active');
      setStatus('');
    } catch (error) {
      pageNumber = previousPageNumber;
      console.error('Could not render notes page:', error);
      setStatus('This page could not be displayed. Try another page or reopen the PDF.', true);
    } finally {
      busy = false;
      if (requestSession === sessionId) updateControls();
    }
  }

  async function open(selectedNote) {
    const requestSession = ++sessionId;
    await closeDocument();
    if (requestSession !== sessionId) return;
    note = selectedNote;
    pageNumber = readProgress(note.file);
    activeCanvas = 0;
    elements.title.textContent = note.title;
    elements.location.textContent = `${note.subjectName} · ${note.chapterName}`;
    elements.download.href = note.file;
    elements.reader.hidden = false;
    elements.book.classList.add('is-loading');
    busy = true;
    setStatus('Opening PDF…');
    updateControls();

    try {
      const url = new URL(note.file, document.baseURI);
      const pdf = await openPdf(url.href);
      if (requestSession !== sessionId) {
        await pdf.destroy();
        return;
      }
      loadingTask = pdf;
      documentProxy = pdf;
      pageNumber = Math.min(pageNumber, documentProxy.numPages);
      const rendered = await renderInto(activeCanvas, pageNumber, requestSession);
      if (!rendered || requestSession !== sessionId) return;
      canvases[activeCanvas].classList.add('is-active');
      canvases[1 - activeCanvas].classList.add('is-under');
      elements.book.classList.remove('is-loading');
      busy = false;
      setStatus('');
      updateControls();
    } catch (error) {
      if (requestSession !== sessionId) return;
      busy = false;
      console.error('Could not open study PDF:', error);
      elements.book.classList.remove('is-loading');
      setStatus(error.message || 'Could not open this PDF.', true);
      updateControls();
    }
  }

  async function closeDocument() {
    renderRequest += 1;
    if (loadingTask) {
      try {
        await loadingTask.destroy();
      } catch (error) {
        console.warn('Could not close the PDF document cleanly:', error);
      }
    }
    loadingTask = null;
    documentProxy = null;
    note = null;
    pageNumber = 1;
    busy = false;
    elements.reader.hidden = true;
    elements.book.classList.remove('is-loading');
    canvases.forEach(canvas => {
      canvas.className = 'book-page';
      canvas.width = 0;
      canvas.height = 0;
      canvas.style.width = '';
      canvas.style.height = '';
    });
    updateControls();
  }

  async function close() {
    sessionId += 1;
    await closeDocument();
  }

  function onResize() {
    if (!documentProxy || busy || elements.reader.hidden) return;
    renderInto(activeCanvas, pageNumber).catch(error => {
      console.error('Could not resize the notes page:', error);
      setStatus('Could not resize this page.', true);
    });
  }

  elements.previous.addEventListener('click', () => showPage(pageNumber - 1, -1));
  elements.next.addEventListener('click', () => showPage(pageNumber + 1, 1));
  elements.slider.addEventListener('change', () => showPage(Number(elements.slider.value)));
  window.addEventListener('resize', onResize);

  return { open, close, showPage, isOpen: () => !elements.reader.hidden };
}
