import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { rand } from "./anim";

// 10-15 soft circles drifting upward — used as the explainer's final-scene bg.
export const DriftingParticles: React.FC<{
  count?: number;
  color?: string;
  opacity?: number;
}> = ({ count = 14, color = "#6366f1", opacity = 0.6 }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  return (
    <AbsoluteFill>
      {Array.from({ length: count }).map((_, i) => {
        const x = rand(i * 1.3) * width;
        const speed = 0.5 + rand(i * 2.1) * 1.1;
        const size = 6 + rand(i * 3.7) * 18;
        const phase = rand(i * 5.5);
        const y = height + 40 - ((frame * speed + phase * height) % (height + 80));
        const o = (0.25 + 0.75 * Math.abs(Math.sin(frame * 0.02 + i))) * opacity;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: size,
              height: size,
              borderRadius: "50%",
              background: color,
              opacity: o,
              filter: "blur(1px)",
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

// Radial burst of N circles expanding outward and fading — logo intro accent.
export const ParticleBurst: React.FC<{
  count?: number;
  color?: string;
  delay?: number;
  duration?: number;
  maxRadius?: number;
}> = ({ count = 20, color = "#6366f1", delay = 0, duration = 40, maxRadius = 340 }) => {
  const frame = useCurrentFrame();
  const t = interpolate(frame, [delay, delay + duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      {Array.from({ length: count }).map((_, i) => {
        const ang = (i / count) * Math.PI * 2 + rand(i) * 0.6;
        const dist = maxRadius * (0.5 + rand(i * 1.7)) * t;
        const size = 6 + rand(i * 2.3) * 10;
        const o = interpolate(t, [0, 0.2, 1], [0, 1, 0]);
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              width: size,
              height: size,
              borderRadius: "50%",
              background: color,
              translate: `${Math.cos(ang) * dist}px ${Math.sin(ang) * dist}px`,
              opacity: o,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};
