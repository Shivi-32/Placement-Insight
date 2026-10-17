"use strict";
// Business rules stay in Oracle; client-side code is intentionally minimal.
document.addEventListener("click", (event) => {
  const item = event.target.closest("[data-confirm]");
  if (item && !window.confirm(item.getAttribute("data-confirm"))) event.preventDefault();
});
