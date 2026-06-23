import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

// Count-up number using interpolate() with clamp + tabular-nums, per the prompts.
export const CountUp: React.FC<{
  to: number;
  from?: number;
  delay?: number;
  duration?: number;
  decimals?: number;
  prefix?: string;
  suffix?: string;
  separator?: boolean;
  style?: React.CSSProperties;
}> = ({
  to,
  from = 0,
  delay = 0,
  duration = 40,
  decimals = 0,
  prefix = "",
  suffix = "",
  separator = true,
  style,
}) => {
  const frame = useCurrentFrame();
  const value = interpolate(frame, [delay, delay + duration], [from, to], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const fixed = value.toFixed(decimals);
  const formatted = separator
    ? Number(fixed).toLocaleString("en-US", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      })
    : fixed;

  return (
    <span style={{ fontVariantNumeric: "tabular-nums", ...style }}>
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
};
