(() => {
  "use strict";
  const request = document.querySelector("[data-private-services]");
  if (!request) return;
  const copy = JSON.parse(request.dataset.copy);
  const category = document.getElementById("ps-category");
  const details = document.getElementById("ps-details");
  const area = document.getElementById("ps-area");
  const time = document.getElementById("ps-time");
  const status = document.getElementById("ps-status");
  document.querySelectorAll(".ps-choose").forEach(link => link.addEventListener("click", event => {
    event.preventDefault();
    category.value = link.dataset.category;
    document.getElementById("request").scrollIntoView({block:"start",behavior:"smooth"});
    category.focus({preventScroll:true});
  }));
  document.getElementById("ps-prepare").addEventListener("click", () => {
    if (!category.value || details.value.trim().length < 10) {
      status.textContent = copy.missing;
      (!category.value ? category : details).focus();
      return;
    }
    const label = category.selectedOptions[0].textContent;
    const body = [copy.category + ": " + label, copy.detail_label + ": " + details.value.trim()];
    if (area.value.trim()) body.push(copy.location + ": " + area.value.trim());
    if (time.value.trim()) body.push(copy.timeline + ": " + time.value.trim());
    const href = "mailto:commercial@guelizmarrakech.com?subject=" + encodeURIComponent(copy.subject + label) + "&body=" + encodeURIComponent(body.join("\r\n"));
    status.textContent = copy.email_status;
    window.location.href = href;
  });
})();
