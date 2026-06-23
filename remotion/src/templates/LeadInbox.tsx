import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn, springPop } from "../lib/anim";
import { Brand, TemplateProps, fontStack, rgba, withBrand } from "../brand/brand";

// "Done for you" — engagement pills pop, then New Lead DMs slide into an inbox and a
// counter ticks up (first lead key beat ~2.18s). Phone ends by y~1290.
export type LeadInboxContent = {
  headlineAccent?: string; // "DONE"
  headlineRest?: string;   // "FOR YOU"
  counterLabel?: [string, string];
  leads?: { initial: string; name: string; msg: string }[];
  pills?: string[];
  firstLeadAt?: number; // seconds, when counter hits 1 (drives SFX)
};

export const LEAD_INBOX_DEFAULT: LeadInboxContent = {
  headlineAccent: "DONE",
  headlineRest: "FOR YOU",
  counterLabel: ["NEW", "LEADS"],
  leads: [
    { initial: "S", name: "Sarah M.", msg: "Hi! Do you take new clients?" },
    { initial: "M", name: "Mike R.", msg: "Interested. Can you call me?" },
    { initial: "D", name: "Dana K.", msg: "Loved your post, DM me a quote" },
  ],
  pills: ["+24", "+9", "+1"],
  firstLeadAt: 2.18,
};

export const LeadInbox: React.FC<TemplateProps<LeadInboxContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...LEAD_INBOX_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const S = (sec: number) => Math.round(sec * fps);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };

  const head = springIn(frame, fps, S(0));
  const phone = springIn(frame, fps, S(0.12));
  const counterIn = springPop(frame, fps, S(0.6));

  const leads = c.leads ?? [];
  // card slide times + counter tick times (first tick = firstLeadAt)
  const t0 = c.firstLeadAt ?? 2.18;
  const slideAt = [t0 - 0.48, t0 + 0.67, t0 + 1.82];
  const tickAt = [t0, t0 + 1.15, t0 + 2.3];
  const count = tickAt.filter((t, i) => i < leads.length && frame >= S(t)).length;
  // pop the counter at the most recent tick
  const lastTick = Math.max(0, ...tickAt.slice(0, count).map((t) => S(t)));
  const tickPop = count > 0 ? springPop(frame, fps, lastTick) : 0;

  const PW = 600, PL = (1080 - PW) / 2, PTOP = 432;
  const pillPos = [{ left: 54, top: 548 }, { right: 54, top: 648 }, { left: 78, top: 772 }];

  return (
    <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 28%, #141C2B 0%, ${C.dark_bg} 60%, #070A11 100%)` }}>
      {/* soft glow behind phone */}
      <div style={{ position: "absolute", left: "50%", top: 820, transform: "translate(-50%,-50%)", width: 900, height: 900, borderRadius: "50%", background: `radial-gradient(circle, ${rgba(C.accent, 0.34)} 0%, ${rgba(C.accent, 0.12)} 40%, ${rgba(C.dark_bg, 0)} 70%)`, opacity: springIn(frame, fps, S(0.05)) }} />

      {/* headline */}
      <div style={{ position: "absolute", top: 156, left: 0, width: 1080, textAlign: "center", opacity: head, transform: `translateY(${(1 - head) * 24}px)` }}>
        <div style={{ ...base, fontSize: 96, fontWeight: 800, letterSpacing: 3 }}>
          <span style={{ color: C.accent }}>{c.headlineAccent}</span> {c.headlineRest}
        </div>
        <div style={{ width: 140, height: 7, borderRadius: 4, margin: "22px auto 0", background: `linear-gradient(90deg, ${C.accent}, ${C.accent2})` }} />
      </div>

      {/* NEW LEADS counter (top-right) */}
      <div style={{
        position: "absolute", top: 336, right: 78, display: "flex", alignItems: "center", gap: 18,
        background: C.card, border: `2px solid ${C.accent}`, borderRadius: 22, padding: "16px 26px",
        boxShadow: `0 16px ${44 + tickPop * 20}px ${rgba(C.accent, 0.35 + tickPop * 0.4)}`,
        opacity: counterIn, transform: `translateY(${(1 - counterIn) * -16}px) scale(${0.92 + counterIn * 0.08})`,
      }}>
        <div style={{ fontSize: 60, fontWeight: 800, color: C.accent2, lineHeight: 1, minWidth: 52, textAlign: "center", fontFamily: font, transform: `scale(${1 + tickPop * 0.18 - (count > 0 ? 0.18 : 0)})` }}>{count}</div>
        <div style={{ fontSize: 24, fontWeight: 700, color: C.mist, letterSpacing: 1, lineHeight: 1.15, fontFamily: font }}>
          {c.counterLabel?.[0]}<span style={{ display: "block", color: "#64748B", fontSize: 20 }}>{c.counterLabel?.[1]}</span>
        </div>
      </div>

      {/* engagement pills */}
      {(c.pills ?? []).map((p, i) => {
        const t = springPop(frame, fps, S(0.85 + i * 0.2));
        const fade = interpolate(frame, [S(2.6), S(3.2)], [1, 0.34], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <div key={i} style={{
            position: "absolute", top: pillPos[i].top, ...(pillPos[i].left ? { left: pillPos[i].left } : { right: pillPos[i].right }),
            display: "flex", alignItems: "center", gap: 14, background: C.card, border: "1px solid #313845", borderRadius: 999, padding: "14px 26px",
            boxShadow: "0 18px 44px rgba(0,0,0,0.5)", color: C.mist, fontSize: 30, fontWeight: 800, fontFamily: font,
            opacity: Math.min(1, t) * fade, transform: `translateY(${(1 - t) * 40}px) scale(${0.6 + t * 0.4})`,
          } as React.CSSProperties}>
            <span style={{ width: 30, height: 30, borderRadius: "50%", background: i === 0 ? rgba("#E0564B", 0.9) : C.accent2 }} />{p}
          </div>
        );
      })}

      {/* phone / inbox */}
      <div style={{
        position: "absolute", left: PL, top: PTOP, width: PW, height: 858, borderRadius: 60, background: "#1B1E25", border: "3px solid #2C313B",
        boxShadow: `0 50px 130px rgba(0,0,0,0.62), 0 0 0 10px #0F1218, 0 0 90px ${rgba(C.accent, 0.2)}`, padding: 16,
        opacity: phone, transform: `translateY(${(1 - phone) * 46}px) scale(${0.9 + phone * 0.1})`, transformOrigin: "50% 25%",
      }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 46, background: "#101319", overflow: "hidden" }}>
          {/* status + app header */}
          <div style={{ position: "absolute", top: 0, left: 0, width: "100%", height: 56, display: "flex", alignItems: "flex-end", justifyContent: "space-between", padding: "0 32px 8px", color: "#9AA6B6", fontSize: 22, fontWeight: 700, fontFamily: font }}>
            <div>9:41</div><div style={{ display: "flex", gap: 6 }}>{[0, 1, 2].map((i) => <span key={i} style={{ width: 9, height: 9, borderRadius: "50%", background: "#5A6678" }} />)}</div>
          </div>
          <div style={{ position: "absolute", top: 56, left: 0, width: "100%", padding: "18px 28px 14px", display: "flex", alignItems: "center", borderBottom: "1px solid #1C2230" }}>
            <div style={{ ...base, fontSize: 34, fontWeight: 800 }}>Inbox</div>
            <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 9, color: C.accent2, fontSize: 22, fontWeight: 700, fontFamily: font }}>
              <span style={{ width: 13, height: 13, borderRadius: "50%", background: C.accent, transform: `scale(${1 + 0.4 * Math.abs(Math.sin(frame / 7))})` }} />Live
            </div>
          </div>
          {/* lead cards */}
          <div style={{ position: "absolute", top: 178, left: 22, right: 22, display: "flex", flexDirection: "column", gap: 14 }}>
            {leads.map((ld, i) => {
              const t = springIn(frame, fps, S(slideAt[i] ?? 99));
              const avc = [C.accent2, C.accent, "#5B7FB8"][i % 3];
              return (
                <div key={i} style={{ background: "#20242C", border: "1px solid #2C323D", borderRadius: 22, padding: "18px 22px", display: "flex", gap: 18, opacity: t, transform: `translateY(${(1 - t) * -90}px) scale(${0.96 + t * 0.04})`, boxShadow: "0 18px 40px rgba(0,0,0,0.45)" }}>
                  <div style={{ flex: "0 0 auto", width: 72, height: 72, borderRadius: "50%", background: `linear-gradient(135deg, ${avc}, ${rgba(avc, 0.7)})`, display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 34, fontWeight: 800, fontFamily: font, boxShadow: `0 0 0 3px ${rgba(C.accent2, 0.25)}` }}>{ld.initial}</div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center" }}>
                      <div style={{ ...base, fontSize: 34, fontWeight: 800 }}>{ld.name}</div>
                      <div style={{ marginLeft: "auto", color: "#64748B", fontSize: 21, fontWeight: 700, fontFamily: font }}>now</div>
                    </div>
                    <div style={{ color: "#A7B3C4", fontSize: 27, fontWeight: 500, marginTop: 8, lineHeight: 1.3, fontFamily: font }}>{ld.msg}</div>
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 10, marginTop: 14, background: rgba(C.accent, 0.16), border: `1px solid ${rgba(C.accent, 0.55)}`, color: C.accent2, fontSize: 22, fontWeight: 800, padding: "7px 15px", borderRadius: 12, fontFamily: font }}>
                      <span style={{ width: 11, height: 11, borderRadius: "50%", background: C.accent }} />New Lead
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
