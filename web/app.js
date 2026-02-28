const evalForm = document.getElementById("eval-form");
const aiForm = document.getElementById("ai-form");
const evalOutput = document.getElementById("eval-output");
const aiOutput = document.getElementById("ai-output");

function pretty(value) {
  return JSON.stringify(value, null, 2);
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "request failed");
  }
  return payload;
}

evalForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  evalOutput.textContent = "Running deterministic checks...";
  try {
    const payload = {
      ingredient: document.getElementById("ingredient").value,
      concentration_pct: Number(document.getElementById("concentration").value),
      product_category: document.getElementById("category").value,
      target_population: document.getElementById("population").value,
    };
    const data = await postJson("/api/evaluate", payload);
    evalOutput.textContent = pretty(data);
  } catch (error) {
    evalOutput.textContent = `Error: ${error.message}`;
  }
});

aiForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  aiOutput.textContent = "Generating AI draft...";
  try {
    const payload = {
      legal_text: document.getElementById("legal-text").value,
      ingredient_hint: document.getElementById("ingredient-hint").value,
      annex_hint: document.getElementById("annex-hint").value,
      entry_hint: document.getElementById("entry-hint").value,
    };
    const data = await postJson("/api/ai/extract", payload);
    aiOutput.textContent = pretty(data);
  } catch (error) {
    aiOutput.textContent = `Error: ${error.message}`;
  }
});
