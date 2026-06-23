// Brand + content props shared by every Remotion template. The brand object is the
// project's brand.json verbatim (same keys brandlib.py fills), so colors/font stay
// consistent across the GSAP b-roll, the ffmpeg CTA card, and these Remotion scenes.

export type BrandColors = {
  accent: string;
  accent2: string;
  dark_bg: string;
  card: string;
  mist: string;
  text: string;
  ink: string;
};

export type Brand = {
  name?: string | null;
  colors: BrandColors;
  font?: string;
  cta?: { headline?: string; sub?: string };
};

export const DEFAULT_BRAND: Brand = {
  name: null,
  colors: {
    accent: "#3D7BC7",
    accent2: "#6EA9EC",
    dark_bg: "#0B0F17",
    card: "#24272E",
    mist: "#EAF1FB",
    text: "#FFFFFF",
    ink: "#14161A",
  },
  font: "Arial",
};

// Fixed semantic colors (match the GSAP scene contract) — not brand-tinted.
export const SEMANTIC = { green: "#36C28B", red: "#E0564B", gold: "#F5A623" };

// Arial is a real system font in the Chrome that Remotion drives, so no web-font
// fetch is needed; fall back through Arial/system if a brand names something missing.
export const fontStack = (b: Brand): string =>
  `${(b && b.font) || "Arial"}, Arial, "Segoe UI", system-ui, sans-serif`;

export const rgba = (hex: string, a: number): string => {
  const h = (hex || "#000000").replace("#", "");
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r},${g},${b},${a})`;
};

// Base props every template composition receives.
export type TemplateProps<C> = {
  brand: Brand;
  content: C;
  durationInFrames?: number;
  fps?: number;
};

export const withBrand = (brand?: Partial<Brand>): Brand => {
  const b = brand || {};
  return {
    name: b.name ?? null,
    font: b.font || "Arial",
    cta: b.cta || {},
    colors: { ...DEFAULT_BRAND.colors, ...(b.colors || {}) },
  };
};
