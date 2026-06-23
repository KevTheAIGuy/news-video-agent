import React from "react";
import {
  AbsoluteFill,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { springIn, springPop } from "../lib/anim";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

export type CursorDemoContent = {
  title?: string;
  fieldLabel?: string;
  typedText: string;
  buttonLabel?: string;
  screenshots?: string[]; // staticFile names, revealed after the click
  headlines?: string[]; // one short headline per screenshot
};

export const CURSOR_DEMO_DEFAULT: CursorDemoContent = {
  title: "Create it in seconds",
  fieldLabel: "Type here",
  typedText: "Fix onboarding bug",
  buttonLabel: "Create",
  screenshots: [],
  headlines: [],
};

const Cursor: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <>
    <div style={{ position: "absolute", left: x, top: y, width: 18, height: 18, marginLeft: -9, marginTop: -9, borderRadius: "50%", background: "rgba(255,255,255,0.35)" }} />
    <div style={{ position: "absolute", left: x, top: y, width: 14, height: 14, marginLeft: -7, marginTop: -7, borderRadius: "50%", background: "#fff", boxShadow: "0 2px 6px rgba(0,0,0,0.5)" }} />
  </>
);

export const CursorDemo: React.FC<TemplateProps<CursorDemoContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...CURSOR_DEMO_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const N = durationInFrames;
  const shots = c.screenshots ?? [];

  // Two phases: interactive demo, then screenshot reveal.
  const demoEnd = shots.length ? Math.min(Math.max(Math.round(N * 0.52), 90), 160) : N;
  const base: React.CSSProperties = { fontFamily: font, color: C.text };

  // cursor path
  const inputClick = { x: 250, y: 792 };
  const btnClick = { x: 540, y: 968 };
  const start = { x: 920, y: 1180 };
  const m1 = Math.min(1.05, springPop(frame, fps, 6));
  const m2 = Math.min(1.05, springPop(frame, fps, Math.round(demoEnd * 0.62)));
  const cursorOn = frame < demoEnd - 4;
  const cx = start.x + (inputClick.x - start.x) * m1 + (btnClick.x - inputClick.x) * m2;
  const cy = start.y + (inputClick.y - start.y) * m1 + (btnClick.y - inputClick.y) * m2;
  const lf = Math.max(0, frame - 3);
  const m1t = Math.min(1.05, springPop(lf, fps, 6));
  const m2t = Math.min(1.05, springPop(lf, fps, Math.round(demoEnd * 0.62)));
  const tx = start.x + (inputClick.x - start.x) * m1t + (btnClick.x - inputClick.x) * m2t;
  const ty = start.y + (inputClick.y - start.y) * m1t + (btnClick.y - inputClick.y) * m2t;

  const typeStart = 40;
  const typeEnd = Math.max(typeStart + 18, demoEnd - 36);
  const chars = Math.round(interpolate(frame, [typeStart, typeEnd], [0, c.typedText.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const shown = c.typedText.slice(0, chars);
  const clickAt = demoEnd - 26;
  const btnPress = frame >= clickAt && frame <= clickAt + 8 ? 0.96 : 1;
  const ripple = interpolate(frame, [clickAt, clickAt + 22], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const demoOpacity = shots.length ? interpolate(frame, [demoEnd - 12, demoEnd + 4], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;

  const each = shots.length ? (N - demoEnd) / shots.length : 0;

  return (
    <AbsoluteFill style={{ background: C.dark_bg }}>
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(circle at 50% 32%, ${rgba(C.accent, 0.22)}, transparent 55%)` }} />

      {/* Phase A: interactive demo */}
      <AbsoluteFill style={{ opacity: demoOpacity }}>
        <AbsoluteFill style={{ paddingTop: 210, alignItems: "center" }}>
          <div style={{ ...base, fontSize: 56, fontWeight: 800, textAlign: "center", maxWidth: 940 }}>{c.title}</div>
        </AbsoluteFill>
        <div style={{ position: "absolute", left: 60, top: 560, width: 960, boxSizing: "border-box", padding: 40, borderRadius: 28, background: rgba(C.text, 0.04), border: `1px solid ${rgba(C.text, 0.1)}` }}>
          <div style={{ ...base, fontSize: 30, color: C.mist, marginBottom: 20, opacity: 0.7 }}>{c.fieldLabel}</div>
          <div style={{ height: 88, borderRadius: 14, background: rgba(C.text, 0.06), border: `2px solid ${chars > 0 ? C.accent : rgba(C.text, 0.14)}`, display: "flex", alignItems: "center", padding: "0 28px" }}>
            <span style={{ ...base, fontSize: 38, color: shown ? C.text : rgba(C.text, 0.4) }}>
              {shown || c.fieldLabel}
              {chars > 0 && chars < c.typedText.length && frame % 16 < 8 ? "|" : ""}
            </span>
          </div>
          <div style={{ height: 80, borderRadius: 14, background: C.accent, display: "flex", alignItems: "center", justifyContent: "center", marginTop: 24, scale: String(btnPress) }}>
            <span style={{ ...base, fontSize: 38, fontWeight: 700 }}>{c.buttonLabel}</span>
          </div>
        </div>
        {ripple > 0 && ripple < 1 && (
          <div style={{ position: "absolute", left: btnClick.x, top: btnClick.y, width: 20, height: 20, marginLeft: -10, marginTop: -10, borderRadius: "50%", border: `3px solid ${C.accent}`, scale: String(1 + ripple * 5), opacity: 1 - ripple }} />
        )}
        {cursorOn && <Cursor x={tx} y={ty} />}
        {cursorOn && <Cursor x={cx} y={cy} />}
      </AbsoluteFill>

      {/* Phase B: real screenshots crossfade */}
      {shots.map((img, i) => {
        const sStart = demoEnd + i * each;
        const opacity = interpolate(
          frame,
          [sStart - 8, sStart + 8, sStart + each - 8, sStart + each + 8],
          [0, 1, 1, i === shots.length - 1 ? 1 : 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
        );
        if (opacity <= 0) return null;
        const sc = interpolate(springIn(frame, fps, sStart), [0, 1], [0.94, 1]);
        const headline = (c.headlines ?? [])[i];
        return (
          <AbsoluteFill key={img} style={{ justifyContent: "center", alignItems: "center", opacity }}>
            {headline ? (
              <div style={{ position: "absolute", top: 300, left: 60, right: 60, textAlign: "center", ...base, fontSize: 50, fontWeight: 700 }}>{headline}</div>
            ) : null}
            <Img src={staticFile(img)} style={{ width: 960, borderRadius: 16, boxShadow: "0 20px 60px rgba(0,0,0,0.6)", scale: String(sc) }} />
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};
