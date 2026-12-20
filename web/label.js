const key = location.hash.slice(1),
  q = (id) => document.getElementById(id);
if (/^[0-9a-f]{64}$/.test(key))
  q("video").src = "/api/" + key + "/media/video.mp4";
q("mark").onclick = () =>
  (q("visible").value = q("video").currentTime.toFixed(3));
document.querySelector("form").onsubmit = async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(
    ["day", "condition", "split", "truth"].map((n) => [n, q(n).value]),
  );
  data.visible = q("visible").value ? +q("visible").value : null;
  const r = await fetch("/api/" + key + "/label", {
    method: "POST",
    headers: { "X-Drishti": "local", "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  q("status").textContent = r.ok
    ? "Saved. Refresh the evidence page."
    : (await r.json()).detail;
};
