"use strict";

const $ = (id) => document.getElementById(id);
const fileInput = $("image");
const statusEl = $("status");
const analyzeBtn = $("analyze");
let spokenText = "";

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.className = isError ? "error" : "";
}

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (!file) return;
  $("preview").src = URL.createObjectURL(file);
  $("preview").hidden = false;
});

function renderResult(data) {
  const { diagnosis, mandi, disclaimer } = data;
  $("crop").textContent = diagnosis.crop;
  $("problem").textContent = diagnosis.problem;
  $("confidence").textContent = diagnosis.confidence;
  $("organic").textContent = diagnosis.organic_option;
  $("warning").textContent = diagnosis.warning;
  $("disclaimer").textContent = disclaimer;

  const steps = $("steps");
  steps.replaceChildren(...diagnosis.treatment_steps.map((text) => {
    const li = document.createElement("li");
    li.textContent = text; // textContent (not innerHTML) prevents XSS
    return li;
  }));

  const advice = mandi.advice;
  $("mandi").textContent = advice
    ? `${advice.best_market} mandi me sabse achha bhaav: Rs ${advice.best_price}/quintal ` +
      `(average se ${advice.extra_percent}% zyada). Data: ${mandi.source}.`
    : "Is fasal ka mandi data abhi uplabdh nahi hai.";

  spokenText = [diagnosis.problem, ...diagnosis.treatment_steps, diagnosis.organic_option].join(". ");
  $("result").hidden = false;
  $("result").scrollIntoView({ behavior: "smooth" });
}

analyzeBtn.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) return setStatus("Pehle fasal ki photo chuniye.", true);

  const form = new FormData();
  form.append("image", file);
  form.append("language", $("language").value);
  form.append("state", $("state").value);

  analyzeBtn.disabled = true;
  setStatus("Jaanch ho rahi hai...");
  try {
    const response = await fetch("/api/analyze", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Kuch galat ho gaya.");
    renderResult(data);
    setStatus("");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    analyzeBtn.disabled = false;
  }
});

$("speak").addEventListener("click", () => {
  if (!("speechSynthesis" in window) || !spokenText) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(spokenText);
  utterance.lang = { hindi: "hi-IN", english: "en-IN", marathi: "mr-IN", punjabi: "pa-IN",
    gujarati: "gu-IN", tamil: "ta-IN", telugu: "te-IN", bengali: "bn-IN" }[$("language").value];
  window.speechSynthesis.speak(utterance);
});
