const columns = document.querySelectorAll(".column");
const errorBox = document.getElementById("error");
let dragged = null;

function updateCounts() {
  columns.forEach((column) => {
    column.querySelector(".count").textContent = column.querySelectorAll(".card").length;
  });
}

function setPill(card, select) {
  card.querySelector(".pill").textContent = select.selectedOptions[0].text;
}

async function moveCard(card, column) {
  const oldList = card.parentElement;
  const select = card.querySelector("select");
  const oldStatus = select.value;
  const status = column.dataset.status;
  if (oldList.closest(".column") === column) return;

  select.value = status;
  setPill(card, select);
  column.querySelector(".cards").prepend(card);
  updateCounts();
  errorBox.hidden = true;

  try {
    const form = card.querySelector(".status-form");
    const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
    // An expired login answers with a redirect to the login page, so check for it
    if (!response.ok || response.url.includes("/accounts/login/")) throw new Error();
  } catch {
    select.value = oldStatus;
    setPill(card, select);
    oldList.prepend(card);
    updateCounts();
    errorBox.textContent = "The change was not saved. Reload the page and try again.";
    errorBox.hidden = false;
  }
}

document.querySelectorAll(".card").forEach((card) => {
  card.addEventListener("dragstart", (event) => {
    dragged = card;
    event.dataTransfer.setData("text/plain", "");
    card.classList.add("dragging");
  });
  card.addEventListener("dragend", () => {
    card.classList.remove("dragging");
    dragged = null;
  });
  card.querySelector("select").addEventListener("change", (event) => {
    const select = event.target;
    const target = document.querySelector(`.column[data-status="${select.value}"]`);
    select.value = card.closest(".column").dataset.status;
    card.querySelector("details").open = false;
    moveCard(card, target);
  });
});

columns.forEach((column) => {
  column.addEventListener("dragover", (event) => {
    if (!dragged) return;
    event.preventDefault();
    column.classList.add("over");
  });
  column.addEventListener("dragleave", (event) => {
    if (!column.contains(event.relatedTarget)) column.classList.remove("over");
  });
  column.addEventListener("drop", (event) => {
    event.preventDefault();
    column.classList.remove("over");
    if (dragged) moveCard(dragged, column);
  });
});

updateCounts();

const dialog = document.getElementById("new-task");
if (dialog) {
  document.querySelectorAll("[data-new]").forEach((button) => {
    button.addEventListener("click", () => {
      dialog.querySelector("select").value = button.dataset.new;
      dialog.showModal();
    });
  });
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  if (dialog.hasAttribute("data-open")) dialog.showModal();
}

document.getElementById("search")?.addEventListener("input", (event) => {
  const text = event.target.value.trim().toLowerCase();
  document.querySelectorAll(".card").forEach((card) => {
    card.hidden = !card.querySelector(".title").textContent.toLowerCase().includes(text);
  });
});

document.querySelectorAll("[data-view]").forEach((button) => {
  button.addEventListener("click", () => {
    document.getElementById("board").classList.toggle("list", button.dataset.view === "list");
    document.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("on", b === button));
  });
});

document.querySelectorAll("[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!confirm(form.dataset.confirm)) event.preventDefault();
  });
});

document.addEventListener("click", (event) => {
  document.querySelectorAll("details[open]").forEach((menu) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
});
