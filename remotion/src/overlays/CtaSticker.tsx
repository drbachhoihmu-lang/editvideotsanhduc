import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Roboto";
import { z } from "zod";

// Nhãn kêu gọi ở cuối video kiểu kênh Thạc sĩ Anh Đức (references/kenh-thac-si-anh-duc.md):
// - "like": ngón cái xanh kiểu Facebook bật ra, trái tim hồng nảy lên góc phải — câu "thả tim, chia sẻ".
// - "follow": nút FOLLOW nhấp nháy xanh (to) / vàng (nhỏ) mỗi 8 khung — câu "theo dõi kênh".
// Toạ độ đo trên reel mẫu 720x1280, nhân 1,5 ra khung 1080x1920.
const { fontFamily: ROBOTO } = loadFont("normal", {
  weights: ["400"],
  subsets: ["latin"],
});

const LIKE_FILL = "#B0C3F5";
const LIKE_LINE = "#3B5BB4";
const LIKE_CUFF = "#4A7BEB";
const HEART = "#F98685";
const FOLLOW_BLUE = "#3588E6";
const FOLLOW_YELLOW = "#F6C123";
const BLINK = 8;

export const ctaSchema = z.object({
  kind: z.enum(["like", "follow"]),
  durationSec: z.number(),
  top: z.number(),
});

const Like: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 11, stiffness: 180, mass: 0.7 } });
  const heart = spring({ frame: frame - 10, fps, config: { damping: 9, stiffness: 160, mass: 0.6 } });
  const bob = Math.sin((frame - 10) / 6) * 6;
  return (
    <div style={{ position: "relative", width: 340, height: 340, marginLeft: -90, transform: `scale(${pop})` }}>
      <svg viewBox="0 0 100 100" width={340} height={340}>
        <rect x="8" y="44" width="20" height="46" rx="5" fill={LIKE_CUFF} stroke={LIKE_LINE} strokeWidth="4.5" />
        <path
          d="M28 48 L44 20 Q48 12 54 15 Q60 18 58 28 L55 40 L82 40 Q92 41 90 52 L84 82 Q82 90 72 90 L28 90 Z"
          fill={LIKE_FILL}
          stroke={LIKE_LINE}
          strokeWidth="4.5"
          strokeLinejoin="round"
        />
      </svg>
      <svg
        viewBox="0 0 100 90"
        width={128}
        height={115}
        style={{
          position: "absolute",
          right: -40,
          top: -48 + bob * heart,
          transform: `scale(${heart})`,
          opacity: Math.min(1, heart * 1.5),
        }}
      >
        <path d="M50 86 C20 62 4 46 4 28 C4 14 15 4 28 4 C38 4 46 10 50 18 C54 10 62 4 72 4 C85 4 96 14 96 28 C96 46 80 62 50 86 Z" fill={HEART} />
      </svg>
    </div>
  );
};

const Follow: React.FC = () => {
  const frame = useCurrentFrame();
  const blue = Math.floor(frame / BLINK) % 2 === 1;
  const enter = interpolate(frame, [0, 5], [0.6, 1], {
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(2)),
  });
  return (
    <div
      style={{
        width: 412,
        height: 158,
        borderRadius: 16,
        background: blue ? FOLLOW_BLUE : FOLLOW_YELLOW,
        transform: `scale(${(blue ? 1 : 0.91) * enter})`,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: ROBOTO,
        fontWeight: 400,
        fontSize: 68,
        color: "#FFFFFF",
      }}
    >
      FOLLOW
    </div>
  );
};

export const CtaSticker: React.FC<z.infer<typeof ctaSchema>> = ({ kind, top }) => (
  <AbsoluteFill style={{ backgroundColor: "transparent" }}>
    <div
      style={{
        position: "absolute",
        top: `${top}%`,
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        transform: "translateY(-50%)",
      }}
    >
      {kind === "like" ? <Like /> : <Follow />}
    </div>
  </AbsoluteFill>
);
