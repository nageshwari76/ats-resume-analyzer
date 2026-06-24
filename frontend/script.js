// ===========================================================
// SCANLINE — frontend logic
// Handles file selection, calls the backend /analyze endpoint,
// and renders the scoring breakdown into the results section.
// ===========================================================

const API_BASE = "http://127.0.0.1:8000";

const dropzone = document.getElementById("dropzone");
const dropzoneText = document.getElementById("dropzone-text");
const resumeInput = document.getElementById("resume-input");
const jdInput = document.getElementById("jd-input");
const runBtn = document.getElementById("run-btn");
const runError = document.getElementById("run-error");
const resultsSection = document.getElementById("results");

let selectedFile = null;

// ---------- File selection (click + drag/drop) ----------

resumeInput.addEventListener("change", (e) => {
  if (e.target.files.length > 0) {
    setSelectedFile(e.target.files[0]);
  }
});

["dragenter", "dragover"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("drag-over");
  });
});

["dragleave", "drop"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("drag-over");
  });
});

dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) setSelectedFile(file);
});

function setSelectedFile(file) {
  selectedFile = file;
  dropzone.classList.add("has-file");
  dropzoneText.innerHTML = `<strong>${escapeHtml(file.name)}</strong><br><span class="dropzone-sub">Click to replace</span>`;
}

// ---------- Run scan ----------

runBtn.addEventListener("click", async () => {
  runError.textContent = "";

  if (!selectedFile) {
    runError.textContent = "Add a resume file first.";
    return;
  }
  const jdText = jdInput.value.trim();
  if (!jdText) {
    runError.textContent = "Paste the job description first.";
    return;
  }

  setLoading(true);

  try {
    const formData = new FormData();
    formData.append("resume_file", selectedFile);
    formData.append("job_description", jdText);

    const response = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const errBody = await response.json().catch(() => ({}));
      throw new Error(errBody.detail || `Request failed (${response.status})`);
    }

    const data = await response.json();
    renderResults(data);
  } catch (err) {
    runError.textContent = err.message || "Something went wrong. Is the backend running on :8000?";
  } finally {
    setLoading(false);
  }
});

function setLoading(isLoading) {
  runBtn.disabled = isLoading;
  runBtn.querySelector(".run-btn-label").textContent = isLoading ? "SCANNING…" : "RUN SCAN";
}

// ---------- Render results ----------

function renderResults(data) {
  resultsSection.hidden = false;

  document.getElementById("scan-id").textContent =
    `SCAN // ${new Date().toLocaleTimeString()}`;

  // Gauge
  const score = Math.round(data.overall_score);
  const gaugeFill = document.getElementById("gauge-fill");
  const circumference = 267; // matches stroke-dasharray in CSS
  const offset = circumference - (circumference * score) / 100;

  requestAnimationFrame(() => {
    gaugeFill.style.strokeDashoffset = offset;
  });

  document.getElementById("gauge-number").textContent = score;

  let gaugeColor = "#5fffa0"; // phosphor
  if (score < 50) gaugeColor = "#ff6b5e"; // red
  else if (score < 75) gaugeColor = "#ffb454"; // amber
  gaugeFill.style.stroke = gaugeColor;

  // Verdict
  const verdictLabel = document.getElementById("verdict-label");
  const verdictDesc = document.getElementById("verdict-desc");
  if (score >= 80) {
    verdictLabel.textContent = "Strong match";
    verdictLabel.style.color = "#5fffa0";
    verdictDesc.textContent = "This resume is well-aligned with the job description and should pass most ATS keyword filters.";
  } else if (score >= 60) {
    verdictLabel.textContent = "Moderate match";
    verdictLabel.style.color = "#ffb454";
    verdictDesc.textContent = "This resume has reasonable overlap but is missing some signals the ATS is likely scanning for.";
  } else {
    verdictLabel.textContent = "Weak match";
    verdictLabel.style.color = "#ff6b5e";
    verdictDesc.textContent = "This resume is likely to be filtered out before reaching a human reviewer. Review the fix list below.";
  }

  // Breakdown bars
  const breakdown = data.breakdown;
  document.querySelectorAll(".breakdown-row").forEach((row) => {
    const key = row.dataset.key;
    const val = breakdown[key] ?? 0;
    row.querySelector(".breakdown-fill").style.width = `${val}%`;
    row.querySelector(".breakdown-val").textContent = `${val}%`;
  });

  // Chips
  renderChips("matched-chips", data.matched_skills, "matched");
  renderChips("missing-chips", data.missing_skills, "missing");
  document.getElementById("matched-count").textContent = data.matched_skills.length;
  document.getElementById("missing-count").textContent = data.missing_skills.length;

  // Fix list
  const fixList = document.getElementById("fix-list");
  fixList.innerHTML = "";
  data.suggestions.forEach((s) => {
    const li = document.createElement("li");
    li.textContent = s;
    fixList.appendChild(li);
  });

  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderChips(containerId, items, className) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";

  if (!items || items.length === 0) {
    const empty = document.createElement("div");
    empty.className = "chip-empty";
    empty.textContent = "None found.";
    container.appendChild(empty);
    return;
  }

  items.forEach((item) => {
    const chip = document.createElement("span");
    chip.className = `chip ${className}`;
    chip.textContent = item;
    container.appendChild(chip);
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}
