/* ==========================================================================
   QuizMaster - Quiz Creator & OpenTDB API Integration
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  const container = document.getElementById('questionsContainer');
  const addQuestionBtn = document.getElementById('addQuestionBtn');
  const mainQuizForm = document.getElementById('mainQuizForm');
  const questionsJsonInput = document.getElementById('questionsJsonInput');

  if (!container || !mainQuizForm) return;

  let questions = [];

  // Load existing questions if editing
  const existingDataStr = container.dataset.existingQuestions;
  if (existingDataStr) {
    try {
      questions = JSON.parse(existingDataStr);
    } catch (e) {
      questions = [];
    }
  }

  // Render question list
  function renderQuestions() {
    container.innerHTML = '';
    
    if (questions.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 40px; border: 2px dashed var(--border-subtle); border-radius: var(--radius-lg); color: var(--text-secondary);">
          <p style="font-size: 1.1rem; margin-bottom: 12px; font-weight: 600;">No questions added yet.</p>
          <p style="font-size: 0.9rem; margin-bottom: 20px;">Click '+ Add Question' above to add questions to your quiz.</p>
        </div>
      `;
      updateTotalStats();
      return;
    }

    questions.forEach((q, qIndex) => {
      const card = document.createElement('div');
      card.className = 'question-builder-card';
      card.style.cssText = 'background: var(--bg-surface-elevated); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 24px; margin-bottom: 20px;';

      let choicesHtml = '';
      (q.choices || []).forEach((c, cIndex) => {
        choicesHtml += `
          <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
            <input type="radio" name="correct_${qIndex}" data-q="${qIndex}" data-c="${cIndex}" class="choice-correct-radio" ${c.is_correct ? 'checked' : ''} title="Mark as correct answer">
            <input type="text" value="${escapeHtml(c.text || '')}" data-q="${qIndex}" data-c="${cIndex}" class="choice-text-input form-input" style="flex: 1;" placeholder="Option ${cIndex + 1}">
            <button type="button" class="btn btn-sm btn-danger remove-choice-btn" data-q="${qIndex}" data-c="${cIndex}">✕</button>
          </div>
        `;
      });

      card.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
          <div style="display: flex; align-items: center; gap: 10px;">
            <span class="badge badge-easy" style="font-size: 0.85rem;">Q${qIndex + 1}</span>
            <span style="font-size: 0.85rem; color: var(--text-secondary);">Type: <strong>${q.question_type.toUpperCase()}</strong></span>
          </div>
          <div style="display: flex; align-items: center; gap: 12px;">
            <label style="font-size: 0.85rem; color: var(--text-secondary); display: flex; align-items: center; gap: 6px;">
              Marks:
              <input type="number" min="1" max="50" value="${q.marks || 1}" data-q="${qIndex}" class="question-marks-input form-input" style="width: 70px; padding: 4px 8px;">
            </label>
            <button type="button" class="btn btn-sm btn-danger remove-question-btn" data-q="${qIndex}">Delete</button>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Question Statement / Prompt:</label>
          <textarea class="form-input question-prompt-input" data-q="${qIndex}" rows="2" placeholder="Enter question text...">${escapeHtml(q.prompt || '')}</textarea>
        </div>

        <div class="form-group">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <label class="form-label" style="margin: 0;">Options (Select radio for correct answer):</label>
            <button type="button" class="btn btn-sm btn-secondary add-choice-btn" data-q="${qIndex}">+ Add Option</button>
          </div>
          <div class="choices-container">${choicesHtml}</div>
        </div>

        <div class="form-group" style="margin-bottom: 0;">
          <label class="form-label">Explanation (Revealed after submission):</label>
          <input type="text" class="form-input question-explanation-input" data-q="${qIndex}" value="${escapeHtml(q.explanation || '')}" placeholder="e.g. Explained reason for correct answer...">
        </div>
      `;

      container.appendChild(card);
    });

    updateTotalStats();
    attachCardListeners();
  }

  function attachCardListeners() {
    // Prompt inputs
    container.querySelectorAll('.question-prompt-input').forEach(input => {
      input.addEventListener('input', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        questions[qIdx].prompt = e.target.value;
      });
    });

    // Marks inputs
    container.querySelectorAll('.question-marks-input').forEach(input => {
      input.addEventListener('input', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        questions[qIdx].marks = parseInt(e.target.value, 10) || 1;
        updateTotalStats();
      });
    });

    // Explanation inputs
    container.querySelectorAll('.question-explanation-input').forEach(input => {
      input.addEventListener('input', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        questions[qIdx].explanation = e.target.value;
      });
    });

    // Option text inputs
    container.querySelectorAll('.choice-text-input').forEach(input => {
      input.addEventListener('input', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        const cIdx = parseInt(e.target.dataset.c, 10);
        questions[qIdx].choices[cIdx].text = e.target.value;
      });
    });

    // Correct radio select
    container.querySelectorAll('.choice-correct-radio').forEach(radio => {
      radio.addEventListener('change', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        const cIdx = parseInt(e.target.dataset.c, 10);
        questions[qIdx].choices.forEach((c, idx) => {
          c.is_correct = (idx === cIdx);
        });
      });
    });

    // Add choice
    container.querySelectorAll('.add-choice-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        questions[qIdx].choices.push({ text: '', is_correct: false });
        renderQuestions();
      });
    });

    // Remove choice
    container.querySelectorAll('.remove-choice-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        const cIdx = parseInt(e.target.dataset.c, 10);
        questions[qIdx].choices.splice(cIdx, 1);
        renderQuestions();
      });
    });

    // Remove question
    container.querySelectorAll('.remove-question-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const qIdx = parseInt(e.target.dataset.q, 10);
        questions.splice(qIdx, 1);
        renderQuestions();
      });
    });
  }

  function updateTotalStats() {
    const countEl = document.getElementById('statTotalQuestions');
    const marksEl = document.getElementById('statTotalMarks');
    if (countEl) countEl.textContent = questions.length;
    if (marksEl) {
      const totalMarks = questions.reduce((sum, q) => sum + (parseInt(q.marks, 10) || 1), 0);
      marksEl.textContent = totalMarks;
    }
  }

  function escapeHtml(text) {
    if (!text) return '';
    return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  // Add Question Manually
  if (addQuestionBtn) {
    addQuestionBtn.addEventListener('click', () => {
      questions.push({
        prompt: '',
        question_type: 'single',
        marks: 1,
        explanation: '',
        choices: [
          { text: '', is_correct: true },
          { text: '', is_correct: false },
          { text: '', is_correct: false },
          { text: '', is_correct: false },
        ]
      });
      renderQuestions();
    });
  }



  // Form Submission: serialize questions into JSON
  mainQuizForm.addEventListener('submit', (e) => {
    // Validate
    if (questions.length === 0) {
      e.preventDefault();
      alert("Please add at least one question to your quiz.");
      return;
    }

    for (let i = 0; i < questions.length; i++) {
      const q = questions[i];
      if (!q.prompt.trim()) {
        e.preventDefault();
        alert(`Question #${i + 1} is missing a question prompt.`);
        return;
      }
      if (!q.choices || q.choices.length < 2) {
        e.preventDefault();
        alert(`Question #${i + 1} must have at least 2 options.`);
        return;
      }
      const hasCorrect = q.choices.some(c => c.is_correct);
      if (!hasCorrect) {
        e.preventDefault();
        alert(`Question #${i + 1} must have a correct option selected.`);
        return;
      }
    }

    questionsJsonInput.value = JSON.stringify(questions);
  });

  // Initial render
  if (questions.length === 0) {
    // Default 1 blank question
    questions.push({
      prompt: '',
      question_type: 'single',
      marks: 1,
      explanation: '',
      choices: [
        { text: '', is_correct: true },
        { text: '', is_correct: false },
        { text: '', is_correct: false },
        { text: '', is_correct: false },
      ]
    });
  }
  renderQuestions();
});
