(function () {
  var art = document.querySelector(".cta-art .fold-anim");
  if (!art) return;
  // Phone layout hides the drawing. Skip the assemble animation when it is not shown.
  if (getComputedStyle(art.closest(".cta-art")).display === "none") return;
  var band = art.closest(".cta-band");

  // Aim the fade of the footer grid at the art.
  function aim() {
    var b = band.getBoundingClientRect(), a = art.getBoundingClientRect();
    band.style.setProperty("--ax", a.left - b.left + a.width / 2 + "px");
    band.style.setProperty("--ay", a.top - b.top + a.height / 2 + "px");
  }
  aim();
  addEventListener("resize", aim);

  // Reduced motion, or no support: the finished drawing stays as drawn.
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!("IntersectionObserver" in window) || !art.firstElementChild.animate) return;

  var polys = [].map.call(art.querySelectorAll("polygon"), function (p) { return p; });
  var played = false;
  var armed = null;
  var io = null;

  // True when any part of the footer band is on screen.
  function bandOnScreen() {
    var r = band.getBoundingClientRect();
    return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
  }

  // The timings stored on each plane were written for a 2.5 second run. Stretch them to about 8.5 seconds
  // so the building settles in calmly. It was 4 seconds before Dec 16, 2026.
  var TIME_SCALE = 8.5 / 2.5;

  function build(delay) {
    return polys.map(function (p) {
      var s = p.getAttribute("data-s").split(" ").map(Number);
      var a = p.animate(
        [
          { transform: "translate(" + s[0] + "px," + s[1] + "px) rotate(" + s[2] + "deg) scale(" + s[3] + ")", opacity: 0.55 },
          { transform: "none", opacity: 1 }
        ],
        { duration: s[5] * 1000 * TIME_SCALE, delay: s[4] * 1000 * TIME_SCALE + delay, easing: "cubic-bezier(.25,.7,.25,1)", fill: "both" }
      );
      a.pause();
      return a;
    });
  }

  function play() {
    if (played) return;
    played = true;
    if (io) io.disconnect();
    if (!armed) return; // Nothing armed means the finished drawing is already showing.
    armed.forEach(function (a) { a.play(); });
  }

  // If the footer band is already on screen when the script runs, show the finished drawing.
  // Starting the scatter now would make a drawing that is already visible jump apart.
  if (bandOnScreen()) { played = true; return; }

  // Otherwise arm the scattered start frame now, while the art is still below the fold,
  // so the first thing the visitor sees is the scattered planes flying in.
  armed = build(0);

  io = new IntersectionObserver(function (entries) {
    if (entries.some(function (e) { return e.isIntersecting; })) play();
  }, { rootMargin: "0px 0px 15% 0px", threshold: 0 });
  io.observe(band);
})();
