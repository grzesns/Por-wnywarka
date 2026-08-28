const form = document.getElementById("searchForm");
const queryInput = document.getElementById("query");
const searchBtn = document.getElementById("searchBtn");
const btnText = searchBtn.querySelector(".btn__text");
const btnLoader = searchBtn.querySelector(".btn__loader");
const minSavingsInput = document.getElementById("minSavings");
const minSavingsValue = document.getElementById("minSavingsValue");
const matchThresholdInput = document.getElementById("matchThreshold");
const matchThresholdValue = document.getElementById("matchThresholdValue");
const resultsEl = document.getElementById("results");
const emptyState = document.getElementById("emptyState");
const statsEl = document.getElementById("stats");
const warningsEl = document.getElementById("warnings");
const statusBadge = document.getElementById("statusBadge");
const statusText = document.getElementById("statusText");

minSavingsInput.addEventListener("input", () => {
  minSavingsValue.textContent = `${minSavingsInput.value}%`;
});

matchThresholdInput.addEventListener("input", () => {
  matchThresholdValue.textContent = matchThresholdInput.value;
});

function formatPrice(price) {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: "PLN",
    minimumFractionDigits: 2,
  }).format(price);
}

function setLoading(loading) {
  searchBtn.disabled = loading;
  btnText.hidden = loading;
  btnLoader.hidden = !loading;
}

function showWarnings(warnings) {
  if (!warnings || warnings.length === 0) {
    warningsEl.hidden = true;
    warningsEl.innerHTML = "";
    return;
  }

  warningsEl.hidden = false;
  warningsEl.innerHTML = warnings
    .map((w) => `<div class="warning">⚠️ ${escapeHtml(w)}</div>`)
    .join("");
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function renderOffer(product, platformClass) {
  const imageHtml = product.image
    ? `<img class="offer__image" src="${escapeHtml(product.image)}" alt="" loading="lazy">`
    : `<div class="offer__image offer__image--placeholder">📦</div>`;

  const sellerHtml = product.seller
    ? `<div class="offer__seller">Sprzedawca: ${escapeHtml(product.seller)}</div>`
    : "";

  const platformLabel = platformClass === "amazon" ? "Amazon.pl" : "Allegro.pl";

  return `
    <div class="offer offer--${platformClass}">
      ${imageHtml}
      <div class="offer__content">
        <div class="offer__platform">${platformLabel}</div>
        <div class="offer__title">${escapeHtml(product.title)}</div>
        <div class="offer__price">${formatPrice(product.price)}</div>
        ${sellerHtml}
        <a class="offer__link" href="${escapeHtml(product.url)}" target="_blank" rel="noopener noreferrer">
          Zobacz ofertę →
        </a>
      </div>
    </div>
  `;
}

function renderDeal(deal) {
  return `
    <article class="deal-card">
      <div class="deal-card__header">
        <span class="deal-card__savings">
          Oszczędzasz ${formatPrice(deal.savings_amount)} (${deal.savings_percent}%)
        </span>
        <span class="deal-card__match">Dopasowanie: ${deal.match_score}%</span>
      </div>
      <div class="deal-card__body">
        ${renderOffer(deal.amazon, "amazon")}
        <div class="deal-card__divider">vs</div>
        ${renderOffer(deal.allegro, "allegro")}
      </div>
    </article>
  `;
}

function renderResults(data) {
  emptyState.hidden = true;
  statsEl.hidden = false;

  document.getElementById("statAmazon").textContent = data.amazon_count;
  document.getElementById("statAllegro").textContent = data.allegro_count;
  document.getElementById("statDeals").textContent = data.comparisons.length;

  showWarnings(data.warnings);

  if (data.comparisons.length === 0) {
    resultsEl.innerHTML = `
      <div class="no-results">
        <h3>Brak okazji dla „${escapeHtml(data.query)}”</h3>
        <p>
          ${
            data.allegro_count === 0
              ? "Nie udało się pobrać ofert z Allegro. Sprawdź konfigurację SCRAPFLY_KEY."
              : "Nie znaleziono produktów znacząco tańszych na Amazonie. Spróbuj obniżyć próg oszczędności lub zmień frazę."
          }
        </p>
      </div>
    `;
    return;
  }

  resultsEl.innerHTML = data.comparisons.map(renderDeal).join("");
}

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();

    if (data.scrapfly_configured || data.allegro_api_configured) {
      statusBadge.className = "status status--ok";
      statusText.textContent = "Allegro: skonfigurowane";
    } else {
      statusBadge.className = "status status--warn";
      statusText.textContent = "Allegro: wymaga SCRAPFLY_KEY";
    }
  } catch {
    statusBadge.className = "status status--warn";
    statusText.textContent = "Błąd połączenia";
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const query = queryInput.value.trim();
  if (!query) return;

  setLoading(true);
  resultsEl.innerHTML = "";
  emptyState.hidden = true;

  const params = new URLSearchParams({
    q: query,
    min_savings: minSavingsInput.value,
    match_threshold: matchThresholdInput.value,
  });

  try {
    const res = await fetch(`/api/search?${params}`);
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || "Błąd wyszukiwania");
    }

    renderResults(data);
  } catch (err) {
    showWarnings([err.message]);
    resultsEl.innerHTML = `
      <div class="no-results">
        <h3>Wystąpił błąd</h3>
        <p>${escapeHtml(err.message)}</p>
      </div>
    `;
    statsEl.hidden = true;
  } finally {
    setLoading(false);
  }
});

checkHealth();
