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
