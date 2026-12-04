const photo = document.querySelector("#photo");
const preview = document.querySelector("#preview-image");
const placeholder = document.querySelector("#placeholder");
const status = document.querySelector("#status");
const fileName = document.querySelector("#file-name");
const result = document.querySelector("#result");
const verdict = document.querySelector("#verdict");
const score = document.querySelector("#score");
const threshold = document.querySelector("#threshold");

const exposureResult = document.querySelector("#exposure-result");
const exposureVerdict = document.querySelector("#exposure-verdict");
const exposureScore = document.querySelector("#exposure-score");

const overallResult = document.querySelector("#overall-result");
const overallVerdict = document.querySelector("#overall-verdict");

const languagePicker = document.querySelector("#language");
const labels = [...document.querySelectorAll("[data-en]")].map(
  (element) => ({ element, es: element.textContent, en: element.dataset.en }),
);
const messages = {
  "Tu foto se analiza en este dispositivo.": "Your photo is analyzed on this device.",
  "Analizando la foto…": "Analyzing your photo…",
  "El archivo está vacío.": "The file is empty.",
  "La foto supera los 12 MiB.": "The photo exceeds 12 MiB.",
  "La foto supera los 16 megapíxeles.": "The photo exceeds 16 megapixels.",
  "La foto debe medir al menos 3 × 3 píxeles.": "The photo must be at least 3 × 3 pixels.",
  "Abre la demo desde su dirección local.": "Open the demo at its local address.",
  "Página no disponible.": "Page not found.",
  "Selecciona una foto desde la página.": "Select a photo from the page.",
  "El archivo está vacío o incompleto.": "The file is empty or incomplete.",
  "No se pudo abrir la foto. Usa un JPEG, PNG o WebP válido.": "Could not open the photo. Use a valid JPEG, PNG, or WebP.",
  "No se pudo analizar la foto. Comprueba que la demo local esté activa.": "Could not analyze the photo. Check that the local demo is running.",
  "Pasa los controles de la demo": "Passes the demo checks",
  "No pasa los controles de la demo": "Does not pass the demo checks",
  "Posible subexposición": "Possible underexposure",
  "Posible sobreexposición": "Possible overexposure",
  "Sin alerta de exposición": "No exposure warning",
  "Posible desenfoque": "Possible blur",
  "No se detectó desenfoque": "No blur detected",
};
let language = "es";
let statusMessage = status.textContent;
let currentResult;

function translate(message) {
  return language === "en" && message ? (messages[message] ?? "Could not analyze the photo.") : message;
}

function setStatus(message) {
  statusMessage = message;
  status.textContent = translate(message);
}

function renderResult() {
  if (!currentResult) return;
  const number = new Intl.NumberFormat(language === "en" ? "en-US" : "es-CO", { maximumFractionDigits: 3 });
  verdict.textContent = translate(currentResult.possible_blur ? "Posible desenfoque" : "No se detectó desenfoque");
  score.textContent = number.format(currentResult.score);
  threshold.textContent = number.format(currentResult.threshold);
  const exposure = currentResult.exposure;
  exposureVerdict.textContent = translate({
    underexposed: "Posible subexposición",
    overexposed: "Posible sobreexposición",
    no_warning: "Sin alerta de exposición",
  }[exposure.verdict]);
  exposureScore.textContent = number.format(exposure.score);
  exposureResult.classList.toggle("is-blurry", exposure.verdict !== "no_warning");
  const passes = !currentResult.possible_blur && exposure.verdict === "no_warning";
  overallVerdict.textContent = translate(passes ? "Pasa los controles de la demo" : "No pasa los controles de la demo");
  overallResult.classList.toggle("has-warning", !passes);
}

function setLanguage() {
  language = languagePicker.value;
  document.documentElement.lang = language;
  document.title = language === "en" ? "Listing quality | Marketplace AI" : "Análisis de publicaciones | Marketplace AI";
  for (const label of labels) label.element.textContent = label[language];
  languagePicker.setAttribute("aria-label", language === "en" ? "Language" : "Idioma");
  placeholder.parentElement.setAttribute("aria-label", language === "en" ? "Preview" : "Vista previa");
  preview.alt = language === "en" ? "Preview of the selected photo" : "Vista previa de la foto seleccionada";
  setStatus(statusMessage);
  renderResult();
}

languagePicker.addEventListener("change", setLanguage);

let pending;
let previewUrl;

function showError(message) {
  setStatus(message);
  status.classList.add("is-error");
}

function resetSelection() {
  pending?.abort();
  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
    previewUrl = undefined;
  }
  preview.hidden = true;
  preview.removeAttribute("src");
  placeholder.hidden = false;
  fileName.hidden = true;
  fileName.textContent = "";
  currentResult = undefined;
  result.hidden = true;
  exposureResult.hidden = true;
  overallResult.hidden = true;
  overallResult.classList.remove("has-warning");
  overallVerdict.textContent = "";
  exposureResult.classList.remove("is-blurry");
  exposureVerdict.textContent = "";
  exposureScore.textContent = "";
  result.classList.remove("is-blurry");
  verdict.textContent = "";
  score.textContent = "";
  threshold.textContent = "";
  status.classList.remove("is-error");
  setStatus("Tu foto se analiza en este dispositivo.");
}

photo.addEventListener("change", async () => {
  const file = photo.files[0];
  photo.value = "";
  resetSelection();
  if (!file) return;

  fileName.textContent = file.name;
  fileName.hidden = false;
  if (!file.size) {
    showError("El archivo está vacío.");
    return;
  }
  if (file.size > 12 * 1024 * 1024) {
    showError("La foto supera los 12 MiB.");
    return;
  }

  const request = new AbortController();
  pending = request;
  setStatus("Analizando la foto…");
  try {
    const response = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      cache: "no-store",
      body: file,
      signal: request.signal,
    });
    const payload = await response.json();
    if (request.signal.aborted) return;
    if (!response.ok) {
      showError(payload.error);
      return;
    }

    previewUrl = URL.createObjectURL(file);
    preview.src = previewUrl;
    preview.hidden = false;
    placeholder.hidden = true;
    currentResult = payload;
    renderResult();
    result.classList.toggle("is-blurry", payload.possible_blur);
    setStatus("");
    result.hidden = false;
    exposureResult.hidden = false;
    overallResult.hidden = false;
  } catch {
    if (!request.signal.aborted) showError("No se pudo analizar la foto. Comprueba que la demo local esté activa.");
  } finally {
    if (pending === request) pending = undefined;
  }
});
