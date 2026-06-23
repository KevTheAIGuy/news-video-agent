import React from "react";

type IconProps = { size?: number; color?: string; style?: React.CSSProperties };

// ---- Filled glyphs ----
export const Star: React.FC<IconProps> = ({ size = 40, color = "#f59e0b", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path
      fill={color}
      d="M12 17.27L18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z"
    />
  </svg>
);

export const ThumbsUp: React.FC<IconProps> = ({ size = 40, color = "#f59e0b", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path
      fill={color}
      d="M2 21h4V9H2v12zm21-11a2 2 0 00-2-2h-6.31l.95-4.57.03-.32a1.5 1.5 0 00-.44-1.06L14.17 1 7.59 7.59A2 2 0 007 9v10a2 2 0 002 2h9a2 2 0 001.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-1z"
    />
  </svg>
);

export const Pin: React.FC<IconProps> = ({ size = 40, color = "#f59e0b", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path
      fill={color}
      d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 110-5 2.5 2.5 0 010 5z"
    />
  </svg>
);

export const People: React.FC<IconProps> = ({ size = 40, color = "#f59e0b", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path
      fill={color}
      d="M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5s-3 1.34-3 3 1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z"
    />
  </svg>
);

export const Quote: React.FC<IconProps> = ({ size = 200, color = "#f59e0b", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path
      fill={color}
      d="M9.13 8.32C7.6 9 6.5 10.2 6.5 12c.34-.1.69-.15 1-.15 1.38 0 2.5 1.12 2.5 2.5S8.88 16.85 7.5 16.85 5 15.73 5 14.35V13c0-3.04 1.6-5.3 4.13-6.32l.5 1.64zm8 0C15.6 9 14.5 10.2 14.5 12c.34-.1.69-.15 1-.15 1.38 0 2.5 1.12 2.5 2.5s-1.12 2.5-2.5 2.5-2.5-1.12-2.5-2.5V13c0-3.04 1.6-5.3 4.13-6.32l.5 1.64z"
    />
  </svg>
);

export const ArrowUp: React.FC<IconProps> = ({ size = 40, color = "#22c55e", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path fill={color} d="M12 4l8 10h-5v6h-6v-6H4z" />
  </svg>
);

// Google's four-color "G"
export const GoogleG: React.FC<{ size?: number; style?: React.CSSProperties }> = ({
  size = 36,
  style,
}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path
      fill="#4285F4"
      d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.51h6.47c-.28 1.48-1.12 2.73-2.39 3.58v2.97h3.86c2.26-2.09 3.55-5.17 3.55-8.79z"
    />
    <path
      fill="#34A853"
      d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-2.97c-1.07.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z"
    />
    <path
      fill="#FBBC05"
      d="M5.27 14.32c-.24-.72-.38-1.49-.38-2.32s.14-1.6.38-2.32V6.59H1.29C.47 8.23 0 10.06 0 12s.47 3.77 1.29 5.41l3.98-3.09z"
    />
    <path
      fill="#EA4335"
      d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.59l3.98 3.09C6.22 6.86 8.87 4.75 12 4.75z"
    />
  </svg>
);

// ---- Outline glyphs (stroke) for the explainer tool nodes ----
const Outline: React.FC<IconProps & { d: string; vb?: string }> = ({
  size = 56,
  color = "#fff",
  style,
  d,
  vb = "0 0 24 24",
}) => (
  <svg width={size} height={size} viewBox={vb} style={style} fill="none">
    <path d={d} stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export const Search: React.FC<IconProps> = (p) => (
  <Outline {...p} d="M21 21l-4.35-4.35M11 19a8 8 0 100-16 8 8 0 000 16z" />
);
export const Code: React.FC<IconProps> = (p) => (
  <Outline {...p} d="M8 6l-6 6 6 6M16 6l6 6-6 6" />
);
export const Database: React.FC<IconProps> = (p) => (
  <Outline
    {...p}
    d="M12 2C7 2 4 3.5 4 5.5S7 9 12 9s8-1.5 8-3.5S17 2 12 2zM4 5.5v13C4 20.5 7 22 12 22s8-1.5 8-3.5v-13M4 12c0 2 3 3.5 8 3.5s8-1.5 8-3.5"
  />
);
export const Browser: React.FC<IconProps> = (p) => (
  <Outline
    {...p}
    d="M3 5h18v14H3zM3 9h18M7 7h.01M10 7h.01"
  />
);
export const Sparkle: React.FC<IconProps> = (p) => (
  <Outline {...p} d="M12 3v6m0 6v6m-9-9h6m6 0h6M5.6 5.6l4.2 4.2m4.4 4.4l4.2 4.2m0-12.8l-4.2 4.2m-4.4 4.4l-4.2 4.2" />
);
export const Check: React.FC<IconProps> = (p) => <Outline {...p} d="M20 6L9 17l-5-5" />;
export const Bolt: React.FC<IconProps> = ({ size = 40, color = "#22c55e", style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={style}>
    <path fill={color} d="M13 2L3 14h7v8l10-12h-7z" />
  </svg>
);
