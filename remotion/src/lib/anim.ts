import { spring, interpolate, Easing } from "remotion";

// Spring entrance value 0..1. The prompts ask for spring({ damping: 200 })
// entrances everywhere, so this is the default building block.
export const springIn = (
  frame: number,
  fps: number,
  delay = 0,
  damping = 200,
): number =>
  spring({ frame: frame - delay, fps, config: { damping }, durationInFrames: undefined });

// A snappier, slightly overshooting spring for cursors / pop-ins.
export const springPop = (frame: number, fps: number, delay = 0, damping = 15): number =>
  spring({ frame: frame - delay, fps, config: { damping, stiffness: 120, mass: 0.8 } });

// Eased fade in over `dur` frames starting at `delay`.
export const fadeIn = (frame: number, delay = 0, dur = 12): number =>
  interpolate(frame, [delay, delay + dur], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

// Fade out over `dur` frames ending at `end`.
export const fadeOut = (frame: number, end: number, dur = 10): number =>
  interpolate(frame, [end - dur, end], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

// Deterministic pseudo-random in [0,1) from an integer seed (no Math.random,
// so renders are reproducible across frames and processes).
export const rand = (seed: number): number => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
