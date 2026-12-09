"use strict";
// Client-side behaviour is limited to interface controls. All placement rules
// and state-changing operations continue to use the existing Flask/Oracle flow.

document.addEventListener("click", (event) => {
  const confirmTarget = event.target.closest("[data-confirm]");
  if (confirmTarget && !window.confirm(confirmTarget.getAttribute("data-confirm"))) {
    event.preventDefault();
    return;
  }

  const dismissButton = event.target.closest("[data-dismiss-alert]");
  if (dismissButton) {
    const alert = dismissButton.closest(".flash");
    if (alert) alert.remove();
  }

  const closeButton = event.target.closest("[data-nav-close]");
  if (closeButton) closeNavigation();

  const navLink = event.target.closest(".sidebar-nav a, .public-nav a");
  if (navLink && window.matchMedia("(max-width: 900px)").matches) {
    closeNavigation();
  }

  const clearSearch = event.target.closest("[data-clear-job-search]");
  if (clearSearch) {
    const searchInput = document.querySelector("[data-job-search]");
    if (searchInput) {
      searchInput.value = "";
      searchInput.dispatchEvent(new Event("input", { bubbles: true }));
      searchInput.focus();
    }
  }
});

function closeNavigation() {
  document.querySelectorAll("[data-nav-toggle]").forEach((toggle) => {
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Open navigation");
  });
  document.querySelectorAll(".app-sidebar.is-open, .public-nav.is-open").forEach((nav) => {
    nav.classList.remove("is-open");
  });
  document.querySelectorAll("[data-nav-close]").forEach((scrim) => {
    scrim.hidden = true;
  });
  document.body.classList.remove("nav-open");
}

document.querySelectorAll("[data-nav-toggle]").forEach((toggle) => {
  toggle.addEventListener("click", () => {
    const targetId = toggle.getAttribute("aria-controls");
    const target = targetId ? document.getElementById(targetId) : null;
    if (!target) return;

    const opening = !target.classList.contains("is-open");
    closeNavigation();
    if (opening) {
      target.classList.add("is-open");
      toggle.setAttribute("aria-expanded", "true");
      toggle.setAttribute("aria-label", "Close navigation");
      const scrim = document.querySelector("[data-nav-close]");
      if (scrim && target.classList.contains("app-sidebar")) scrim.hidden = false;
      document.body.classList.add("nav-open");
    }
  });
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeNavigation();
});

// This filters only the job cards already rendered by Flask. It does not make
// network requests, fabricate results, or replace the backend's eligibility/fit.
const jobSearch = document.querySelector("[data-job-search]");
if (jobSearch) {
  const grid = document.querySelector("[data-job-grid]");
  const cards = grid ? Array.from(grid.querySelectorAll("[data-job-card]")) : [];
  const emptyState = document.querySelector("[data-job-search-empty]");
  const resultsCount = document.querySelector("[data-job-results-count]");

  const updateVisibleJobs = () => {
    const term = jobSearch.value.trim().toLocaleLowerCase();
    let visible = 0;
    cards.forEach((card) => {
      const match = !term || card.textContent.toLocaleLowerCase().includes(term);
      card.hidden = !match;
      if (match) visible += 1;
    });
    if (emptyState) emptyState.hidden = visible !== 0;
    if (grid) grid.hidden = visible === 0;
    if (resultsCount) {
      resultsCount.textContent = `${visible} ${visible === 1 ? "opportunity" : "opportunities"} in this view`;
    }
  };

  jobSearch.addEventListener("input", updateVisibleJobs);
}
