/* ==========================================================================
   QuizMaster - Main UI Scripts & Utilities
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss toasts after 5 seconds
  const toasts = document.querySelectorAll('.toast');
  toasts.forEach(toast => {
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, 5000);
  });

  // Copy to Clipboard buttons
  document.querySelectorAll('.copy-link-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const link = btn.dataset.link;
      if (!link) return;

      navigator.clipboard.writeText(link).then(() => {
        const originalText = btn.innerHTML;
        btn.innerHTML = '<span>✓ Copied!</span>';
        btn.classList.add('btn-success');
        setTimeout(() => {
          btn.innerHTML = originalText;
          btn.classList.remove('btn-success');
        }, 2500);
      }).catch(() => {
        prompt('Copy this secret quiz link:', link);
      });
    });
  });
});
