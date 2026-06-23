import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "./anim";

// Horizontal bar that grows its width from 0 with a spring, then reveals its
// value label at the end of the growth. Reused by the Data Viz dashboard.
export const AnimatedBar: React.FC<{
  label: string;
  value: number;
  max: number;
  delay?: number;
  trackWidth: number;
  color?: string;
  color2?: string;
  trackColor?: string;
  valuePrefix?: string;
  valueSuffix?: string;
  barHeight?: number;
}> = ({
  label,
  value,
  max,
  delay = 0,
  trackWidth,
  color = "#6366f1",
  color2 = "#8b5cf6",
  trackColor = "rgba(255,255,255,0.06)",
  valuePrefix = "",
  valueSuffix = "",
  barHeight = 46,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const grow = springIn(frame, fps, delay);
  const w = (value / max) * trackWidth * grow;
  const labelOpacity = interpolate(grow, [0.7, 1], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shown = Math.round(value * grow);

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
      <div style={{ width: 150, fontSize: 30, fontWeight: 600, color: "#e2e8f0", textAlign: "right" }}>
        {label}
      </div>
      <div
        style={{
          position: "relative",
          flex: 1,
          height: barHeight,
          background: trackColor,
          borderRadius: 10,
        }}
      >
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            height: barHeight,
            width: w,
            borderRadius: 10,
            background: `linear-gradient(90deg, ${color}, ${color2})`,
          }}
        />
        <div
          style={{
            position: "absolute",
            left: w + 16,
            top: 0,
            height: barHeight,
            display: "flex",
            alignItems: "center",
            fontSize: 30,
            fontWeight: 700,
            color: "#fff",
            opacity: labelOpacity,
            fontVariantNumeric: "tabular-nums",
            whiteSpace: "nowrap",
          }}
        >
          {valuePrefix}
          {shown.toLocaleString("en-US")}
          {valueSuffix}
        </div>
      </div>
    </div>
  );
};
