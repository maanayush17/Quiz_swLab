/* ==========================================================================
   QuizMaster - Interactive Quiz Player Engine
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  const quizForm = document.getElementById('quizForm');
  if (!quizForm) return;

  const totalQuestions = parseInt(quizForm.dataset.totalQuestions || '0', 10);
  const timeLimitSeconds = parseInt(quizForm.dataset.timeLimit || '0', 10);
  const timeTakenInput = document.getElementById('timeTakenInput');

  let currentQuestionIndex = 0;
  let remainingSeconds = timeLimitSeconds;
  let elapsedSeconds = 0;
  let timerInterval = null;

  const questionCards = document.querySelectorAll('.question-card');
  const paletteBtns = document.querySelectorAll('.palette-btn');
  const timerDisplay = document.getElementById('timerDisplay');
  const timerContainer = document.getElementById('timerContainer');
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');
  const submitBtn = document.getElementById('submitBtn');

  // --- Timer Engine ---
  function formatTime(secs) {
    const mins = Math.floor(secs / 60);
    const s = secs % 60;
    return `${String(mins).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }

  function startTimer() {
    if (timeLimitSeconds <= 0) {
      if (timerDisplay) timerDisplay.textContent = 'Unlimited';
      timerInterval = setInterval(() => {
        elapsedSeconds++;
        if (timeTakenInput) timeTakenInput.value = elapsedSeconds;
      }, 1000);
      return;
    }

    timerInterval = setInterval(() => {
      remainingSeconds--;
      elapsedSeconds++;
      if (timeTakenInput) timeTakenInput.value = elapsedSeconds;

      if (timerDisplay) {
        timerDisplay.textContent = formatTime(remainingSeconds);
      }

      // Warning when under 60 seconds
      if (remainingSeconds <= 60 && timerContainer) {
        timerContainer.classList.add('warning');
      }

      if (remainingSeconds <= 0) {
        clearInterval(timerInterval);
        alert("Time is up! Your quiz will be submitted automatically.");
        quizForm.submit();
      }
    }, 1000);
  }

  // --- Navigation & Question Switching ---
  function showQuestion(index) {
    if (index < 0 || index >= totalQuestions) return;

    currentQuestionIndex = index;
    questionCards.forEach((card, idx) => {
      card.style.display = (idx === index) ? 'block' : 'none';
    });

    paletteBtns.forEach((btn, idx) => {
      btn.classList.toggle('current', idx === index);
    });

    // Previous Button status
    if (prevBtn) {
      prevBtn.disabled = (index === 0);
      prevBtn.style.opacity = (index === 0) ? '0.4' : '1';
      prevBtn.style.cursor = (index === 0) ? 'not-allowed' : 'pointer';
    }

    // Next vs Submit Button status
    if (index === totalQuestions - 1) {
      if (nextBtn) nextBtn.style.display = 'none';
      if (submitBtn) submitBtn.style.display = 'inline-flex';
    } else {
      if (nextBtn) nextBtn.style.display = 'inline-flex';
      if (submitBtn) submitBtn.style.display = 'none';
    }
  }

  function checkAnswered(qIdx) {
    const card = questionCards[qIdx];
    if (!card) return false;
    const inputs = card.querySelectorAll('input:checked');
    return inputs.length > 0;
  }

  function updatePaletteStatus() {
    paletteBtns.forEach((btn, idx) => {
      const isAnswered = checkAnswered(idx);
      btn.classList.toggle('answered', isAnswered);
    });
  }

  // Event Listeners for Prev and Next
  if (prevBtn) {
    prevBtn.addEventListener('click', (e) => {
      e.preventDefault();
      if (currentQuestionIndex > 0) {
        showQuestion(currentQuestionIndex - 1);
      }
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', (e) => {
      e.preventDefault();
      if (currentQuestionIndex < totalQuestions - 1) {
        showQuestion(currentQuestionIndex + 1);
      }
    });
  }

  // Palette button jumping
  paletteBtns.forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const idx = parseInt(btn.dataset.index, 10);
      if (!isNaN(idx)) {
        showQuestion(idx);
      }
    });
  });

  // Track choice selection changes
  quizForm.addEventListener('change', (e) => {
    if (e.target.matches('input[type="radio"], input[type="checkbox"]')) {
      const label = e.target.closest('.choice-label');
      const list = e.target.closest('.choices-list');

      if (e.target.type === 'radio' && list) {
        list.querySelectorAll('.choice-label').forEach(l => l.classList.remove('selected'));
      }
      if (label) {
        if (e.target.type === 'checkbox') {
          label.classList.toggle('selected', e.target.checked);
        } else {
          label.classList.add('selected');
        }
      }

      updatePaletteStatus();
    }
  });

  // Direct Submit Handler
  if (submitBtn) {
    submitBtn.addEventListener('click', (e) => {
      e.preventDefault();
      if (timerInterval) clearInterval(timerInterval);
      if (timeTakenInput) timeTakenInput.value = elapsedSeconds;
      quizForm.submit();
    });
  }

  // Form submit fallback
  quizForm.addEventListener('submit', () => {
    if (timerInterval) clearInterval(timerInterval);
    if (timeTakenInput) timeTakenInput.value = elapsedSeconds;
  });

  // Initialize
  startTimer();
  showQuestion(0);
  updatePaletteStatus();
});
