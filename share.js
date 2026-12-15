// Share buttons and a little confetti for the IPL 2027 Auction War Room.
//
// Any element with [data-share] becomes a row of WhatsApp, X, Facebook and Reddit links.
//   data-share-text   the message to share (defaults to the page's og:title)
//   data-share-label  the visible label before the buttons (defaults to "Share")
//   data-share-team   a team code: the link opens the predictions page on that team
// The link is the page's canonical address plus its current query, so a team or filter
// picked on the page travels with it. Links are worked out when clicked.
//
// window.warRoomConfetti(x, y) throws a small burst of confetti from a point. It runs on
// share clicks, on [data-confetti] elements and when a team is picked, and never when
// the reader prefers reduced motion.
(function () {
  "use strict";

  var ICONS = {
    wa: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2c0 1.3.9 2.5 1 2.7.1.2 1.8 2.8 4.4 3.9 1.6.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.6-.3Z"/></svg>',
    x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17.8 2.5h3.2l-7 8 8.2 11h-6.4l-5-6.6-5.8 6.6H1.8l7.5-8.6L1.4 2.5H8l4.6 6.1 5.2-6.1Zm-1.1 17h1.8L7.4 4.3H5.5l11.2 15.2Z"/></svg>',
    fb: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 8.5V6.8c0-.8.2-1.3 1.4-1.3H17V2.3c-.3 0-1.3-.1-2.4-.1-2.4 0-4 1.5-4 4.1v2.2H8v3.5h2.6V22H14v-10h2.7l.4-3.5H14Z"/></svg>',
    rd: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 12.1a2.2 2.2 0 0 0-3.7-1.6 10.8 10.8 0 0 0-5.8-1.8l1-4.6 3.2.7a1.6 1.6 0 1 0 .2-1l-3.6-.8a.5.5 0 0 0-.6.4l-1.1 5.3a10.8 10.8 0 0 0-5.9 1.8 2.2 2.2 0 1 0-2.4 3.6 4.4 4.4 0 0 0 0 .7c0 3.4 3.9 6.1 8.8 6.1s8.8-2.7 8.8-6.1a4.4 4.4 0 0 0 0-.7 2.2 2.2 0 0 0 1.1-2ZM7.3 13.6a1.6 1.6 0 1 1 1.6 1.6 1.6 1.6 0 0 1-1.6-1.6Zm8.8 4.2a5.8 5.8 0 0 1-4.1 1.3 5.8 5.8 0 0 1-4.1-1.3.4.4 0 0 1 .6-.6 5 5 0 0 0 3.5 1 5 5 0 0 0 3.5-1 .4.4 0 1 1 .6.6Zm-.3-2.6a1.6 1.6 0 1 1 1.6-1.6 1.6 1.6 0 0 1-1.6 1.6Z"/></svg>'
  };
  var NETWORKS = [
    { key: "wa", name: "WhatsApp" },
    { key: "x", name: "X" },
    { key: "fb", name: "Facebook" },
    { key: "rd", name: "Reddit" }
  ];
  var PREDICTIONS = "https://kshitijv97.github.io/ipl-auction-war-room/ipl-2027-auction-predictions/";

  function meta(selector, attr) {
    var el = document.querySelector(selector);
    return el ? el.getAttribute(attr) : "";
  }

  function pageURL(slot) {
    var team = slot.getAttribute("data-share-team");
    if (team) return PREDICTIONS + "?team=" + encodeURIComponent(team) + "#players";
    var base = meta('link[rel="canonical"]', "href") || location.href.split(/[?#]/)[0];
    return base + location.search;
  }

  function shareText(slot) {
    return slot.getAttribute("data-share-text") ||
      meta('meta[property="og:title"]', "content") || document.title;
  }

  function href(key, url, text) {
    var u = encodeURIComponent(url), t = encodeURIComponent(text);
    if (key === "wa") return "https://wa.me/?text=" + encodeURIComponent(text + " " + url);
    if (key === "x") return "https://x.com/intent/post?text=" + t + "&url=" + u;
    if (key === "fb") return "https://www.facebook.com/sharer/sharer.php?u=" + u;
    return "https://www.reddit.com/submit?url=" + u + "&title=" + t;
  }

  function build(slot) {
    if (slot.childElementCount) return;
    slot.classList.add("share");
    var label = document.createElement("span");
    label.className = "share-label";
    label.textContent = slot.getAttribute("data-share-label") || "Share";
    slot.appendChild(label);
    NETWORKS.forEach(function (n) {
      var a = document.createElement("a");
      a.className = "share-btn share-" + n.key;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.innerHTML = ICONS[n.key] + "<span>" + n.name + "</span>";
      a.setAttribute("aria-label", "Share on " + n.name + " (opens in a new tab)");
      var refresh = function () { a.href = href(n.key, pageURL(slot), shareText(slot)); };
      refresh();
      ["pointerdown", "focus", "click"].forEach(function (ev) { a.addEventListener(ev, refresh); });
      a.addEventListener("click", function (e) {
        burst(e.clientX || a.getBoundingClientRect().left + a.offsetWidth / 2,
              e.clientY || a.getBoundingClientRect().top);
        if (window.goatcounter && window.goatcounter.count) {
          window.goatcounter.count({ path: "share-" + n.key, title: shareText(slot), event: true });
        }
      });
      slot.appendChild(a);
    });
  }

  // Confetti: a canvas laid over the page for about a second and a half.
  var COLOURS = ["#f5b82e", "#ffd166", "#6c5ce7", "#b0246a", "#1c2a86", "#f1f0f8"];
  var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");

  function burst(x, y, count) {
    if (calm && calm.matches) return;
    var canvas = document.createElement("canvas");
    canvas.className = "confetti-layer";
    var dpr = window.devicePixelRatio || 1;
    canvas.width = innerWidth * dpr;
    canvas.height = innerHeight * dpr;
    document.body.appendChild(canvas);
    var ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    var bits = [];
    for (var i = 0; i < (count || 46); i++) {
      var angle = -Math.PI / 2 + (Math.random() - 0.5) * Math.PI * 0.9;
      var speed = 4 + Math.random() * 6;
      bits.push({
        x: x, y: y,
        vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed,
        w: 5 + Math.random() * 5, h: 3 + Math.random() * 4,
        r: Math.random() * Math.PI, vr: (Math.random() - 0.5) * 0.35,
        c: COLOURS[i % COLOURS.length]
      });
    }
    var start = performance.now(), LIFE = 1500;
    function frame(now) {
      var t = now - start;
      ctx.clearRect(0, 0, innerWidth, innerHeight);
      ctx.globalAlpha = Math.max(0, 1 - t / LIFE);
      bits.forEach(function (b) {
        b.vy += 0.22; b.vx *= 0.985; b.x += b.vx; b.y += b.vy; b.r += b.vr;
        ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(b.r);
        ctx.fillStyle = b.c; ctx.fillRect(-b.w / 2, -b.h / 2, b.w, b.h * Math.abs(Math.cos(b.r * 2)) + 1);
        ctx.restore();
      });
      if (t < LIFE) requestAnimationFrame(frame); else canvas.remove();
    }
    requestAnimationFrame(frame);
    // Background tabs pause animation frames: make sure the layer still goes.
    setTimeout(function () { canvas.remove(); }, LIFE + 400);
  }
  window.warRoomConfetti = burst;

  function fromElement(el, e) {
    var r = el.getBoundingClientRect();
    burst(e && e.clientX ? e.clientX : r.left + r.width / 2, e && e.clientY ? e.clientY : r.top + r.height / 2);
  }

  function init() {
    document.querySelectorAll("[data-share]").forEach(build);
    // A team pick is worth a little celebration; "All teams" is not.
    document.addEventListener("click", function (e) {
      var el = e.target.closest && e.target.closest("[data-confetti], [data-pick], button[data-team]");
      if (!el || el.getAttribute("data-team") === "") return;
      fromElement(el, e);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
