import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "../lib/anim";
import { CountUp } from "../lib/CountUp";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

export type BigStatContent = { value: number; prefix?: string; suffix?: string; decimals?: number; label: string; sub?: string };
export const BIG_STAT_DEFAULT: BigStatContent = { value: 92, prefix: "", suffix: "%", decimals: 0, label: "of customers come back", sub: "" };

export const BigStat: React.FC<TemplateProps<BigStatContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...BIG_STAT_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ring = springIn(frame, fps, 4);
  const lab = springIn(frame, fps, 30);
  return (
    <AbsoluteFill style={{ background: C.dark_bg }}>
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(circle at 50% 42%, ${rgba(C.accent, 0.22)}, transparent 55%)` }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "150px 60px 170px" }}>
        <div style={{ ...base, fontSize: 230, fontWeight: 800, lineHeight: 1, color: C.accent, scale: String(0.7 + ring * 0.3), fontVariantNumeric: "tabular-nums" }}>
          <CountUp to={c.value} delay={6} duration={42} decimals={c.decimals ?? 0} prefix={c.prefix ?? ""} suffix={c.suffix ?? ""} separator={(c.decimals ?? 0) === 0} />
        </div>
        <div style={{ ...base, fontSize: 52, fontWeight: 700, textAlign: "center", marginTop: 20, opacity: lab, translate: `0 ${(1 - lab) * 24}px`, maxWidth: 920 }}>{c.label}</div>
        {c.sub ? <div style={{ ...base, fontSize: 36, color: C.mist, opacity: lab * 0.8, textAlign: "center", marginTop: 14 }}>{c.sub}</div> : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
