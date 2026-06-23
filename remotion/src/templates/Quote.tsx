import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "../lib/anim";
import { Quote as QuoteIcon } from "../lib/icons";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

export type QuoteContent = { text: string; attribution?: string };
export const QUOTE_DEFAULT: QuoteContent = { text: "This changed how we work, full stop.", attribution: "A happy customer" };

export const Quote: React.FC<TemplateProps<QuoteContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...QUOTE_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const q = springIn(frame, fps, 4);
  const t = springIn(frame, fps, 16);
  const a = springIn(frame, fps, 34);
  return (
    <AbsoluteFill style={{ background: C.dark_bg }}>
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(circle at 50% 30%, ${rgba(C.accent, 0.2)}, transparent 55%)` }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "150px 80px 170px" }}>
        <div style={{ opacity: q, scale: String(q), marginBottom: 10 }}>
          <QuoteIcon size={140} color={C.accent} />
        </div>
        <div style={{ ...base, fontSize: 60, fontWeight: 700, textAlign: "center", lineHeight: 1.25, opacity: t, translate: `0 ${(1 - t) * 30}px`, maxWidth: 920 }}>{c.text}</div>
        {c.attribution ? (
          <div style={{ ...base, fontSize: 38, color: C.mist, opacity: a * 0.85, marginTop: 36 }}>— {c.attribution}</div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
