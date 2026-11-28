import React from "react";
import {
  AbsoluteFill,
  CalculateMetadataFunction,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/BeVietnamPro";

// Thẻ chữ "V3" cho skill ds-video-vertical: khung 1080x1920, nền trong suốt,
// render ra ProRes 4444 rồi final.py ghép đè lên video ở toạ độ 0:0.
// Cỡ chữ và cách xuống dòng do vnwrap.py tính sẵn và truyền vào qua props.

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;

export const { fontFamily } = loadFont("normal", {
  weights: ["800"],
  subsets: ["vietnamese", "latin"],
});

export const INK = "#141414";
export const YELLOW = "#FFD21F";
export const CARD_BG = "#FFFFFF";
// ovcheck.py coi thẻ rộng >= 1000 px là chữ đã bị cắt, nên thẻ dừng ở 1004.
export const CARD_MAX_W = 1004;
export const PAD_X = 72;
// Be Vietnam Pro rộng hơn ước lượng vnwrap.text_px tới ~1,20 lần (đo 14 câu thật).
// Nhân cỡ chữ với hệ số này để bề ngang thật <= ~1,10 x ước lượng, giữ nguyên các
// ngưỡng PHRASE_PX / TITLE_PX / ITEM_PX đã hiệu chỉnh trong render_ov.py.
export const FONT_FIT = 0.91;

/** Độ dài composition lấy từ props.durationSec (render_ov.py truyền "dur"). */
export const withDuration = <
  T extends { durationSec: number },
>(): CalculateMetadataFunction<T> => {
  return ({ props }) => ({
    durationInFrames: Math.max(1, Math.round(props.durationSec * FPS)),
    fps: FPS,
    width: WIDTH,
    height: HEIGHT,
  });
};

/** Hiện vào bằng lò xo, mờ dần ở 8 khung cuối. */
export const useEnterExit = (delay = 0) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({
    frame: frame - delay,
    fps,
    config: { damping: 14, stiffness: 170, mass: 0.8 },
  });
  const exit = interpolate(
    frame,
    [durationInFrames - 8, durationInFrames - 1],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  return { frame, fps, enter, exit };
};

/** Mốc "2/4" -> thanh tiến trình vàng ở đáy thẻ. */
export const StepBar: React.FC<{ step: string; delay: number }> = ({
  step,
  delay,
}) => {
  const frame = useCurrentFrame();
  const m = /^(\d+)\s*\/\s*(\d+)$/.exec(step.trim());
  if (!m) return null;
  const target = Math.min(1, Number(m[1]) / Math.max(1, Number(m[2])));
  const grow = interpolate(frame, [delay, delay + 14], [0, target], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  return (
    <div
      style={{
        marginTop: 10,
        height: 10,
        borderRadius: 5,
        background: "#E6E6E6",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          width: `${grow * 100}%`,
          height: "100%",
          borderRadius: 5,
          background: YELLOW,
        }}
      />
    </div>
  );
};

/** Đặt thẻ giữa ngang, mép trên ở top% chiều cao khung. */
export const Stage: React.FC<{ top: number; children: React.ReactNode }> = ({
  top,
  children,
}) => (
  <AbsoluteFill style={{ backgroundColor: "transparent" }}>
    <div
      style={{
        position: "absolute",
        top: (top / 100) * HEIGHT,
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        fontFamily,
        fontWeight: 800,
        color: INK,
      }}
    >
      {children}
    </div>
  </AbsoluteFill>
);

export const cardStyle: React.CSSProperties = {
  background: CARD_BG,
  borderRadius: 30,
  maxWidth: CARD_MAX_W,
  boxSizing: "border-box",
  boxShadow: "0 14px 40px rgba(0,0,0,0.30)",
};
