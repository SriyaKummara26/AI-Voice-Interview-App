// avatar_animate.js
// Adds a talking class and a glow/wave effect while the assistant speaks.
// Exposes startTalkingAnimation() and stopTalkingAnimation() for the page.

function _safeGetAvatar() {
  // try a few ids / selectors so it works with different markup
  return (
    document.getElementById("avatarImg") ||
    document.querySelector(".avatar-img") ||
    document.querySelector(".avatar")
  );
}

function startTalkingAnimation() {
  const el = _safeGetAvatar();
  if (!el) return;
  el.classList.add("talking");
  // add glow dot
  if (!document.getElementById("avatar-glow")) {
    const glow = document.createElement("div");
    glow.id = "avatar-glow";
    glow.style.position = "absolute";
    glow.style.width = "18px";
    glow.style.height = "18px";
    glow.style.borderRadius = "50%";
    glow.style.right = "-8px";
    glow.style.top = "8px";
    glow.style.boxShadow = "0 0 12px rgba(118,75,162,0.9)";
    glow.style.background = "rgba(118,75,162,0.85)";
    glow.style.opacity = "0.95";
    el.parentElement.style.position = "relative";
    el.parentElement.appendChild(glow);
    // subtle wave animation
    glow.animate(
      [
        { transform: "scale(0.8)", opacity: 0.6 },
        { transform: "scale(1.2)", opacity: 1 },
        { transform: "scale(0.9)", opacity: 0.7 }
      ],
      { duration: 900, iterations: Infinity }
    );
  }
}

function stopTalkingAnimation() {
  const el = _safeGetAvatar();
  if (!el) return;
  el.classList.remove("talking");
  const glow = document.getElementById("avatar-glow");
  if (glow && glow.parentElement) {
    glow.parentElement.removeChild(glow);
  }
}

// Export for Streamlit injection
window.startTalkingAnimation = startTalkingAnimation;
window.stopTalkingAnimation = stopTalkingAnimation;
