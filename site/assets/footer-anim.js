(function () {
  var art = document.querySelector(".cta-art .fold-anim");
  if (!art) return;
  var band = art.closest(".cta-band");

  // Aim the fade of the footer grid at the art.
  function aim() {
    var b = band.getBoundingClientRect(), a = art.getBoundingClientRect();
    band.style.setProperty("--ax", a.left - b.left + a.width / 2 + "px");
    band.style.setProperty("--ay", a.top - b.top + a.height / 2 + "px");
  }
  aim();
  addEventListener("resize", aim);

  // Reduced motion, or no support: the finished building stays as drawn.
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!("IntersectionObserver" in window) || !art.firstElementChild.animate) return;

  var anims = [].map.call(art.querySelectorAll("polygon"), function (p) {
    var s = p.getAttribute("data-s").split(" ").map(Number);
    var a = p.animate(
      [
        { transform: "translate(" + s[0] + "px," + s[1] + "px) rotate(" + s[2] + "deg) scale(" + s[3] + ")", opacity: 0.55 },
        { transform: "none", opacity: 1 }
      ],
      { duration: s[5] * 1000, delay: s[4] * 1000, easing: "cubic-bezier(.2,.85,.3,1.04)", fill: "both" }
    );
    a.pause();
    return a;
  });

  // Play once, the first time the footer art scrolls into view.
  var io = new IntersectionObserver(function (entries) {
    if (!entries[0].isIntersecting) return;
    io.disconnect();
    anims.forEach(function (a) { a.play(); });
  }, { threshold: 0.45 });
  io.observe(art);
})();
