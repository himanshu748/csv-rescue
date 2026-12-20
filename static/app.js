"use strict";
const byId = (id) => document.getElementById(id);
const sample = byId("sample"), file = byId("file"), status = byId("status"), panel = byId("report");
const clean = byId("download-clean"), review = byId("download-review");
let current = null;

function message(text, error = false) {
  status.textContent = text;
  status.classList.toggle("error", error);
}

function render(result) {
  current = result.report;
  const counters = [["Input rows", "input"], ["Ready to import", "ready"], ["Needs review", "review"], ["Duplicates removed", "duplicates"]];
  const nodes = counters.map(([title, key]) => {
    const div = document.createElement("div");
    const term = document.createElement("dt"), count = document.createElement("dd");
    term.textContent = title; count.textContent = current.counts[key];
    div.append(term, count); return div;
  });
  byId("counts").replaceChildren(...nodes);
  const rows = current.issues.map(({row, kind, detail}) => {
    const tr = document.createElement("tr");
    [row, kind, detail].forEach((value) => { const td = document.createElement("td"); td.textContent = value; tr.append(td); });
    return tr;
  });
  byId("issues").replaceChildren(...rows);
  if (!rows.length) byId("issues").insertRow().insertCell().textContent = "No issues found.";
  const omitted = current.counts.issues - rows.length;
  byId("issues-note").textContent = omitted > 0 ? omitted + " additional issues not shown." : "";
  byId("runtime").textContent = "Deterministic check";
  review.hidden = !current.counts.review;
  panel.hidden = false;
  byId("report-title").focus({preventScroll:true});
  panel.scrollIntoView({block:"nearest"});
}

async function run(input) {
  if (sample.disabled) return;
  if (input && input.size > 128 * 1024) {
    message("This file exceeds the 128 KB limit.", true); return;
  }
  sample.disabled = file.disabled = true;
  panel.hidden = true;
  message(input ? "Checking the selected CSV…" : "Checking the synthetic workshop export…");
  try {
    const res = await fetch(input ? "/api/rescue" : "/api/sample", input ?
      {method:"POST",headers:{"Content-Type":"text/csv"},body:input} : {method:"POST"});
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "The check didn’t finish.");
    render(data);
    message(input ? input.name + " checked. Your source file was not changed." : "Synthetic sample checked. Nothing was sent to a chat service.");
  } catch (error) {
    message(error.message || "Can’t reach the checker. Try again.", true);
  } finally {
    sample.disabled = file.disabled = false;
    file.value = "";
  }
}

function save(key, filename) {
  if (!current) return;
  const url = URL.createObjectURL(new Blob([current[key]], {type:"text/csv;charset=utf-8"}));
  const link = document.createElement("a");
  link.href=url; link.download=filename; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

sample.addEventListener("click", () => run());
file.addEventListener("change", () => { if (file.files[0]) void run(file.files[0]); });
clean.addEventListener("click", () => save("cleanCsv", "csv-rescue-clean.csv"));
review.addEventListener("click", () => save("reviewCsv", "csv-rescue-review.csv"));
fetch("/api/status").then(r => r.json()).then(({uploadEnabled}) => {
  byId("upload").hidden = !uploadEnabled;
  if (uploadEnabled) {
    byId("intake-copy").textContent += " Or open a UTF-8 CSV on this local server (128 KB maximum).";
  }
}).catch(() => {});
