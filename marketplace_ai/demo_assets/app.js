const photo = document.querySelector("#photo");
const preview = document.querySelector("#preview-image");
const placeholder = document.querySelector("#placeholder");
const status = document.querySelector("#status");
const fileName = document.querySelector("#file-name");
const result = document.querySelector("#result");
const verdict = document.querySelector("#verdict");
const score = document.querySelector("#score");
const threshold = document.querySelector("#threshold");
const number = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 6 });

let pending;
let previewUrl;

function showError(message) {
  status.textContent = message;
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
  result.hidden = true;
  result.classList.remove("is-blurry");
  verdict.textContent = "";
  score.textContent = "";
  threshold.textContent = "";
  status.classList.remove("is-error");
  status.textContent = "Tu foto se analiza en este dispositivo.";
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
  status.textContent = "Analizando la foto…";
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
    verdict.textContent = payload.possible_blur ? "Posible desenfoque" : "No se detectó desenfoque";
    score.textContent = number.format(payload.score);
    threshold.textContent = number.format(payload.threshold);
    result.classList.toggle("is-blurry", payload.possible_blur);
    status.textContent = "";
    result.hidden = false;
  } catch {
    if (!request.signal.aborted) showError("No se pudo analizar la foto. Comprueba que la demo local esté activa.");
  } finally {
    if (pending === request) pending = undefined;
  }
});
