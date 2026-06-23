import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { DEFAULT_BRAND } from "./brand/brand";
import { CursorDemo, CURSOR_DEMO_DEFAULT } from "./templates/CursorDemo";
import { Reviews, REVIEWS_DEFAULT } from "./templates/Reviews";
import { DataViz, DATAVIZ_DEFAULT } from "./templates/DataViz";
import { AvatarOverlay, AVATAR_OVERLAY_DEFAULT } from "./templates/AvatarOverlay";
import { KineticTitle, KINETIC_TITLE_DEFAULT } from "./templates/KineticTitle";
import { BigStat, BIG_STAT_DEFAULT } from "./templates/BigStat";
import { Quote, QUOTE_DEFAULT } from "./templates/Quote";
import { SocialFeed, SOCIAL_FEED_DEFAULT } from "./templates/SocialFeed";
import { TaskOverload, TASK_OVERLOAD_DEFAULT } from "./templates/TaskOverload";
import { ContentCalendar, CONTENT_CALENDAR_DEFAULT } from "./templates/ContentCalendar";
import { LeadInbox, LEAD_INBOX_DEFAULT } from "./templates/LeadInbox";

const W = 1080;
const H = 1920;
const FPS = 30;

// Duration + fps come from props (the render wrapper computes frames from --dur),
// so every template is exact-length without per-template duration logic.
const metaFromProps: CalculateMetadataFunction<{ durationInFrames?: number; fps?: number }> = ({ props }) => ({
  durationInFrames: Math.max(1, Math.round(props.durationInFrames ?? 150)),
  fps: props.fps ?? FPS,
});

const common = { fps: FPS, width: W, height: H, calculateMetadata: metaFromProps as CalculateMetadataFunction<any> };

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="cursor-demo"
        component={CursorDemo as React.FC<any>}
        durationInFrames={210}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: CURSOR_DEMO_DEFAULT, durationInFrames: 210, fps: FPS }}
      />
      <Composition
        id="reviews"
        component={Reviews as React.FC<any>}
        durationInFrames={270}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: REVIEWS_DEFAULT, durationInFrames: 270, fps: FPS }}
      />
      <Composition
        id="data-viz"
        component={DataViz as React.FC<any>}
        durationInFrames={300}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: DATAVIZ_DEFAULT, durationInFrames: 300, fps: FPS }}
      />
      <Composition
        id="avatar-overlay"
        component={AvatarOverlay as React.FC<any>}
        durationInFrames={720}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: AVATAR_OVERLAY_DEFAULT, durationInFrames: 720, fps: FPS }}
      />
      <Composition
        id="kinetic-title"
        component={KineticTitle as React.FC<any>}
        durationInFrames={120}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: KINETIC_TITLE_DEFAULT, durationInFrames: 120, fps: FPS }}
      />
      <Composition
        id="big-stat"
        component={BigStat as React.FC<any>}
        durationInFrames={120}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: BIG_STAT_DEFAULT, durationInFrames: 120, fps: FPS }}
      />
      <Composition
        id="quote"
        component={Quote as React.FC<any>}
        durationInFrames={150}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: QUOTE_DEFAULT, durationInFrames: 150, fps: FPS }}
      />
      <Composition
        id="social-feed"
        component={SocialFeed as React.FC<any>}
        durationInFrames={120}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: SOCIAL_FEED_DEFAULT, durationInFrames: 120, fps: FPS }}
      />
      <Composition
        id="task-overload"
        component={TaskOverload as React.FC<any>}
        durationInFrames={192}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: TASK_OVERLOAD_DEFAULT, durationInFrames: 192, fps: FPS }}
      />
      <Composition
        id="content-calendar"
        component={ContentCalendar as React.FC<any>}
        durationInFrames={144}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: CONTENT_CALENDAR_DEFAULT, durationInFrames: 144, fps: FPS }}
      />
      <Composition
        id="lead-inbox"
        component={LeadInbox as React.FC<any>}
        durationInFrames={192}
        {...common}
        defaultProps={{ brand: DEFAULT_BRAND, content: LEAD_INBOX_DEFAULT, durationInFrames: 192, fps: FPS }}
      />
    </>
  );
};
