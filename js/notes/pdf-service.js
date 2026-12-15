const PDFJS_VERSION = '5.4.394';
const PDFJS_BASE_URL = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${PDFJS_VERSION}`;

let pdfLibraryPromise;

function loadPdfLibrary() {
  if (pdfLibraryPromise) return pdfLibraryPromise;

  pdfLibraryPromise = import(`${PDFJS_BASE_URL}/pdf.min.mjs`)
    .then(pdfjs => {
      pdfjs.GlobalWorkerOptions.workerSrc = `${PDFJS_BASE_URL}/pdf.worker.min.mjs`;
      return pdfjs;
    })
    .catch(error => {
      pdfLibraryPromise = null;
      throw new Error('Could not load the PDF reader. Check your internet connection and try again.', { cause: error });
    });

  return pdfLibraryPromise;
}

export async function openPdf(url) {
  const pdfjs = await loadPdfLibrary();
  const task = pdfjs.getDocument({
    url,
    disableAutoFetch: true,
    disableStream: true,
    rangeChunkSize: 65536,
  });

  try {
    return await task.promise;
  } catch (error) {
    task.destroy();
    throw error;
  }
}

export async function renderPage(pdf, pageNumber, canvas, maxWidth, maxHeight) {
  const page = await pdf.getPage(pageNumber);
  const sourceViewport = page.getViewport({ scale: 1 });
  const fitScale = Math.min(maxWidth / sourceViewport.width, maxHeight / sourceViewport.height);
  const pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
  const viewport = page.getViewport({ scale: fitScale * pixelRatio });
  const context = canvas.getContext('2d', { alpha: false });

  canvas.width = Math.max(1, Math.floor(viewport.width));
  canvas.height = Math.max(1, Math.floor(viewport.height));
  canvas.style.width = `${Math.floor(viewport.width / pixelRatio)}px`;
  canvas.style.height = `${Math.floor(viewport.height / pixelRatio)}px`;

  await page.render({ canvasContext: context, viewport }).promise;
}
