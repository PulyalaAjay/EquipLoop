(function () {
  // 1. Theme Toggle (persisted)
  const root = document.documentElement;
  const savedTheme = localStorage.getItem('equiploop_theme') || 'dark';
  root.setAttribute('data-theme', savedTheme);

  const themeBtn = document.getElementById('theme-toggle');
  if (themeBtn) {
    const syncIcon = () => {
      const current = root.getAttribute('data-theme') || 'dark';
      themeBtn.setAttribute(
        'aria-label',
        `Switch to ${current === 'dark' ? 'light' : 'dark'} theme`
      );
      themeBtn.textContent = current === 'dark' ? '☀' : '☾';
    };
    syncIcon();
    themeBtn.addEventListener('click', () => {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('equiploop_theme', next);
      syncIcon();
    });
  }

  // 2. Native <dialog> Light-Dismiss Fallback for browsers without closedby
  document.querySelectorAll('dialog.atelier-dialog').forEach((dialog) => {
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      dialog.addEventListener('click', (event) => {
        if (event.target !== dialog) return;
        const rect = dialog.getBoundingClientRect();
        const inside =
          rect.top <= event.clientY &&
          event.clientY <= rect.top + rect.height &&
          rect.left <= event.clientX &&
          event.clientX <= rect.left + rect.width;
        if (!inside) dialog.close();
      });
    }
    dialog.addEventListener('close', () => {
      dialog.returnValue = '';
    });
  });

  // 3. Checkout & Review Modal Openers on Exchanges page
  const checkoutDialog = document.getElementById('checkout-dialog');
  const checkoutForm = document.getElementById('checkout-dialog-form');
  const checkoutSubtitle = document.getElementById('checkout-dialog-subtitle');
  document.querySelectorAll('[data-open-checkout]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!checkoutDialog || !checkoutForm) return;
      checkoutForm.action = btn.dataset.actionUrl;
      if (checkoutSubtitle) {
        checkoutSubtitle.textContent = `Confirm pickup for ${btn.dataset.listingTitle}`;
      }
      const codeInput = checkoutForm.querySelector('input[name="handoff_code"]');
      if (codeInput) codeInput.value = '';
      checkoutDialog.showModal();
    });
  });

  const reviewDialog = document.getElementById('review-dialog');
  const reviewForm = document.getElementById('review-dialog-form');
  const reviewSubtitle = document.getElementById('review-dialog-subtitle');
  document.querySelectorAll('[data-open-review]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!reviewDialog || !reviewForm) return;
      reviewForm.action = btn.dataset.actionUrl;
      if (reviewSubtitle) {
        reviewSubtitle.textContent = btn.dataset.listingTitle;
      }
      reviewDialog.showModal();
    });
  });

  // 4. Show/Hide Password Toggles
  document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = document.getElementById(btn.dataset.togglePassword);
      if (!target) return;
      const isPassword = target.type === 'password';
      target.type = isPassword ? 'text' : 'password';
      btn.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
      btn.textContent = isPassword ? 'Hide' : 'Show';
    });
  });

  // 5. Live Loop Credit Estimator on Listing Detail Page
  const bookingBox = document.getElementById('booking-estimator');
  if (bookingBox) {
    const rate = Number(bookingBox.dataset.rate || 0);
    const deposit = Number(bookingBox.dataset.deposit || 0);
    const unitLabel = bookingBox.dataset.unitLabel || 'day';
    const startInput = document.getElementById('id_start_date');
    const endInput = document.getElementById('id_end_date');
    const unitsInput = document.getElementById('id_units');

    const unitsSpan = document.getElementById('est-units');
    const usageSpan = document.getElementById('est-usage');
    const totalSpan = document.getElementById('est-total');
    const submitSpan = document.getElementById('est-submit-total');

    const updateEstimate = () => {
      let units = 1;
      if (unitLabel === 'hour' && unitsInput) {
        units = Math.max(1, Number(unitsInput.value) || 1);
      } else if (startInput && endInput) {
        if (endInput.value < startInput.value) {
          endInput.value = startInput.value;
        }
        const s = new Date(startInput.value);
        const e = new Date(endInput.value);
        if (!Number.isNaN(s.getTime()) && !Number.isNaN(e.getTime()) && e >= s) {
          units = Math.round((e - s) / 86400000) + 1;
        }
      }
      const usage = units * rate;
      const total = usage + deposit;
      if (unitsSpan) unitsSpan.textContent = `${units} ${unitLabel}(s) × ${rate} CR`;
      if (usageSpan) usageSpan.textContent = `${usage} CR`;
      if (totalSpan) totalSpan.textContent = `${total} CR`;
      if (submitSpan) submitSpan.textContent = `${total} CR`;
    };

    [startInput, endInput, unitsInput].forEach((el) => {
      if (el) el.addEventListener('input', updateEstimate);
      if (el) el.addEventListener('change', updateEstimate);
    });
    updateEstimate();
  }

  // 6. Dynamic Spec Rows & Kind Toggle on Share Listing Page
  const specContainer = document.getElementById('spec-rows');
  const addSpecBtn = document.getElementById('add-spec-row');
  if (specContainer && addSpecBtn) {
    addSpecBtn.addEventListener('click', () => {
      const row = document.createElement('div');
      row.className = 'spec-row';
      row.style.cssText = 'display:grid;grid-template-columns:1fr 1fr;gap:0.65rem;';
      row.innerHTML =
        '<input type="text" name="spec_key" class="input" placeholder="Key (e.g. Voltage)">' +
        '<input type="text" name="spec_value" class="input" placeholder="Value (e.g. 18V Brushless)">';
      specContainer.appendChild(row);
    });
  }

  const kindSelect = document.getElementById('id_kind');
  const toolOnlyFields = document.querySelectorAll('[data-tool-only]');
  const rateLabel = document.getElementById('rate-unit-label');
  if (kindSelect) {
    const syncKind = () => {
      const isTool = kindSelect.value === 'tool';
      toolOnlyFields.forEach((el) => {
        el.style.display = isTool ? '' : 'none';
      });
      if (rateLabel) {
        rateLabel.textContent = isTool ? 'Rate (CR / day)' : 'Rate (CR / hour)';
      }
    };
    syncKind();
    kindSelect.addEventListener('change', syncKind);
  }
})();
