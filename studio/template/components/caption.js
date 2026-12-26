/* Reel kit: seekable (GSAP) helpers shared by every composition. Fully deterministic (no clock, no randomness). */
window.ReelKit = {
  /** Fades and lifts a caption in at `start`, out at `start + duration`. */
  caption(tl, selector, start, duration) {
    tl.fromTo(
      selector,
      { opacity: 0, y: 60 },
      { opacity: 1, y: 0, duration: 0.45, ease: "power3.out" },
      start,
    );
    tl.to(selector, { opacity: 0, duration: 0.2, ease: "power1.in" }, start + duration - 0.2);
  },
  /** Slides the accent bar of a scene in. */
  bar(tl, selector, start) {
    tl.fromTo(selector, { scaleX: 0, transformOrigin: "left center" }, { scaleX: 1, duration: 0.5 }, start);
  },
  /** End card: logo (when an image exists) and call to action. */
  endcard(tl, selector, start) {
    tl.fromTo(selector, { opacity: 0 }, { opacity: 1, duration: 0.4 }, start);
    tl.fromTo(
      selector + " .cta",
      { opacity: 0, y: 40 },
      { opacity: 1, y: 0, duration: 0.5, ease: "power2.out" },
      start + 0.2,
    );
  },
};
