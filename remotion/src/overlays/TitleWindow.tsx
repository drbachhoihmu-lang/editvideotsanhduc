import React, { useLayoutEffect, useRef, useState } from "react";
import {
  AbsoluteFill,
  Easing,
  continueRender,
  delayRender,
  interpolate,
  random,
  useCurrentFrame,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { z } from "zod";

// Thẻ tiêu đề mở video kiểu kênh Thạc sĩ Anh Đức (học từ reel mẫu 03/10/2026,
// references/kenh-thac-si-anh-duc.md): "cửa sổ" viền navy, nền vàng nhạt, 3 chấm
// xanh-hồng-vàng góc trái, nền kem + tấm vàng bo góc dưới thanh chấm; chữ Montserrat
// ExtraBold đen in hoa, từng chữ cái bay rải rác rồi ráp vào chỗ. Đặt ngang ngực
// (63,9-89,5 % chiều cao khung).
// cover=true: 3 khung đầu hiện sẵn tiêu đề đầy đủ để Reels/TikTok lấy làm ảnh xem trước.
const { fontFamily: MONTSERRAT, waitUntilDone } = loadFont("normal", {
  weights: ["800"],
  subsets: ["vietnamese", "latin"],
});

const NAVY = "#1C3A76";
const FILL = "#FCF298";
const CREAM = "#FDFAE6";
const FILL_TOP = "#FCF6C2";
const INK = "#0A0A0A";
const DOTS = ["#92C1E4", "#EB9EC4", "#FEF599"];
const CARD = { left: 22, top: 1227, width: 1033, height: 491, border: 7, radius: 44 };
const BAR_H = 69; // dải trên chứa 3 chấm
const RIGHT_STRIP = 66; // dải kem bên phải tấm vàng
const MAX_TEXT_W = 930;
const COVER_FRAMES = 3;
const GAP_FRAMES = 3; // khung trống giữa ảnh bìa và lúc chữ bắt đầu bay
const FLY_FRAMES = 11;
const MAX_DELAY = 9;

export const titleSchema = z.object({
  lines: z.array(z.string()),
  fontSize: z.number(),
  durationSec: z.number(),
  cover: z.boolean(),
});

const Glyph: React.FC<{ ch: string; seed: string; start: number }> = ({
  ch,
  seed,
  start,
}) => {
  const frame = useCurrentFrame();
  const delay = Math.floor(random(seed + "d") * MAX_DELAY);
  const t = interpolate(frame, [start + delay, start + delay + FLY_FRAMES], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const dx = (random(seed + "x") - 0.5) * 520;
  const dy = (random(seed + "y") - 0.5) * 300;
  const rot = (random(seed + "r") - 0.5) * 70;
  return (
    <span
      style={{
        display: "inline-block",
        whiteSpace: "pre",
        opacity: Math.min(1, t * 2.2),
        transform: `translate(${dx * (1 - t)}px, ${dy * (1 - t)}px) rotate(${rot * (1 - t)}deg) scale(${1.5 - 0.5 * t})`,
      }}
    >
      {ch}
    </span>
  );
};

export const TitleWindow: React.FC<z.infer<typeof titleSchema>> = ({
  lines,
  fontSize,
  cover,
}) => {
  const frame = useCurrentFrame();
  const ref = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState(1);
  const [measured, setMeasured] = useState(false);
  const [handle] = useState(() => delayRender("Đo bề ngang tiêu đề"));
  useLayoutEffect(() => {
    waitUntilDone()
      .then(() => document.fonts.ready)
      .then(() => {
        let widest = 0;
        ref.current?.querySelectorAll<HTMLElement>("[data-line]").forEach((el) => {
          widest = Math.max(widest, el.offsetWidth);
        });
        setFit(widest > MAX_TEXT_W ? MAX_TEXT_W / widest : 1);
        setMeasured(true);
      })
      .catch(() => setMeasured(true));
  }, []);
  useLayoutEffect(() => {
    if (measured) continueRender(handle);
  }, [measured, handle]);

  const showCover = cover && frame < COVER_FRAMES;
  const start = cover ? COVER_FRAMES + GAP_FRAMES : 2;
  const size = fontSize * fit;

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent" }}>
      <div
        style={{
          position: "absolute",
          left: CARD.left,
          top: CARD.top,
          width: CARD.width,
          height: CARD.height,
          boxSizing: "border-box",
          border: `${CARD.border}px solid ${NAVY}`,
          borderRadius: CARD.radius,
          overflow: "hidden",
          background: CREAM,
        }}
      >
        <div
          style={{
            position: "absolute",
            top: BAR_H,
            left: 0,
            right: RIGHT_STRIP,
            bottom: 0,
            borderTopLeftRadius: 30,
            borderTopRightRadius: 40,
            background: `linear-gradient(to bottom, ${FILL_TOP} 0%, ${FILL} 22%, ${FILL} 100%)`,
          }}
        />
        <div
          style={{
            position: "relative",
            height: BAR_H,
            display: "flex",
            alignItems: "center",
            gap: 28,
            paddingLeft: 67,
          }}
        >
          {DOTS.map((c) => (
            <div
              key={c}
              style={{
                width: 54,
                height: 54,
                borderRadius: 27,
                boxSizing: "border-box",
                border: `4px solid ${NAVY}`,
                background: c,
              }}
            />
          ))}
        </div>
        <div
          ref={ref}
          style={{
            position: "absolute",
            top: BAR_H,
            left: 0,
            right: 30,
            bottom: 0,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            fontFamily: MONTSERRAT,
            fontWeight: 800,
            color: INK,
            fontSize: size,
            lineHeight: 1.27,
            paddingBottom: 8,
          }}
        >
          {lines.map((line, i) => (
            <div key={i} data-line style={{ whiteSpace: "nowrap" }}>
              {showCover
                ? line
                : Array.from(line.normalize("NFC")).map((ch, j) => (
                    <Glyph key={j} ch={ch} seed={`${i}-${j}-${ch}`} start={start} />
                  ))}
            </div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
