import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { springIn } from "../lib/anim";
import { Star, GoogleG } from "../lib/icons";
import { Brand, TemplateProps, SEMANTIC, fontStack, rgba, withBrand } from "../brand/brand";

export type ReviewsContent = {
  business: { name: string; rating: number; count: number; cityState?: string };
  reviews: { name: string; text: string; stars: number }[];
};

export const REVIEWS_DEFAULT: ReviewsContent = {
  business: { name: "Your Business", rating: 4.9, count: 200 },
  reviews: [
    { name: "Sam", text: "Genuinely the best experience I've had. Fast, friendly and professional from start to finish.", stars: 5 },
    { name: "Alex", text: "They went above and beyond. I felt taken care of the entire time and the results speak for themselves.", stars: 5 },
  ],
};

const GOLD = SEMANTIC.gold;

const FillStar: React.FC<{ size: number; fill: number }> = ({ size, fill }) => (
  <div style={{ position: "relative", width: size, height: size }}>
    <Star size={size} color="#d8dce3" />
    <div style={{ position: "absolute", inset: 0, width: Math.max(0, Math.min(1, fill)) * size, overflow: "hidden" }}>
      <Star size={size} color={GOLD} />
    </div>
  </div>
);

const StarsRow: React.FC<{ size: number; value: number; gap?: number }> = ({ size, value, gap = 6 }) => (
  <div style={{ display: "flex", gap }}>
    {[0, 1, 2, 3, 4].map((i) => (
      <FillStar key={i} size={size} fill={value - i} />
    ))}
  </div>
);

export const Reviews: React.FC<TemplateProps<ReviewsContent>> = (props) => {
  const brand: Brand = withBrand(props.brand);
  const c = { ...REVIEWS_DEFAULT, ...props.content };
  const C = brand.colors;
  const font = fontStack(brand);
  const base: React.CSSProperties = { fontFamily: font, color: C.text };
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const N = durationInFrames;
  const B = c.business;
  const reviews = c.reviews.length ? c.reviews : REVIEWS_DEFAULT.reviews;

  const headIn = springIn(frame, fps, 4);
  const ratingVal = interpolate(frame, [6, 34], [0, B.rating], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const carouselStart = 30;
  const per = Math.max(60, Math.round((N - carouselStart) / reviews.length));
  const local = Math.max(0, frame - carouselStart);
  const idx = Math.min(reviews.length - 1, Math.floor(local / per));
  const lf = local - idx * per;
  const review = reviews[idx];
  const slideIn = interpolate(lf, [0, 14], [620, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const slideOut = idx < reviews.length - 1 ? interpolate(lf, [per - 12, per], [0, -620], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const x = lf < per - 12 ? slideIn : slideOut;

  return (
    <AbsoluteFill style={{ background: C.dark_bg }}>
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(circle at 50% 12%, ${rgba(C.accent, 0.18)}, transparent 55%)` }} />

      {/* header */}
      <div style={{ position: "absolute", top: 200, left: 60, right: 60, textAlign: "center", opacity: headIn, translate: `0 ${(1 - headIn) * 30}px` }}>
        <div style={{ ...base, fontSize: 46, fontWeight: 700 }}>What people say about</div>
        <div style={{ ...base, fontSize: 60, fontWeight: 800, color: C.accent, marginTop: 8 }}>{B.name}</div>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 16, marginTop: 22 }}>
          <StarsRow size={48} value={ratingVal} />
          <span style={{ ...base, fontSize: 48, fontWeight: 800 }}>{B.rating.toFixed(1)}</span>
        </div>
        <div style={{ ...base, fontSize: 32, color: C.mist, opacity: 0.8, marginTop: 6 }}>Based on {B.count.toLocaleString("en-US")} reviews</div>
      </div>

      {/* review card */}
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingTop: 120 }}>
        <div style={{ translate: `${x}px 0`, width: 960 }}>
          <div style={{ background: "#ffffff", borderRadius: 24, boxShadow: "0 14px 40px rgba(0,0,0,0.35)", padding: 44 }}>
            <StarsRow size={34} value={5} />
            <div style={{ fontFamily: font, fontSize: 38, lineHeight: 1.4, marginTop: 24, color: C.ink }}>&ldquo;{review.text}&rdquo;</div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 28 }}>
              <div style={{ width: 56, height: 56, borderRadius: "50%", background: C.accent, color: "#fff", fontFamily: font, fontWeight: 800, fontSize: 28, display: "flex", alignItems: "center", justifyContent: "center" }}>{review.name[0]}</div>
              <div>
                <div style={{ fontFamily: font, fontSize: 32, fontWeight: 700, color: C.ink }}>{review.name}</div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <GoogleG size={26} />
                  <span style={{ fontFamily: font, fontSize: 28, color: "#64748b" }}>Google Review</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </AbsoluteFill>

      {/* progress dots */}
      <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 250 }}>
        <div style={{ display: "flex", gap: 16 }}>
          {reviews.map((_, i) => (
            <div key={i} style={{ width: i === idx ? 40 : 16, height: 16, borderRadius: 8, background: i === idx ? C.accent : rgba(C.text, 0.25) }} />
          ))}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
