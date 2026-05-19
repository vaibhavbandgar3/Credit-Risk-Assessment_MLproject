/* Cradix – Client-side JavaScript */

document.addEventListener('DOMContentLoaded', () => {
  // ── Auto-dismiss flash alerts after 5s ─────────────────────────
  document.querySelectorAll('.alert-dismissible').forEach(el => {
    setTimeout(() => {
      el.style.transition = 'opacity 0.4s';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 400);
    }, 5000);
  });

  // ── Password Visibility Toggle ─────────────────────────────────
  document.querySelectorAll('.password-toggle').forEach(btn => {
    btn.addEventListener('click', function () {
      const wrapper = this.closest('.password-wrapper');
      const input = wrapper.querySelector('input');
      const eyeOpen = this.querySelector('.icon-eye');
      const eyeOff = this.querySelector('.icon-eye-off');

      if (input.type === 'password') {
        input.type = 'text';
        eyeOpen.style.display = 'none';
        eyeOff.style.display = 'block';
      } else {
        input.type = 'password';
        eyeOpen.style.display = 'block';
        eyeOff.style.display = 'none';
      }
    });
  });

  // ── KYC File Upload Visual ─────────────────────────────────────
  const kycInput = document.getElementById('kycPhotoInput');
  const kycLabel = document.getElementById('kycUploadLabel');
  if (kycInput && kycLabel) {
    kycInput.addEventListener('change', function () {
      if (this.files.length > 0) {
        const name = this.files[0].name;
        kycLabel.innerHTML = `<span style="color:var(--emerald)">✓ ${name}</span>`;
      }
    });
  }

  // ── Dashboard Tab Persistence ──────────────────────────────────
  const tabLinks = document.querySelectorAll('[data-bs-toggle="pill"]');
  tabLinks.forEach(tab => {
    tab.addEventListener('shown.bs.tab', e => {
      localStorage.setItem('cradix_active_tab', e.target.getAttribute('href'));
    });
  });
  const savedTab = localStorage.getItem('cradix_active_tab');
  if (savedTab) {
    const el = document.querySelector(`[href="${savedTab}"]`);
    if (el) {
      const bsTab = new bootstrap.Tab(el);
      bsTab.show();
    }
  }

  // ── Mark Notifications Read ────────────────────────────────────
  const notifTab = document.querySelector('[href="#notifications"]');
  if (notifTab) {
    notifTab.addEventListener('shown.bs.tab', () => {
      fetch('/notifications/mark-read', { method: 'POST' })
        .then(() => {
          const badge = document.getElementById('notifBadge');
          if (badge) badge.style.display = 'none';
        })
        .catch(() => {});
    });
  }

  // ── Loan Form Validation ───────────────────────────────────────
  const loanForm = document.getElementById('loanApplicationForm');
  if (loanForm) {
    loanForm.addEventListener('submit', function (e) {
      let valid = true;
      const cs = parseInt(document.getElementById('credit_score')?.value || 0);
      if (cs < 300 || cs > 900) {
        alert('Credit Score must be between 300 and 900.');
        valid = false;
      }
      const usage = parseInt(document.getElementById('credit_limit_used_pct')?.value || 0);
      if (usage < 0 || usage > 100) {
        alert('Credit Usage must be between 0 and 100.');
        valid = false;
      }
      const loan = parseFloat(document.getElementById('loan_amount')?.value || 0);
      if (loan <= 0) {
        alert('Loan amount must be greater than 0.');
        valid = false;
      }
      if (!valid) e.preventDefault();
    });
  }

  // ── Number formatting in stat cards ────────────────────────────
  document.querySelectorAll('.format-inr').forEach(el => {
    const val = parseFloat(el.textContent);
    if (!isNaN(val)) {
      el.textContent = '₹' + val.toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      });
    }
  });
});
