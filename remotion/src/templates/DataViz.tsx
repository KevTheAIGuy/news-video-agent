import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "../lib/anim";
import { CountUp } from "../lib/CountUp";
import { AnimatedBar } from "../lib/AnimatedBar";
import { ArrowUp } from "../lib/icons";
import { Brand, TemplateProps, SEMANTIC, fontStack, rgba, withBrand } from "../brand/brand";

export type DataVizContent = {
  title?: string;
  source?: string;
  kpi?: { countTo: number; prefix?: string; suffix?: string; decimals?: number; label: string; yoy?: number };
  bars?: { label: string; value: number }[];
  donut?: { label: string; value: number; color?: string }[];
  line?: { labels: string[]; values: number[] };
};

export const DATAVIZ_DEFAULT: DataVizContent = {
  title: "Results",
  kpi: { countTo: 2.6, prefix: "$", suffix: "M", decimals: 1, label: "Annual revenue", yoy: 166 },
  bars: [
    { label: "Enterprise", value: 769 },
    { label: "Pro", value: 638 },
    { label: "Starter", value: 293 },
  ],
};

export const DataViz: React.FC<TemplateProps<DataVizContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...DATAVIZ_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const palette = [C.accent, C.accent2, SEMANTIC.green, SEMANTIC.gold, SEMANTIC.red];
  const panels: React.ReactNode[] = [];
  let delay = 10;

  const Panel: React.FC<{ d: number; h: number; title?: string; children: React.ReactNode }> = ({ d, h, title, children }) => {
    const s = springIn(frame, fps, d);
    return (
      <div style={{ height: h, width: "100%", borderRadius: 26, background: rgba(C.text, 0.05), border: `1px solid ${rgba(C.text, 0.1)}`, padding: 32, boxSizing: "border-box", opacity: s, scale: String(0.86 + s * 0.14) }}>
        {title ? <div style={{ ...base, fontSize: 32, fontWeight: 700, color: C.mist, opacity: 0.85, marginBottom: 18 }}>{title}</div> : null}
        {children}
      </div>
    );
  };

  if (c.kpi) {
    const k = c.kpi;
    const trend = springIn(frame, fps, delay + 38);
    const up = (k.yoy ?? 0) >= 0;
    panels.push(
      <Panel key="kpi" d={delay} h={280} title={k.label}>
        <div style={{ ...base, fontSize: 130, fontWeight: 800, lineHeight: 1 }}>
          <CountUp to={k.countTo} delay={delay + 4} duration={40} decimals={k.decimals ?? 0} prefix={k.prefix ?? ""} suffix={k.suffix ?? ""} separator={(k.decimals ?? 0) === 0} />
        </div>
        {k.yoy !== undefined && (
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 16, opacity: trend }}>
            <ArrowUp size={40} color={up ? SEMANTIC.green : SEMANTIC.red} style={{ rotate: up ? "0deg" : "180deg" }} />
            <span style={{ ...base, fontSize: 38, fontWeight: 700, color: up ? SEMANTIC.green : SEMANTIC.red }}>{up ? "+" : ""}{k.yoy}%</span>
            <span style={{ ...base, fontSize: 30, color: C.mist, opacity: 0.8 }}>year over year</span>
          </div>
        )}
      </Panel>,
    );
    delay += 16;
  }

  if (c.bars && c.bars.length) {
    const max = Math.max(...c.bars.map((b) => b.value));
    const d0 = delay;
    panels.push(
      <Panel key="bars" d={delay} h={340} title="Breakdown">
        <div style={{ display: "flex", flexDirection: "column", gap: 26, marginTop: 12 }}>
          {c.bars.map((b, i) => (
            <AnimatedBar key={b.label} label={b.label} value={b.value} max={max} delay={d0 + 6 + i * 10} trackWidth={560} color={C.accent} color2={C.accent2} trackColor={rgba(C.text, 0.06)} />
          ))}
        </div>
      </Panel>,
    );
    delay += 24;
  }

  if (c.donut && c.donut.length) {
    panels.push(<Donut key="donut" frame={frame} fps={fps} delay={delay} C={C} font={font} palette={palette} segments={c.donut} PanelW={896} />);
    delay += 24;
  }

  if (c.line && c.line.values.length) {
    panels.push(<LineCard key="line" frame={frame} delay={delay} C={C} font={font} line={c.line} springFps={fps} />);
    delay += 16;
  }

  const titleO = interpolate(frame, [0, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const srcO = interpolate(frame, [5, 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ background: C.dark_bg }}>
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(circle at 50% 0%, ${rgba(C.accent, 0.14)}, transparent 50%)` }} />
      <AbsoluteFill style={{ paddingTop: 150, paddingBottom: 170, paddingLeft: 60, paddingRight: 60, display: "flex", flexDirection: "column", justifyContent: "center", gap: 22 }}>
        <div>
          <div style={{ ...base, fontSize: 40, fontWeight: 800, opacity: titleO }}>{c.title}</div>
          {c.source ? <div style={{ ...base, fontSize: 24, color: C.mist, opacity: srcO ? 0.7 : 0, marginTop: 4 }}>{c.source}</div> : null}
        </div>
        {panels}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Donut: React.FC<{ frame: number; fps: number; delay: number; C: Brand["colors"]; font: string; palette: string[]; segments: { label: string; value: number; color?: string }[]; PanelW: number }> = ({ frame, fps, delay, C, font, palette, segments }) => {
  const s = springIn(frame, fps, delay);
  const total = segments.reduce((a, x) => a + x.value, 0) || 1;
  const R = 100;
  const CIRC = 2 * Math.PI * R;
  let cum = 0;
  const meta = segments.map((seg, i) => {
    const startFrac = cum / total;
    const segFrac = seg.value / total;
    cum += seg.value;
    const start = delay + 6 + i * 16;
    const p = interpolate(frame, [start, start + 14], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return { ...seg, color: seg.color || palette[i % palette.length], startFrac, segFrac, p };
  });
  return (
    <div style={{ height: 340, width: "100%", borderRadius: 26, background: rgba(C.text, 0.05), border: `1px solid ${rgba(C.text, 0.1)}`, padding: 32, boxSizing: "border-box", opacity: s, scale: String(0.86 + s * 0.14) }}>
      <div style={{ fontFamily: font, fontSize: 32, fontWeight: 700, color: C.mist, opacity: 0.85, marginBottom: 12 }}>Distribution</div>
      <div style={{ display: "flex", alignItems: "center", gap: 40 }}>
        <svg width={240} height={240} viewBox="0 0 260 260">
          <circle cx={130} cy={130} r={R} fill="none" stroke={rgba(C.text, 0.06)} strokeWidth={26} />
          {meta.map((m, i) => (
            <circle key={i} cx={130} cy={130} r={R} fill="none" stroke={m.color} strokeWidth={26} strokeDasharray={`${m.segFrac * CIRC * m.p} ${CIRC * 2}`} style={{ rotate: `${-90 + m.startFrac * 360}deg`, transformOrigin: "130px 130px" }} />
          ))}
          <text x={130} y={124} textAnchor="middle" fill={C.text} fontSize={38} fontWeight={800} fontFamily={font}>{Math.round(total).toLocaleString("en-US")}</text>
          <text x={130} y={154} textAnchor="middle" fill={C.mist} fontSize={22} fontFamily={font}>total</text>
        </svg>
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {meta.map((m, i) => {
            const o = interpolate(frame, [delay + 16 + i * 8, delay + 28 + i * 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
            return (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 14, opacity: o }}>
                <div style={{ width: 22, height: 22, borderRadius: 6, background: m.color }} />
                <span style={{ fontFamily: font, fontSize: 30, fontWeight: 600, color: C.text }}>{m.label}</span>
                <span style={{ fontFamily: font, fontSize: 30, color: C.mist, opacity: 0.85, fontVariantNumeric: "tabular-nums" }}>{m.value.toLocaleString("en-US")}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

const LineCard: React.FC<{ frame: number; delay: number; C: Brand["colors"]; font: string; line: { labels: string[]; values: number[] }; springFps: number }> = ({ frame, delay, C, font, line, springFps }) => {
  const s = springIn(frame, springFps, delay);
  const W = 896, H = 220, padX = 10, padY = 20;
  const max = Math.max(...line.values), min = Math.min(...line.values);
  const innerW = W - padX * 2, innerH = H - padY * 2;
  const pts = line.values.map((v, i) => ({ x: padX + (i / (line.values.length - 1)) * innerW, y: padY + innerH - ((v - min) / (max - min || 1)) * innerH }));
  const reveal = interpolate(frame, [delay + 6, delay + 60], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const revealX = padX + reveal * innerW;
  const lineD = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`).join(" ");
  const areaD = `${lineD} L ${pts[pts.length - 1].x} ${H} L ${pts[0].x} ${H} Z`;
  return (
    <div style={{ height: 320, width: "100%", borderRadius: 26, background: rgba(C.text, 0.05), border: `1px solid ${rgba(C.text, 0.1)}`, padding: 32, boxSizing: "border-box", opacity: s, scale: String(0.86 + s * 0.14) }}>
      <div style={{ fontFamily: font, fontSize: 32, fontWeight: 700, color: C.mist, opacity: 0.85, marginBottom: 8 }}>Trend</div>
      <svg width={W} height={H + 36} viewBox={`0 0 ${W} ${H + 36}`}>
        <defs>
          <linearGradient id="lf" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={C.accent2} stopOpacity={0.4} />
            <stop offset="100%" stopColor={C.accent2} stopOpacity={0} />
          </linearGradient>
          <clipPath id="lr"><rect x={0} y={0} width={revealX} height={H + 36} /></clipPath>
        </defs>
        <g clipPath="url(#lr)">
          <path d={areaD} fill="url(#lf)" />
          <path d={lineD} fill="none" stroke={C.accent2} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
        </g>
        {pts.map((p, i) => (<circle key={i} cx={p.x} cy={p.y} r={p.x <= revealX ? 6 : 0} fill="#fff" stroke={C.accent2} strokeWidth={3} />))}
        {line.labels.map((l, i) => (i % 2 === 0 ? <text key={i} x={pts[i].x} y={H + 26} textAnchor="middle" fill={C.mist} fontSize={20} fontFamily={font} opacity={0.7}>{l}</text> : null))}
      </svg>
    </div>
  );
};
