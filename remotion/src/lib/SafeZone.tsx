import React from "react";
import { AbsoluteFill } from "remotion";
import { SAFE } from "./theme";

// Pads its children into the platform safe zone and lays them out as a centered
// vertical column by default, so nothing important touches the frame edges.
export const SafeZone: React.FC<{
  children: React.ReactNode;
  style?: React.CSSProperties;
  justify?: React.CSSProperties["justifyContent"];
  align?: React.CSSProperties["alignItems"];
}> = ({ children, style, justify = "center", align = "center" }) => {
  return (
    <AbsoluteFill
      style={{
        paddingTop: SAFE.top,
        paddingBottom: SAFE.bottom,
        paddingLeft: SAFE.side,
        paddingRight: SAFE.side,
        display: "flex",
        flexDirection: "column",
        justifyContent: justify,
        alignItems: align,
        ...style,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
