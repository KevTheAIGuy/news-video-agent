import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn, springPop } from "../lib/anim";
import { Check } from "../lib/icons";
import { Brand, TemplateProps, SEMANTIC, fontStack, rgba, withBrand } from "../brand/brand";

// "I post for you. Every week." — a content calendar that auto-fills with scheduled
// post tiles (each flips to a green SCHEDULED check), then a summary pill snaps up
// (key beat ~3.94s). Panel ends by y~1290; summary sits above the caption band.
export type ContentCalendarContent = {
  headlineTop?: string;
  headlineEnd?: string; // accented
  calTitle?: string;
  calSub?: string;
  postCount?: number;
  summary?: string;
  summarySub?: string;
  summaryAt?: number; // seconds (drives SFX)
};

export const CONTENT_CALENDAR_DEFAULT: ContentCalendarContent = {
  headlineTop: "I POST FOR YOU.",
  headlineEnd: "EVERY WEEK.",
  calTitle: "Content Calendar",
  calSub: "This month",
  postCount: 12,
  summary: "12 POSTS SCHEDULED",
  summarySub: "Your week, handled.",
  summaryAt: 3.94,
};

const GREEN = SEMANTIC.green;
const POST_CELLS = [1, 3, 5, 8, 10, 12, 15, 17, 19, 22, 24, 26];
const DOW = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];

export const ContentCalendar: React.FC<TemplateProps<ContentCalendarContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...CONTENT_CALENDAR_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const S = (sec: number) => Math.round(sec * fps);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };

  const head = springIn(frame, fps, S(0));
  const panel = springIn(frame, fps, S(0.1));
  const summary = springPop(frame, fps, S(c.summaryAt ?? 3.94));

  const dropAt = (k: number) => 0.62 + k * 0.165; // staggered, accelerating-ish
  const cells = Array.from({ length: 28 }, (_, i) => i);

  return (
    <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 14%, #131A26 0%, ${C.dark_bg} 60%, #070A11 100%)` }}>
      {/* headline */}
      <div style={{ position: "absolute", top: 164, left: 0, width: 1080, textAlign: "center", opacity: head, transform: `translateY(${(1 - head) * 26}px)` }}>
        <div style={{ ...base, fontSize: 72, fontWeight: 800, letterSpacing: 2, lineHeight: 1.08 }}>{c.headlineTop}</div>
        <div style={{ ...base, fontSize: 72, fontWeight: 800, letterSpacing: 2, lineHeight: 1.08, color: C.accent2 }}>{c.headlineEnd}</div>
        <div style={{ width: 120, height: 6, borderRadius: 3, margin: "22px auto 0", background: `linear-gradient(90deg, ${C.accent}, ${C.accent2})` }} />
      </div>

      {/* calendar panel */}
      <div style={{
        position: "absolute", left: 70, top: 392, width: 940, height: 900, borderRadius: 36,
        background: "linear-gradient(180deg,#1A1E27 0%,#15181F 100%)", border: "1px solid #2A2F3A", overflow: "hidden",
        boxShadow: `0 50px 120px rgba(0,0,0,0.6)${interpolate(summary, [0, 1], [0, 1]) > 0.01 ? `, 0 0 60px ${rgba(C.accent, summary * 0.28)}` : ""}`,
        opacity: panel, transform: `translateY(${(1 - panel) * 46}px) scale(${0.94 + panel * 0.06})`, transformOrigin: "50% 30%",
      }}>
        {/* header bar */}
        <div style={{ position: "absolute", top: 0, left: 0, width: "100%", height: 110, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 40px", background: `linear-gradient(90deg, ${C.accent2} 0%, ${C.accent} 55%, #4A86CE 100%)` }}>
          <div>
            <div style={{ color: "#fff", fontSize: 42, fontWeight: 800, fontFamily: font }}>{c.calTitle}</div>
            <div style={{ color: "rgba(255,255,255,0.85)", fontSize: 24, fontWeight: 700, fontFamily: font }}>{c.calSub}</div>
          </div>
          <div style={{ display: "flex", gap: 14 }}>
            {[0, 1].map((i) => <div key={i} style={{ width: 50, height: 50, borderRadius: 14, background: "rgba(255,255,255,0.16)" }} />)}
          </div>
        </div>
        {/* weekday strip */}
        <div style={{ position: "absolute", top: 110, left: 0, width: "100%", height: 54, display: "grid", gridTemplateColumns: "repeat(7,1fr)", alignItems: "center", padding: "0 30px", borderBottom: "1px solid #232833" }}>
          {DOW.map((d) => <div key={d} style={{ textAlign: "center", color: "#64748B", fontSize: 22, fontWeight: 800, letterSpacing: 1, fontFamily: font }}>{d}</div>)}
        </div>
        {/* day grid */}
        <div style={{ position: "absolute", top: 178, left: 0, width: "100%", height: 700, display: "grid", gridTemplateColumns: "repeat(7,1fr)", gridTemplateRows: "repeat(4,1fr)", gap: 12, padding: "20px 30px 28px" }}>
          {cells.map((i) => {
            const k = POST_CELLS.indexOf(i);
            const has = k !== -1;
            const tile = has ? springPop(frame, fps, S(dropAt(k))) : 0;
            const check = has ? springPop(frame, fps, S(dropAt(k) + 0.18)) : 0;
            return (
              <div key={i} style={{ position: "relative", borderRadius: 16, background: "#1E222C", border: "1px solid #2A2F3A", overflow: "hidden" }}>
                <div style={{ position: "absolute", top: 7, left: 10, color: "#5A6678", fontSize: 19, fontWeight: 800, fontFamily: font, zIndex: 2 }}>{i + 1}</div>
                {has && (
                  <>
                    <div style={{ position: "absolute", left: 6, right: 6, top: 30, bottom: 6, borderRadius: 10, overflow: "hidden", background: k % 2 === 0 ? `linear-gradient(180deg, ${C.accent}, #274B73)` : "linear-gradient(180deg,#222838,#1A1F2B)", border: "1px solid #313A4D", opacity: tile, transform: `translateY(${(1 - tile) * -50}px) scale(${0.6 + tile * 0.4})` }}>
                      <div style={{ height: 18, background: `linear-gradient(90deg, ${C.accent}, ${C.accent2})` }} />
                    </div>
                    <div style={{ position: "absolute", right: 6, bottom: 6, zIndex: 5, display: "flex", alignItems: "center", gap: 4, background: GREEN, borderRadius: 9, padding: "3px 7px 3px 5px", opacity: check, transform: `scale(${0.4 + check * 0.6}) rotate(${(1 - check) * -12}deg)` }}>
                      <Check size={16} color="#062417" />
                    </div>
                  </>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* summary pill snaps over the calendar */}
      <div style={{
        position: "absolute", left: "50%", top: 1086, display: "flex", alignItems: "center", gap: 22,
        background: `linear-gradient(90deg, ${C.accent2} 0%, ${C.accent} 50%, #4A86CE 100%)`, borderRadius: 26, padding: "26px 48px", whiteSpace: "nowrap",
        boxShadow: `0 26px 70px ${rgba(C.accent, 0.55)}`,
        opacity: summary, transform: `translate(-50%, ${(1 - summary) * 60}px) scale(${0.9 + summary * 0.1})`, transformOrigin: "50% 100%",
      }}>
        <div style={{ width: 58, height: 58, borderRadius: 16, background: "rgba(255,255,255,0.18)", display: "flex", alignItems: "center", justifyContent: "center" }}><Check size={34} color="#fff" /></div>
        <div>
          <div style={{ color: "#fff", fontSize: 50, fontWeight: 800, letterSpacing: 1, lineHeight: 1, fontFamily: font }}>{c.summary}</div>
          <div style={{ color: "rgba(255,255,255,0.9)", fontSize: 26, fontWeight: 700, marginTop: 8, fontFamily: font }}>{c.summarySub}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
