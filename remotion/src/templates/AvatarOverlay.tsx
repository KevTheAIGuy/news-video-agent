import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "../lib/anim";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

export type Seg = { fromMs: number; toMs: number; step: string; title: string; badge?: string };
export type AvatarOverlayContent = { segments: Seg[] };

export const AVATAR_OVERLAY_DEFAULT: AvatarOverlayContent = { segments: [] };

// Renders ONLY motion graphics on a TRANSPARENT background (no avatar video, no
// captions — those come from make_final's base layer + captions.ass). Exported as an
// alpha video and composited over the talking head. Transparent whenever no segment
// is active, so it never darkens the avatar outside its overlay beats.
export const AvatarOverlay: React.FC<TemplateProps<AvatarOverlayContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const segments = (props.content?.segments ?? []) as Seg[];
  const C = brand.colors;
  const font = fontStack(brand);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tMs = (frame / fps) * 1000;

  const seg = segments.find((s) => tMs >= s.fromMs && tMs < s.toMs);
  if (!seg) return <AbsoluteFill />; // fully transparent between beats

  const enterFrame = Math.round((seg.fromMs / 1000) * fps);
  const enter = springIn(frame, fps, enterFrame);
  const outFrame = (seg.toMs / 1000) * fps;
  const fade = interpolate(frame, [outFrame - 8, outFrame], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const opacity = Math.min(enter, fade);
  const isNum = /^\d+$/.test(seg.step);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };

  // Lower-third placement: text sits over the chest, BELOW the face and ABOVE the caption
  // band — so it never blocks the presenter's face. No progress bar.
  return (
    <AbsoluteFill>
      {/* readability scrim, a soft dark band behind the lower-third text (clears the face) */}
      <AbsoluteFill style={{ opacity, backgroundImage: "linear-gradient(180deg, rgba(0,0,0,0) 48%, rgba(0,0,0,0.5) 60%, rgba(0,0,0,0.5) 70%, rgba(0,0,0,0) 82%)" }} />
      <div style={{ position: "absolute", left: 60, right: 60, bottom: 640, opacity, translate: `0 ${(1 - enter) * 26}px` }}>
        {isNum ? (
          <div style={{ ...base, fontSize: 150, fontWeight: 800, color: rgba(C.text, 0.14), lineHeight: 0.8, marginBottom: 4 }}>{seg.step}</div>
        ) : (
          <div style={{ ...base, fontSize: 34, fontWeight: 800, letterSpacing: 4, color: C.accent2, marginBottom: 14 }}>{seg.step}</div>
        )}
        <div style={{ ...base, fontSize: 64, fontWeight: 700, lineHeight: 1.05 }}>{seg.title}</div>
        {seg.badge ? (
          <div style={{ display: "inline-flex", alignItems: "center", marginTop: 22, padding: "12px 26px", borderRadius: 999, background: rgba(C.text, 0.12), border: `1px solid ${rgba(C.text, 0.25)}`, ...base, fontSize: 32, fontWeight: 600 }}>{seg.badge}</div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
