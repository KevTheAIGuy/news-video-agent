import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn, springPop, fadeIn } from "../lib/anim";
import { Brand, TemplateProps, SEMANTIC, fontStack, rgba, withBrand } from "../brand/brand";

// "Out of sight, out of business" — a phone showing a business feed that has gone
// quiet: posts dim under a dormant wash, the latest gets a "6 WEEKS AGO" stamp, and a
// red alert slams in (key beat ~2.95s). All key content sits above y~1280 so the
// bottom-left PiP and the caption band stay clear.
export type SocialFeedContent = {
  headline?: [string, string]; // two lines; last word of line 2 is accented
  business?: { name: string; handle: string; posts: string; followers: string; following: string };
  stamp?: string;
  alertTitle?: string;
  alertSub?: string;
  alertAt?: number; // seconds — when the alert slams (drives the SFX time)
};

export const SOCIAL_FEED_DEFAULT: SocialFeedContent = {
  headline: ["OUT OF SIGHT,", "OUT OF BUSINESS"],
  business: { name: "Your Business", handle: "@yourbusiness", posts: "248", followers: "3.1k", following: "412" },
  stamp: "6 WEEKS AGO",
  alertTitle: "LAST POSTED 6 WEEKS AGO",
  alertSub: "This account has gone quiet",
  alertAt: 2.95,
};

const RED = SEMANTIC.red;

export const SocialFeed: React.FC<TemplateProps<SocialFeedContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...SOCIAL_FEED_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const S = (sec: number) => Math.round(sec * fps);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };

  const head = springIn(frame, fps, S(0));
  const phone = springIn(frame, fps, S(0.15));
  const wash = fadeIn(frame, S(1.3), S(0.7));
  const stamp = springPop(frame, fps, S(2.2));
  const alert = springPop(frame, fps, S(c.alertAt ?? 2.95));
  const keyword = c.headline?.[1]?.split(" ").slice(-1)[0] ?? "";
  const headLead = c.headline?.[1]?.split(" ").slice(0, -1).join(" ") ?? "";

  const tiles = [
    [C.accent, "#243A5E"], ["#2C5A8C", "#1C2C42"], ["#4A5568", "#2A2F3A"],
    [C.accent2, "#274B73"], ["#5B6B82", "#333A47"], ["#2A4A70", "#16243A"],
    ["#46566E", "#272D38"], ["#34618F", "#1E3450"], ["#3A4454", "#22262F"],
  ];

  const PW = 600, PL = (1080 - PW) / 2, PTOP = 392;

  return (
    <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 16%, #131A26 0%, ${C.dark_bg} 62%, #070A11 100%)` }}>
      {/* headline */}
      <div style={{ position: "absolute", top: 168, left: 0, width: 1080, textAlign: "center", opacity: head, transform: `translateY(${(1 - head) * 26}px)` }}>
        <div style={{ ...base, fontSize: 74, fontWeight: 800, letterSpacing: 2, lineHeight: 1.08 }}>{c.headline?.[0]}</div>
        <div style={{ ...base, fontSize: 74, fontWeight: 800, letterSpacing: 2, lineHeight: 1.08 }}>
          {headLead} <span style={{ color: C.accent2 }}>{keyword}</span>
        </div>
        <div style={{ width: 120, height: 6, borderRadius: 3, margin: "26px auto 0", background: `linear-gradient(90deg, ${C.accent}, ${C.accent2})` }} />
      </div>

      {/* phone */}
      <div style={{
        position: "absolute", left: PL, top: PTOP, width: PW, height: 888,
        borderRadius: 58, background: "#1B1E25", border: "3px solid #2C313B",
        boxShadow: `0 50px 120px rgba(0,0,0,0.6), 0 0 0 10px #0F1218`, padding: 16,
        opacity: phone, transform: `translateY(${(1 - phone) * 40}px) scale(${0.92 + phone * 0.08})`, transformOrigin: "50% 30%",
      }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 44, background: "#101319", overflow: "hidden" }}>
          {/* status bar */}
          <div style={{ position: "absolute", top: 0, left: 0, width: "100%", height: 56, display: "flex", alignItems: "flex-end", justifyContent: "space-between", padding: "0 30px 8px", color: "#9AA6B6", fontSize: 22, fontWeight: 700, fontFamily: font }}>
            <div>9:41</div><div style={{ display: "flex", gap: 6 }}>{[0, 1, 2].map((i) => <span key={i} style={{ width: 9, height: 9, borderRadius: "50%", background: "#5A6678" }} />)}</div>
          </div>
          {/* profile header */}
          <div style={{ position: "absolute", top: 56, left: 0, width: "100%", padding: "20px 30px 14px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
              <div style={{ width: 110, height: 110, borderRadius: "50%", background: `linear-gradient(135deg, ${C.accent}, ${C.accent2})`, display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 48, fontWeight: 800, fontFamily: font, boxShadow: "0 0 0 4px #1A2230" }}>{c.business?.name?.[0] ?? "B"}</div>
              <div style={{ flex: 1, display: "flex", justifyContent: "space-around", textAlign: "center" }}>
                {[[c.business?.posts, "posts"], [c.business?.followers, "followers"], [c.business?.following, "following"]].map(([n, l], i) => (
                  <div key={i}><div style={{ ...base, color: C.mist, fontSize: 32, fontWeight: 800 }}>{n}</div><div style={{ color: "#64748B", fontSize: 21, fontWeight: 600, fontFamily: font }}>{l}</div></div>
                ))}
              </div>
            </div>
            <div style={{ ...base, fontSize: 36, fontWeight: 800, marginTop: 18 }}>{c.business?.name}</div>
            <div style={{ color: C.accent2, fontSize: 25, fontWeight: 700, fontFamily: font, marginTop: 2 }}>{c.business?.handle}</div>
            <div style={{ height: 4, background: C.accent2, borderRadius: 2, margin: "20px 50px 0" }} />
          </div>
          {/* post grid */}
          <div style={{ position: "absolute", top: 330, left: 8, right: 8, display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 8 }}>
            {tiles.map(([a, b], i) => (
              <div key={i} style={{ position: "relative", paddingTop: "100%", borderRadius: 8, overflow: "hidden", background: `linear-gradient(135deg, ${a}, ${b})` }}>
                {i === 0 && <div style={{ position: "absolute", right: 8, top: 8, background: rgba(C.dark_bg, 0.72), color: "#C6D2E2", fontSize: 17, fontWeight: 700, fontFamily: font, padding: "5px 9px", borderRadius: 7, opacity: stamp, transform: `scale(${0.85 + stamp * 0.15})` }}>{c.stamp}</div>}
              </div>
            ))}
          </div>
          {/* dormant wash */}
          <div style={{ position: "absolute", left: 0, right: 0, top: 330, height: 520, background: "linear-gradient(180deg, rgba(11,15,23,0) 0%, rgba(11,15,23,0.35) 45%, rgba(11,15,23,0.66) 100%)", opacity: wash, pointerEvents: "none" }} />
        </div>
      </div>

      {/* red alert — slams over the lower phone, above the caption band */}
      <div style={{
        position: "absolute", left: 80, right: 80, top: 1086,
        background: RED, borderRadius: 20, padding: "26px 28px", display: "flex", alignItems: "center", gap: 22,
        boxShadow: `0 24px 70px ${rgba(RED, 0.5)}`,
        opacity: alert, transform: `translateY(${(1 - alert) * 70}px) scale(${0.92 + alert * 0.08})`, transformOrigin: "50% 100%",
      }}>
        <div style={{ flex: "0 0 auto", width: 60, height: 60, borderRadius: "50%", background: "rgba(255,255,255,0.18)", display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div style={{ width: 8, height: 30, background: "#fff", borderRadius: 4, position: "relative" }}><span style={{ position: "absolute", left: 0, bottom: -13, width: 8, height: 8, borderRadius: "50%", background: "#fff" }} /></div>
        </div>
        <div>
          <div style={{ color: "#fff", fontSize: 38, fontWeight: 800, lineHeight: 1.1, fontFamily: font }}>{c.alertTitle}</div>
          <div style={{ color: "rgba(255,255,255,0.88)", fontSize: 24, fontWeight: 600, marginTop: 4, fontFamily: font }}>{c.alertSub}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
