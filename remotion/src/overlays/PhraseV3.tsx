import React, { useLayoutEffect, useRef, useState } from "react";
import { Easing, continueRender, delayRender, interpolate } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { z } from "zod";
import { Stage, StepBar, cardStyle, useEnterExit } from "./shared";

// Kiểu thẻ phía trên video (chốt với người dùng 10/2026, dùng cho MỌI video về sau):
// Montserrat ExtraBold in hoa, chữ navy #051B3A, DÒNG CUỐI TO HƠN để nhấn mạnh,
// gạch chân vàng #FFC107 nét đều bo tròn dưới dòng cuối, nền trắng bo góc bóng nhẹ.
const { fontFamily: MONTSERRAT, waitUntilDone } = loadFont("normal", {
  weights: ["800"],
  subsets: ["vietnamese", "latin"],
});

export const NAVY = "#051B3A";
export const UNDERLINE = "#FFC107";
const EMPH = 1.45; // cỡ dòng cuối = fontSize (vnwrap) x EMPH
const SMALL = 0.72; // các dòng trên = cỡ dòng cuối x SMALL
const MAX_TEXT_W = 820; // be ngang chu toi da -> the <= ~950 px, cach mep khung ~65 px; tu thu co neu vuot
const PAD_X = 64;

export const phraseSchema = z.object({
  text: z.string(),
  lines: z.array(z.string()),
  fontSize: z.number(),
  durationSec: z.number(),
  top: z.number(),
  step: z.string(),
});

export const PhraseV3: React.FC<z.infer<typeof phraseSchema>> = ({
  text,
  lines,
  fontSize,
  top,
  step,
}) => {
  const { frame, enter, exit } = useEnterExit();
  const rows = lines.length ? lines : [text];
  const last = rows.length - 1;

  // Đo bề ngang thật SAU khi phông đã tải, rồi thu cỡ nếu dòng nào quá MAX_TEXT_W.
  const ref = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState(1);
  const [measured, setMeasured] = useState(false);
  const [handle] = useState(() => delayRender("Đo bề ngang thẻ chữ"));
  useLayoutEffect(() => {
    waitUntilDone()
      .then(() => document.fonts.ready)
      .then(() => {
        const els = ref.current?.querySelectorAll<HTMLElement>("[data-line]");
        let widest = 0;
        els?.forEach((el) => {
          widest = Math.max(widest, el.offsetWidth);
        });
        setFit(widest > MAX_TEXT_W ? MAX_TEXT_W / widest : 1);
        setMeasured(true);
      })
      .catch(() => setMeasured(true));
  }, []);
  // chỉ cho chụp khung SAU khi cỡ chữ đã thu xong
  useLayoutEffect(() => {
    if (measured) continueRender(handle);
  }, [measured, handle]);

  const big = fontSize * EMPH * fit;
  const small = big * SMALL;
  const sweep = interpolate(frame, [8, 22], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });

  return (
    <Stage top={top}>
      <div
        ref={ref}
        style={{
          ...cardStyle,
          fontFamily: MONTSERRAT,
          fontWeight: 800,
          color: NAVY,
          padding: `${Math.round(big * 0.32)}px ${PAD_X}px ${Math.round(big * 0.36)}px`,
          opacity: Math.min(enter * 1.4, 1) * exit,
          transform: `translateY(${(1 - enter) * -40}px) scale(${0.82 + 0.18 * enter})`,
          textAlign: "center",
          boxShadow: "0 12px 34px rgba(5,27,58,0.22)",
        }}
      >
        {rows.map((line, i) => {
          const isLast = i === last;
          const appear = interpolate(frame, [2 + i * 3, 10 + i * 3], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          return (
            <div
              key={i}
              style={{
                lineHeight: 1.12,
                marginTop: i === 0 ? 0 : big * 0.04,
                opacity: appear,
                transform: `translateY(${(1 - appear) * 14}px)`,
              }}
            >
              <span
                data-line
                style={{
                  display: "inline-block",
                  whiteSpace: "nowrap",
                  fontSize: isLast ? big : small,
                  letterSpacing: isLast ? 0 : "0.01em",
                }}
              >
                {line}
                {isLast ? (
                  <span
                    style={{
                      display: "block",
                      height: Math.max(8, Math.round(big * 0.13)),
                      width: `${sweep}%`,
                      marginTop: Math.round(big * 0.05),
                      borderRadius: 999,
                      background: UNDERLINE,
                    }}
                  />
                ) : null}
              </span>
            </div>
          );
        })}
        {step ? <StepBar step={step} delay={10} /> : null}
      </div>
    </Stage>
  );
};
