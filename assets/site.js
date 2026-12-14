// Email address: stored reversed and split, so that it is not in the page text.
document.addEventListener("DOMContentLoaded", function () {
  var rev = function (s) { return s.split("").reverse().join(""); };
  document.querySelectorAll("[data-email]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var addr = rev("tcatnoc") + String.fromCharCode(64) + rev("moc.inormohsmatoy");
      var a = document.createElement("a");
      a.href = "mai" + "lto:" + addr;
      a.textContent = addr;
      btn.replaceWith(a);
    });
  });
  // Music page: an audio link opens a small player under its line
  document.querySelectorAll("a.aud").forEach(function (a) {
    a.addEventListener("click", function (e) {
      e.preventDefault();
      var li = a.closest("li");
      var old = li.querySelector("audio");
      if (old) {
        var same = old.getAttribute("src") === a.getAttribute("href");
        old.pause(); old.remove();
        if (same) return;
      }
      var au = document.createElement("audio");
      au.controls = true; au.autoplay = true; au.preload = "auto";
      au.setAttribute("src", a.getAttribute("href"));
      li.appendChild(au);
    });
  });
  // Math on puzzle pages
  if (window.renderMathInElement) {
    window.renderMathInElement(document.body, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$", right: "$", display: false }
      ],
      throwOnError: false
    });
  }
});
