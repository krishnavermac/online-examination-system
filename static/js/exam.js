const form = document.querySelector("#exam");
const pages = [...form.querySelectorAll("fieldset")];
const jumps = [...form.querySelectorAll(".jump")];
const get = (id) => document.getElementById(id);
let index = 0,
  ending = false,
  submitted = false;
let deadline = Date.now() + Number(form.dataset.remaining);
let queue = Promise.resolve();
let revision = 0;
let savedRevision = 0;

function render(i) {
  index = i;
  let count = 0;
  pages.forEach((page, j) => {
    const answered = Boolean(page.querySelector("input:checked"));
    page.hidden = i !== j;
    jumps[j].classList.toggle("answered", answered);
    jumps[j].setAttribute("aria-current", i === j ? "step" : "false");
    if (answered) count++;
  });
  get("count").textContent = count + " of " + pages.length + " answered";
  form.querySelector("progress").value = count;
  get("prev").disabled = i === 0;
  get("next").hidden = i === pages.length - 1;
  get("review").textContent =
    count === pages.length
      ? "All questions answered. Your submission is final."
      : "Unanswered questions will receive zero points. Remaining questions — " +
        (pages.length - count) +
        ".";
}
function showWarnings(n) {
  get("warnings").textContent = "Tab switches · " + n + " of 3";
  get("warnings").classList.toggle("danger", n > 0);
}
function sync(action) {
  const version = revision;
  const data = new FormData(form);
  data.set("action", action);
  if (action === "save") get("saved").textContent = "Saving…";
  queue = queue
    .then(async () => {
      if (submitted) return;
      const res = await fetch(location.pathname, {
        method: "POST",
        body: data,
        signal: AbortSignal.timeout(8000),
      });
      if (!res.ok || res.redirected) throw new Error("Session unavailable");
      const state = await res.json();
      if (state.result) {
        submitted = true;
        location.replace(state.result);
        return;
      }
      deadline = Date.now() + state.remaining;
      showWarnings(state.warnings);
      if (action === "save") savedRevision = version;
      if (savedRevision === revision) {
        get("saved").textContent = "All answers saved";
        get("retry").hidden = true;
      }
      if (action === "expire") {
        ending = false;
        form
          .querySelectorAll("input[type=radio],button")
          .forEach((el) => (el.disabled = false));
        render(index);
      }
    })
    .catch(() => {
      get("saved").textContent =
        "Save failed. Check your connection and retry.";
      get("retry").hidden = false;
      if (action === "expire")
        get("saved").textContent =
          "Time expired. Reconnect and retry to view results.";
    });
}
function tick() {
  const secs = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
  get("time").textContent = [Math.floor(secs / 60), secs % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
  get("time").parentElement.classList.toggle("danger", secs <= 60);
  if (!secs && !ending && !submitted) {
    ending = true;
    if (get("confirm").open) get("confirm").close();
    form
      .querySelectorAll("input[type=radio],button:not(#retry)")
      .forEach((el) => (el.disabled = true));
    sync("expire");
  }
}
jumps.forEach((btn, i) => (btn.onclick = () => render(i)));
get("prev").onclick = () => render(index - 1);
get("next").onclick = () => render(index + 1);
get("finish").onclick = () => get("confirm").showModal();
get("retry").onclick = () => {
  get("retry").hidden = true;
  sync(ending ? "expire" : "save");
};
form.onchange = () => {
  revision++;
  render(index);
  sync("save");
};
form.onsubmit = () => {
  submitted = true;
  get("confirm").querySelector("button:last-child").disabled = true;
};
document.addEventListener("visibilitychange", () => {
  if (document.hidden && !submitted && !ending) sync("warning");
  else tick();
});
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
for (const event of ["copy", "cut", "paste", "contextmenu", "selectstart"])
  document.addEventListener(event, (e) => e.preventDefault());
render(0);
if (form.querySelector("input:checked"))
  get("saved").textContent = "All answers saved";
showWarnings(Number(form.dataset.warnings));
tick();
setInterval(tick, 500);
