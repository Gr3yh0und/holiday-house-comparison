/* fresh.js 1.0.1 — an open page loads a new version of its app by itself (owner 2027-01-01).
 *
 * Master copy: infrastructure/templates/ui/fresh.js, rules: WEBAPP_PROJECT_STANDARD.md §17c. Each app keeps its own
 * unchanged copy, like graphite.css. An installed app has no reload button, and a phone keeps its page open for days.
 *
 * When you come back to the page, it asks the app's health address for the version. Another version than the page's own:
 * the page loads again, one try in 5 minutes. It does not when you have typed something or a dialog is open.
 *
 *   <html data-version="1.2.3">     the version of this page; without it the first answer counts
 *   <html data-health="health">     the health address, seen from the page; "health" when it is not there
 */
(function () {
  "use strict";
  var root = document.documentElement;
  var address = new URL(root.dataset.health || "health", document.baseURI).href;
  var mine = root.dataset.version || null;
  var typed = false;

  function inUse() {
    return typed || Array.prototype.some.call(
      document.querySelectorAll("dialog[open], [aria-modal='true']"),
      function (e) { return e.getClientRects().length > 0; });
  }

  // One try in 5 minutes for each version. In an update the health address can be new some seconds before the page is:
  // then the first load still brings the old page, and a later one the new page. But no loading again and again.
  function mayLoad(version) {
    try {
      var last = (sessionStorage.getItem("fresh " + address) || "").split(" ");
      if (last[0] === version && Date.now() - Number(last[1]) < 5 * 60 * 1000) return false;
      sessionStorage.setItem("fresh " + address, version + " " + Date.now());
      return true;
    } catch (e) { return false; }
  }

  function check() {
    if (document.hidden) return;
    fetch(address, { cache: "no-store", redirect: "manual" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (h) {
        var now = h && h.version ? String(h.version) : null;
        if (!now) return;
        if (mine === null) { mine = now; return; }
        if (now !== mine && !inUse() && mayLoad(now)) location.reload();
      })
      .catch(function () {});   // no network: the next time
  }

  document.addEventListener("input", function (e) {
    var t = e.target;
    if (t.isContentEditable || t.tagName === "TEXTAREA" ||
        (t.tagName === "INPUT" && !/^(search|checkbox|radio|range|button|submit|reset)$/.test(t.type))) typed = true;
  });
  document.addEventListener("visibilitychange", check);
  window.addEventListener("pageshow", check);   // also when the page comes back from the browser's memory
})();
