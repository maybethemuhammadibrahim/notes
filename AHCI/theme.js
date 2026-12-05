/* Applies the saved theme before first paint; wires the toggle button. */
(function () {
  var r = document.documentElement, k = "ahci-theme", s = null;
  try { s = localStorage.getItem(k); } catch (e) {}
  if (s) r.setAttribute("data-theme", s);
  function cur() {
    return r.getAttribute("data-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  }
  function label() {
    document.querySelectorAll(".theme-toggle").forEach(function (b) {
      b.textContent = cur() === "dark" ? "☀ Light" : "🌙 Dark";
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    label();
    document.querySelectorAll(".theme-toggle").forEach(function (b) {
      b.addEventListener("click", function () {
        var n = cur() === "dark" ? "light" : "dark";
        r.setAttribute("data-theme", n);
        try { localStorage.setItem(k, n); } catch (e) {}
        label();
      });
    });
  });
})();
