/* Thin state adapter for the bundled thinking-orbs renderer. */
import { M as frames, r as preset, p as paint } from "./thinking-orbs-engine.js";

const canvas = document.getElementById("orbCanvas");
let state = "breathing";
let frame = 0;
let isAnimating = false;

function draw() {
  if (!canvas) return;
  const pixels = Math.max(220, Math.round(canvas.getBoundingClientRect().width || 280));
  const deviceScale = Math.max(1, Math.min(3, window.devicePixelRatio || 1));
  const backingSize = Math.round(pixels * deviceScale);
  const scale = backingSize / pixels;
  if (canvas.width !== backingSize || canvas.height !== backingSize) {
    canvas.width = backingSize;
    canvas.height = backingSize;
  }
  const context = canvas.getContext("2d");
  const config = preset(state, 64);
  const motionMultiplier = state === "working" ? 3 : 1;
  context.setTransform(scale * pixels / 64, 0, 0, scale * pixels / 64, 0, 0);
  context.clearRect(0, 0, 64, 64);
  paint(context, frames[config.mode](64, performance.now() / 1000 * config.speed * motionMultiplier, config.opts), true);
  document.getElementById("orbFallback")?.classList.add("rendered");
}

function animate() {
  frame = 0;
  if (state === "shaping") {
    isAnimating = false;
    return;
  }
  draw();
  frame = requestAnimationFrame(animate);
}

function startAnimation() {
  if (isAnimating) return;
  isAnimating = true;
  draw();
  frame = requestAnimationFrame(animate);
}

function stopAnimation() {
  if (frame) cancelAnimationFrame(frame);
  frame = 0;
  isAnimating = false;
  draw();
}

const labels = {
  breathing: "JARVIS is ready",
  working: "JARVIS is online",
  listening: "JARVIS is listening",
  searching: "JARVIS is thinking",
  composing: "JARVIS is responding",
  connecting: "JARVIS is connecting",
  shaping: "JARVIS service needs attention",
};

window.JarvisThinkingOrb = {
  setState(mode) {
    state = mode;
    canvas?.classList.toggle("is-static", mode === "shaping");
    canvas?.setAttribute("aria-label", labels[mode] || labels.breathing);
    if (mode === "shaping") stopAnimation();
    else {
      draw();
      startAnimation();
    }
  },
  resize: draw,
};

startAnimation();
if (canvas && "ResizeObserver" in window) {
  new ResizeObserver(draw).observe(canvas);
} else {
  addEventListener("resize", draw);
}

if (window.jarvisPendingOrbMode) {
  window.JarvisThinkingOrb.setState(window.jarvisPendingOrbMode);
}
