// Shared color tokens. The dark palette is used by the explainer, product demo,
// and data dashboard; the light palette by the Google reviews testimonial.
export const dark = {
  bg: "#0a0a0a",
  text: "#ffffff",
  indigo: "#6366f1",
  green: "#22c55e",
  violet: "#8b5cf6",
  blue: "#3b82f6",
  amber: "#f59e0b",
  red: "#ef4444",
  muted: "#94a3b8",
  muted2: "#64748b",
  glass: "rgba(255,255,255,0.05)",
  glassBorder: "rgba(255,255,255,0.10)",
};

export const light = {
  bg: "#f8f9fa",
  warm: "#fff7ed",
  card: "#ffffff",
  text: "#1a1a1a",
  sub: "#64748b",
  gold: "#f59e0b",
  border: "#e2e8f0",
  track: "#f1f5f9",
  muted: "#94a3b8",
};

// Safe-zone insets shared by every composition (matches the prompts:
// >=150px top, >=170px bottom, >=60px sides on a 1080x1920 frame).
export const SAFE = { top: 150, bottom: 170, side: 60 } as const;
export const WIDTH = 1080;
export const HEIGHT = 1920;
