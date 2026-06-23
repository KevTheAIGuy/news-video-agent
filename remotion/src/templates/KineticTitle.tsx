import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "../lib/anim";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

export type KineticTitleContent = { kicker?: string; title: string; subtitle?: string };
export const KINETIC_TITLE_DEFAULT: KineticTitleContent = { kicker: "", title: "Big idea, said simply", subtitle: "" };

export const KineticTitle: React.FC<TemplateProps<KineticTitleContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...KINETIC_TITLE_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = springIn(frame, fps, 4);
  const t = springIn(frame, fps, 14);
  const s = springIn(frame, fps, 26);
  return (
    <AbsoluteFill style={{ background: C.dark_bg }}>
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(circle at 50% 38%, ${rgba(C.accent, 0.22)}, transparent 55%)` }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "150px 60px 170px" }}>
        {c.kicker ? (
          <div style={{ ...base, fontSize: 32, fontWeight: 700, letterSpacing: 3, textTransform: "uppercase", color: "#fff", background: C.accent, padding: "12px 28px", borderRadius: 999, opacity: k, scale: String(k), marginBottom: 36 }}>{c.kicker}</div>
        ) : null}
        <div style={{ ...base, fontSize: 84, fontWeight: 800, textAlign: "center", lineHeight: 1.06, opacity: t, translate: `0 ${(1 - t) * 40}px` }}>{c.title}</div>
        {c.subtitle ? (
          <div style={{ ...base, fontSize: 42, color: C.mist, opacity: s * 0.85, textAlign: "center", marginTop: 28, translate: `0 ${(1 - s) * 24}px`, maxWidth: 900 }}>{c.subtitle}</div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
