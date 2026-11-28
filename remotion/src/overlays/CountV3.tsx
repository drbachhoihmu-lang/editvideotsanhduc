import React from "react";
import { Easing, interpolate } from "remotion";
import { z } from "zod";
import { PAD_X, Stage, YELLOW, cardStyle, useEnterExit } from "./shared";

export const countSchema = z.object({
  label: z.string(),
  value: z.union([z.number(), z.string()]),
  suffix: z.string(),
  durationSec: z.number(),
  top: z.number(),
});

// Mọi con số trong value đều chạy từ 0 lên, nên "140/90" hay "6,5" vẫn dùng được.
const countUp = (value: number | string, p: number) =>
  String(value).replace(/\d+(?:[.,]\d+)?/g, (num) => {
    const sep = num.includes(",") ? "," : ".";
    const [, dec = ""] = num.split(sep);
    const n = parseFloat(num.replace(",", ".")) * p;
    return dec ? n.toFixed(dec.length).replace(".", sep) : String(Math.round(n));
  });

// Con số đáng nhớ: nhãn nhỏ phía trên, số lớn chạy tăng dần, gạch vàng phía dưới.
export const CountV3: React.FC<z.infer<typeof countSchema>> = ({
  label,
  value,
  suffix,
  top,
}) => {
  const { frame, enter, exit } = useEnterExit();
  const p = interpolate(frame, [6, 30], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const underline = interpolate(frame, [24, 36], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <Stage top={top}>
      <div
        style={{
          ...cardStyle,
          padding: `20px ${PAD_X}px 26px`,
          opacity: Math.min(enter * 1.4, 1) * exit,
          transform: `scale(${0.7 + 0.3 * enter})`,
          textAlign: "center",
        }}
      >
        <div style={{ fontSize: 44, lineHeight: 1.25, whiteSpace: "nowrap" }}>
          {label}
        </div>
        <div style={{ whiteSpace: "nowrap", lineHeight: 1.05 }}>
          <span style={{ fontSize: 150, fontVariantNumeric: "tabular-nums" }}>
            {countUp(value, p)}
          </span>
          {suffix ? <span style={{ fontSize: 64 }}>{suffix}</span> : null}
        </div>
        <div
          style={{
            margin: "8px auto 0",
            height: 12,
            width: `${underline * 70}%`,
            borderRadius: 6,
            background: YELLOW,
          }}
        />
      </div>
    </Stage>
  );
};
