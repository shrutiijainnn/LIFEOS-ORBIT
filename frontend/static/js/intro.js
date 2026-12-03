(() => {
  const target = window.LIFEOS_LOGIN_URL || "/login";
  // Total intro duration. Change 5600 to make it shorter or longer.
  window.setTimeout(() => {
    const screen = document.getElementById("introScreen");
    if (screen) { screen.style.transition = "opacity 700ms ease"; screen.style.opacity = "0"; }
    window.setTimeout(() => { window.location.href = target; }, 720);
  }, 5600);
})();