/* =============================================================
   test-pause.js — Timer pause/resume UI module.
   ============================================================= */
const TestPause = (() => {
  let _active = false;
  let _paused = false;
  let _onPause = null;
  let _onResume = null;

  function _button() {
    return document.getElementById('btnPauseTest');
  }

  function _banner() {
    return document.getElementById('testPauseBanner');
  }

  function _setControlsLocked(locked) {
    [
      document.getElementById('optionsList'),
      document.querySelector('.mobile-question-tools'),
      document.querySelector('.exam-nav'),
      document.getElementById('palettePanel'),
    ].forEach(element => {
      if (element) element.inert = locked;
    });
  }

  function _setPaused(paused, shouldFocus = true) {
    _paused = paused;
    const button = _button();
    button.textContent = paused ? '▶ Resume' : '⏸ Pause';
    button.setAttribute('aria-pressed', String(paused));
    button.setAttribute('aria-label', paused ? 'Resume test' : 'Pause test');

    const banner = _banner();
    banner.hidden = !paused;
    _setControlsLocked(paused);

    if (!shouldFocus) return;
    if (paused) {
      document.getElementById('btnResumeBanner').focus();
    } else {
      button.focus();
    }
  }

  function start({ enabled, onPause, onResume }) {
    stop();
    _active = enabled === true;
    _onPause = onPause;
    _onResume = onResume;
    const button = _button();
    button.hidden = !_active;
    if (_active) _setPaused(false, false);
  }

  function stop() {
    _active = false;
    _paused = false;
    _onPause = null;
    _onResume = null;
    const button = _button();
    button.hidden = true;
    button.setAttribute('aria-pressed', 'false');
    _banner().hidden = true;
    _setControlsLocked(false);
  }

  function pause() {
    if (!_active || _paused) return;
    _setPaused(true);
    if (_onPause) _onPause();
  }

  function resume() {
    if (!_active || !_paused) return;
    _setPaused(false);
    if (_onResume) _onResume();
  }

  function toggle() {
    if (_paused) resume();
    else pause();
  }

  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && _paused) {
      event.preventDefault();
      resume();
    }
  });

  return { start, stop, pause, resume, toggle };
})();
