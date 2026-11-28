import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { z } from "zod";
import { HEIGHT } from "./shared";
import { NAVY, UNDERLINE } from "./PhraseV3";

// Băng tên bác sĩ (học từ reel ads đội Đàm, 10/2026): quả cầu sáng xoay -> băng navy vát chéo quét ra
// -> tên đậm -> dòng chức danh gõ dần -> giữ -> mờ ra. Đặt ở dải phụ đề; final.py tắt phụ đề trong lúc này.
const { fontFamily: MONTSERRAT } = loadFont("normal", {
  weights: ["600", "800"],
  subsets: ["vietnamese", "latin"],
});

export const lowerSchema = z.object({
  name: z.string(),
  title: z.string(),
  durationSec: z.number(),
  top: z.number(), // % chiều cao khung, mép trên của băng
});

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ORB = 150;

export const LowerThird: React.FC<z.infer<typeof lowerSchema>> = ({ name, title, top }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const orbIn = interpolate(frame, [0, 10], [0, 1], { ...clamp, easing: Easing.out(Easing.back(2)) });
  const spin = frame * 6;
  const bar = interpolate(frame, [8, 24], [0, 100], { ...clamp, easing: Easing.out(Easing.cubic) });
  const nameIn = interpolate(frame, [16, 26], [0, 1], clamp);
  // chức danh có thể nhiều dòng (ngăn bằng "\n"), gõ lần lượt từ dòng đầu xuống
  const rows = title.split("\n");
  const total = rows.reduce((s, r) => s + r.length, 0);
  const chars = Math.floor(interpolate(frame, [24, 24 + Math.max(14, total * 0.9)], [0, total], clamp));
  let left = chars;
  const shown = rows.map((r) => {
    const n = Math.max(0, Math.min(r.length, left));
    left -= r.length;
    return r.slice(0, n);
  });
  const out = interpolate(frame, [durationInFrames - 10, durationInFrames - 1], [1, 0], clamp);
  const slideOut = interpolate(frame, [durationInFrames - 10, durationInFrames - 1], [0, -60], clamp);
  const y = (top / 100) * HEIGHT;

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent", opacity: out }}>
      <div style={{ position: "absolute", top: y, left: 40 + slideOut, display: "flex", alignItems: "center" }}>
        {/* quả cầu sáng */}
        <div
          style={{
            width: ORB,
            height: ORB,
            borderRadius: "50%",
            transform: `scale(${orbIn})`,
            background: "radial-gradient(circle at 40% 35%, #FFFFFF 0%, #8FE3FF 22%, #1E8BFF 55%, rgba(5,27,58,0.0) 72%)",
            boxShadow: "0 0 40px 10px rgba(64,170,255,0.55)",
            position: "relative",
            zIndex: 2,
            flexShrink: 0,
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 10,
              borderRadius: "50%",
              border: `5px solid ${UNDERLINE}`,
              borderTopColor: "transparent",
              borderBottomColor: "transparent",
              transform: `rotate(${spin}deg)`,
            }}
          />
          <div
            style={{
              position: "absolute",
              inset: 30,
              borderRadius: "50%",
              border: "3px solid rgba(255,255,255,0.85)",
              borderLeftColor: "transparent",
              transform: `rotate(${-spin * 1.4}deg)`,
            }}
          />
        </div>
        {/* băng navy vát chéo quét ra từ sau quả cầu */}
        <div style={{ marginLeft: -60, overflow: "hidden", clipPath: `inset(0 ${100 - bar}% 0 0)` }}>
          <div
            style={{
              background: NAVY,
              transform: "skewX(-14deg)",
              padding: "18px 56px 16px 90px",
              borderBottom: `6px solid ${UNDERLINE}`,
              boxShadow: "0 12px 30px rgba(0,0,0,0.35)",
            }}
          >
            <div style={{ transform: "skewX(14deg)" }}>
              <div
                style={{
                  fontFamily: MONTSERRAT,
                  fontWeight: 800,
                  fontSize: 46,
                  color: "#FFFFFF",
                  letterSpacing: 0.5,
                  opacity: nameIn,
                  transform: `translateX(${(1 - nameIn) * 30}px)`,
                  whiteSpace: "nowrap",
                }}
              >
                {name}
              </div>
              {shown.map((s, i) => (
                <div
                  key={i}
                  style={{
                    fontFamily: MONTSERRAT,
                    fontWeight: 600,
                    fontSize: 30,
                    lineHeight: 1.25,
                    color: UNDERLINE,
                    marginTop: i === 0 ? 6 : 0,
                    whiteSpace: "nowrap",
                    minHeight: 37,
                  }}
                >
                  {s}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
