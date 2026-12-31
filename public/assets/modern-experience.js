(() => {
  'use strict';
  const box = document.querySelector('[data-mx-copy]');
  if (!box) return;
  const t = JSON.parse(box.dataset.mxCopy), form = document.getElementById('mx-interest-form');
  const by = id => document.getElementById(id);
  const message = by('mx-message'), summary = by('mx-summary'), email = by('mx-mail');
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const labels = [...form.querySelectorAll('input[type="checkbox"]:checked')].map(e => e.value);
    const lines = [t.subject, '', `${t.interests}: ${labels.join(', ') || t.nointerests}`, `${t.party}: ${by('mx-party').value}`, `${t.duration}: ${by('mx-duration').value}`, `${t.language}: ${by('mx-language').value}`];
    if (by('mx-date').value) lines.push(`${t.date}: ${by('mx-date').value}`);
    if (by('mx-details').value.trim()) lines.push('', `${t.details}:`, by('mx-details').value.trim());
    message.value = lines.join('\n');
    email.href = 'mailto:commercial@guelizmarrakech.com?subject=' + encodeURIComponent(t.subject) + '&body=' + encodeURIComponent(message.value);
    by('mx-copy-status').textContent = '';
    summary.hidden = false;
    message.focus({preventScroll:true});
    summary.scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
  });
  form.addEventListener('input', () => { if (!summary.hidden) summary.hidden = true; });
  by('mx-copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(message.value); by('mx-copy-status').textContent = t.copied; }
    catch (_) { message.focus(); message.select(); if (document.execCommand('copy')) by('mx-copy-status').textContent = t.copied; }
  });
})();
