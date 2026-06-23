import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn, springPop } from "../lib/anim";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

// "No time to post" — task chips fly in and pile up around a busy owner; a POST TODAY
// reminder surfaces, gets a LATER stamp (key beat ~3.9s) and is buried. All content
// kept above y~1290 so the PiP + caption band stay clear.
export type TaskOverloadContent = {
  headlineTop?: string;   // accented
  headlineMid?: string;   // plain (between)
  headlineEnd?: string;   // accented
  chips?: string[];
  reminderKicker?: string;
  reminderTitle?: string;
  stamp?: string;
  stampAt?: number;       // seconds — when LATER slams (drives SFX)
};

export const TASK_OVERLOAD_DEFAULT: TaskOverloadContent = {
  headlineTop: "NO TIME",
  headlineMid: "TO",
  headlineEnd: "POST",
  chips: ["INVOICES", "CUSTOMERS", "STAFF", "EMAILS", "ORDERS", "CALLS"],
  reminderKicker: "REMINDER",
  reminderTitle: "POST TODAY",
  stamp: "LATER",
  stampAt: 3.9,
};

export const TaskOverload: React.FC<TemplateProps<TaskOverloadContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...TASK_OVERLOAD_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const S = (sec: number) => Math.round(sec * fps);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };

  const head = springIn(frame, fps, S(0));
  const owner = springIn(frame, fps, S(0.45));
  const clock = springPop(frame, fps, S(0.55));
  const card = springPop(frame, fps, S(2.7));
  const stampT = springPop(frame, fps, S(c.stampAt ?? 3.9));
  const buried = interpolate(frame, [S(c.stampAt ?? 3.9), S((c.stampAt ?? 3.9) + 0.5)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // clock hands sweep (time pressure)
  const sweep = interpolate(frame, [S(0.9), S(5.6)], [0, 1080], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const chipPos = [
    { x: 80, y: 528, side: -1 }, { x: 70, y: 556, side: 1 },
    { x: 116, y: 700, side: -1 }, { x: 96, y: 724, side: 1 },
    { x: 128, y: 884, side: -1 }, { x: 92, y: 904, side: 1 },
  ];

  return (
    <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 36%, ${rgba(C.accent, 0.1)} 0%, ${rgba(C.dark_bg, 0)} 60%), ${C.dark_bg}` }}>
      {/* headline */}
      <div style={{ position: "absolute", top: 168, left: 0, width: 1080, textAlign: "center", opacity: head, transform: `translateY(${(1 - head) * -34}px)` }}>
        <div style={{ ...base, fontSize: 116, fontWeight: 900, letterSpacing: -1, lineHeight: 0.98 }}>
          <span style={{ color: C.accent }}>{c.headlineTop}</span> {c.headlineMid}
        </div>
        <div style={{ ...base, fontSize: 116, fontWeight: 900, letterSpacing: -1, lineHeight: 0.98, color: C.accent }}>{c.headlineEnd}</div>
        <div style={{ width: 320, height: 6, borderRadius: 6, margin: "22px auto 0", background: `linear-gradient(90deg, ${C.accent}, ${C.accent2})` }} />
      </div>

      {/* clock */}
      <div style={{ position: "absolute", right: 96, top: 470, width: 150, height: 150, borderRadius: "50%", background: "radial-gradient(circle at 38% 32%, #242a34, #14161A)", border: "8px solid #3a4352", boxShadow: "0 16px 40px rgba(0,0,0,0.5)", opacity: clock, transform: `scale(${clock})` }}>
        <div style={{ position: "absolute", left: "50%", top: "50%", width: 6, height: 52, marginLeft: -3, marginTop: -52, background: C.mist, borderRadius: 4, transformOrigin: "50% 100%", transform: `rotate(${sweep}deg)` }} />
        <div style={{ position: "absolute", left: "50%", top: "50%", width: 8, height: 38, marginLeft: -4, marginTop: -38, background: "#9aa6ba", borderRadius: 4, transformOrigin: "50% 100%", transform: `rotate(${sweep / 12}deg)` }} />
        <div style={{ position: "absolute", left: "50%", top: "50%", width: 16, height: 16, marginLeft: -8, marginTop: -8, borderRadius: "50%", background: C.accent }} />
      </div>

      {/* owner figure */}
      <div style={{ position: "absolute", left: "50%", top: 1010, transform: `translateX(-50%) translateY(${(1 - owner) * 50}px)`, opacity: owner, width: 300, height: 260 }}>
        <div style={{ position: "absolute", left: "50%", top: 0, transform: "translateX(-50%)", width: 116, height: 116, borderRadius: "50%", background: "linear-gradient(160deg,#cfd9e8,#aeb9cb)", boxShadow: "0 8px 22px rgba(0,0,0,0.4)" }} />
        <div style={{ position: "absolute", left: "50%", top: 102, transform: "translateX(-50%)", width: 236, height: 150, borderRadius: "118px 118px 24px 24px", background: `linear-gradient(165deg, ${C.accent2} 0%, ${C.accent} 60%, #274a7c 100%)`, boxShadow: "0 14px 34px rgba(0,0,0,0.45)" }} />
        <div style={{ position: "absolute", left: "50%", bottom: 0, transform: "translateX(-50%)", width: 200, height: 110, borderRadius: "12px 12px 4px 4px", background: "linear-gradient(160deg,#202733,#11151d)", border: "5px solid #2b323d" }} />
        <div style={{ position: "absolute", left: "50%", bottom: -8, transform: "translateX(-50%)", width: 236, height: 18, borderRadius: 8, background: "linear-gradient(180deg,#3a4352,#222832)" }} />
      </div>

      {/* task chips */}
      {(c.chips ?? []).map((label, i) => {
        const p = chipPos[i % chipPos.length];
        const t = springPop(frame, fps, S(1.0 + i * 0.22));
        const offX = (1 - t) * 640 * p.side;
        return (
          <div key={i} style={{
            position: "absolute", top: p.y, [p.side < 0 ? "left" : "right"]: p.x,
            display: "flex", alignItems: "center", gap: 16, padding: "18px 30px 18px 22px", borderRadius: 60,
            background: "linear-gradient(150deg,#2b303a 0%,#20242c 100%)", border: "1.5px solid rgba(212,222,236,0.14)",
            boxShadow: "0 18px 44px rgba(0,0,0,0.5)", color: C.mist, fontSize: 36, fontWeight: 800, letterSpacing: 1, whiteSpace: "nowrap", fontFamily: font,
            opacity: Math.min(1, t * 1.2), transform: `translateX(${offX}px) rotate(${(1 - t) * 8 * p.side}deg)`,
          } as React.CSSProperties}>
            <span style={{ flex: "0 0 auto", width: 48, height: 48, borderRadius: 14, background: `linear-gradient(150deg, ${C.accent}, #2f5790)`, boxShadow: "inset 0 1px 0 rgba(255,255,255,0.35)" }} />
            {label}
          </div>
        );
      })}

      {/* POST TODAY reminder card (surfaces, then buried) */}
      <div style={{
        position: "absolute", left: "50%", top: 612, width: 520, padding: "28px 32px", borderRadius: 32,
        background: `linear-gradient(150deg, ${C.accent} 0%, ${C.accent2} 100%)`, boxShadow: `0 26px 70px ${rgba(C.accent, 0.45)}`,
        opacity: card * (1 - buried * 0.74), filter: `grayscale(${buried * 0.9}) brightness(${1 - buried * 0.45})`,
        transform: `translateX(-50%) translateY(${(1 - card) * 80 + buried * 210}px) scale(${(0.92 + card * 0.08) * (1 - buried * 0.12)})`,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
          <div style={{ flex: "0 0 auto", width: 70, height: 70, borderRadius: 20, background: "rgba(255,255,255,0.16)", border: "1.5px solid rgba(255,255,255,0.4)", position: "relative" }}>
            <div style={{ position: "absolute", left: 14, top: 22, width: 42, height: 30, border: "3px solid #fff", borderRadius: 5 }} />
            <div style={{ position: "absolute", left: 14, top: 18, width: 42, height: 8, background: "#fff", borderRadius: 2 }} />
          </div>
          <div>
            <div style={{ fontSize: 24, fontWeight: 700, letterSpacing: 3, color: "rgba(234,241,251,0.85)", fontFamily: font }}>{c.reminderKicker}</div>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#fff", fontFamily: font, marginTop: 4 }}>{c.reminderTitle}</div>
          </div>
        </div>
      </div>

      {/* LATER stamp */}
      <div style={{
        position: "absolute", left: "50%", top: 648, padding: "12px 32px", border: `6px solid ${buried > 0.4 ? "#64748B" : C.mist}`, borderRadius: 16,
        color: buried > 0.4 ? "#64748B" : C.mist, fontSize: 60, fontWeight: 900, letterSpacing: 6, fontFamily: font,
        opacity: stampT, transform: `translate(-50%, ${buried * 28}px) rotate(-14deg) scale(${interpolate(stampT, [0, 1], [2.4, 1])})`,
      }}>{c.stamp}</div>
    </AbsoluteFill>
  );
};
