const STORAGE_KEY = "pocket-ledger.entries.v1";
const CURRENCY_KEY = "pocket-ledger.currency.v1";

const categories = {
  received: { label: "Received", description: "Money received", direction: "Received from" },
  spent: { label: "Spent", description: "Money spent", direction: "Spent with" },
  owe: { label: "Need to return", description: "I need to return", direction: "Return to" },
  owed: { label: "To be returned", description: "To be returned to me", direction: "Return from" },
};

const summary = document.querySelector("#summary");
const entryList = document.querySelector("#entry-list");
const form = document.querySelector("#entry-form");
const currencySelect = document.querySelector("#currency");
const currencySymbol = document.querySelector("#currency-symbol");
const searchInput = document.querySelector("#search");
const filterSelect = document.querySelector("#filter");
const entryCount = document.querySelector("#entry-count");

let entries = readEntries();
let currency = readCurrency();

function readEntries() {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    if (!Array.isArray(stored)) return [];
    return stored.filter((entry) =>
      entry && typeof entry.id === "string" &&
      Object.hasOwn(categories, entry.type) &&
      typeof entry.name === "string" &&
      Number.isFinite(entry.amount) && entry.amount > 0 &&
      typeof entry.date === "string"
    );
  } catch {
    return [];
  }
}

function readCurrency() {
  const saved = localStorage.getItem(CURRENCY_KEY);
  return ["PKR", "USD", "EUR", "GBP", "INR", "CAD", "AUD"].includes(saved) ? saved : "PKR";
}

function saveEntries() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
}

function formatAmount(amount) {
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

function renderSummary() {
  summary.replaceChildren();
  for (const [type, category] of Object.entries(categories)) {
    const categoryEntries = entries.filter((entry) => entry.type === type);
    const total = categoryEntries.reduce((sum, entry) => sum + entry.amount, 0);
    const card = document.createElement("article");
    card.className = `summary-card ${type}`;
    const label = document.createElement("div");
    label.className = "summary-label";
    const dot = document.createElement("span");
    dot.className = "summary-dot";
    dot.setAttribute("aria-hidden", "true");
    label.append(dot, document.createTextNode(category.label));
    const amount = document.createElement("p");
    amount.className = "summary-total";
    amount.textContent = formatAmount(total);
    const count = document.createElement("p");
    count.className = "summary-count";
    count.textContent = `${categoryEntries.length} ${categoryEntries.length === 1 ? "entry" : "entries"}`;
    card.append(label, amount, count);
    summary.append(card);
  }
}

function renderEntries() {
  entryList.replaceChildren();
  const query = searchInput.value.trim().toLocaleLowerCase();
  const selectedType = filterSelect.value;
  const matching = entries
    .filter((entry) => selectedType === "all" || entry.type === selectedType)
    .filter((entry) => `${entry.name} ${entry.note || ""}`.toLocaleLowerCase().includes(query))
    .sort((a, b) => b.date.localeCompare(a.date) || b.id.localeCompare(a.id));

  entryCount.textContent = `${matching.length} ${matching.length === 1 ? "entry" : "entries"}`;
  if (!matching.length) {
    const empty = document.createElement("div");
    empty.className = `empty-state${entries.length ? " filtered-empty" : ""}`;
    if (!entries.length) {
      const icon = document.createElement("span");
      icon.className = "empty-icon";
      icon.setAttribute("aria-hidden", "true");
      icon.textContent = "↗";
      empty.append(icon);
    }
    empty.append(document.createTextNode(entries.length ? "No entries match your search." : "Nothing here yet. Add your first entry to get started."));
    entryList.append(empty);
    return;
  }

  const groups = selectedType === "all" ? Object.keys(categories) : [selectedType];
  for (const type of groups) {
    const groupEntries = matching.filter((entry) => entry.type === type);
    if (!groupEntries.length) continue;

    const group = document.createElement("section");
    group.className = `entry-group ${type}`;
    const heading = document.createElement("h3");
    heading.className = "group-heading";
    const dot = document.createElement("span");
    dot.className = "summary-dot";
    dot.setAttribute("aria-hidden", "true");
    heading.append(dot, document.createTextNode(categories[type].label));
    group.append(heading);

    for (const entry of groupEntries) group.append(createEntryRow(entry));
    entryList.append(group);
  }
}

function createEntryRow(entry) {
  const row = document.createElement("article");
  row.className = "entry-row";
  const main = document.createElement("div");
  main.className = "entry-main";
  const name = document.createElement("p");
  name.className = "entry-name";
  name.textContent = entry.name;
  const meta = document.createElement("p");
  meta.className = "entry-meta";
  const date = new Date(`${entry.date}T00:00:00`);
  const formattedDate = Number.isNaN(date.valueOf())
    ? entry.date
    : new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(date);
  meta.textContent = `${categories[entry.type].direction} · ${formattedDate}${entry.note ? ` · ${entry.note}` : ""}`;
  main.append(name, meta);

  const amount = document.createElement("span");
  amount.className = "entry-amount";
  amount.textContent = formatAmount(entry.amount);

  const actions = document.createElement("div");
  actions.className = "entry-actions";
  const remove = document.createElement("button");
  remove.className = "delete-button";
  remove.type = "button";
  remove.setAttribute("aria-label", `Delete entry for ${entry.name}`);
  remove.title = "Delete entry";
  remove.textContent = "×";
  remove.addEventListener("click", () => {
    entries = entries.filter((item) => item.id !== entry.id);
    saveEntries();
    render();
  });
  actions.append(remove);
  row.append(main, amount, actions);
  return row;
}

function render() {
  renderSummary();
  renderEntries();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const amount = Number(data.get("amount"));
  const name = String(data.get("name")).trim();
  if (!name || !Number.isFinite(amount) || amount <= 0) return;

  entries.push({
    id: crypto.randomUUID(),
    type: String(data.get("type")),
    name,
    amount,
    date: String(data.get("date")),
    note: String(data.get("note")).trim(),
  });
  saveEntries();
  form.reset();
  document.querySelector("#date").value = new Date().toISOString().slice(0, 10);
  render();
  document.querySelector("#name").focus();
});

currencySelect.value = currency;
currencySymbol.textContent = new Intl.NumberFormat(undefined, { style: "currency", currency })
  .formatToParts(0).find((part) => part.type === "currency")?.value || currency;
currencySelect.addEventListener("change", () => {
  currency = currencySelect.value;
  localStorage.setItem(CURRENCY_KEY, currency);
  currencySymbol.textContent = new Intl.NumberFormat(undefined, { style: "currency", currency })
    .formatToParts(0).find((part) => part.type === "currency")?.value || currency;
  render();
});

searchInput.addEventListener("input", renderEntries);
filterSelect.addEventListener("change", renderEntries);
document.querySelector("#today").textContent = new Intl.DateTimeFormat(undefined, {
  weekday: "long", month: "long", day: "numeric",
}).format(new Date());
document.querySelector("#date").value = new Date().toISOString().slice(0, 10);
render();
