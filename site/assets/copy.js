(function () {
  var buttons = document.querySelectorAll("[data-copy]");
  for (var i = 0; i < buttons.length; i += 1) {
    buttons[i].addEventListener("click", function (event) {
      var button = event.currentTarget;
      var selector = button.getAttribute("data-copy");
      var source = selector ? document.querySelector(selector) : null;
      if (!source || !navigator.clipboard) {
        return;
      }
      navigator.clipboard.writeText(source.textContent.trim()).then(function () {
        var previous = button.textContent;
        button.textContent = "Copied";
        window.setTimeout(function () {
          button.textContent = previous;
        }, 1500);
      }).catch(function () {
        button.textContent = "Copy failed";
      });
    });
  }
})();
