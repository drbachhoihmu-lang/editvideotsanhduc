import React from "react";
import { spring } from "remotion";
import { z } from "zod";
import { FONT_FIT, INK, Stage, StepBar, YELLOW, cardStyle, useEnterExit } from "./shared";

export const listSchema = z.object({
  title: z.string(),
  titleLines: z.array(z.string()),
  titleSize: z.number(),
  items: z.array(z.string()),
  itemLines: z.array(z.array(z.string())),
  itemSize: z.number(),
  durationSec: z.number(),
  top: z.number(),
  step: z.string(),
});

// Danh sách đánh số: thẻ trượt vào từ trái, từng mục lần lượt hiện ra.
// Khoảng cách khớp với card_height() trong render_ov.py để thẻ lọt giữa cằm và phụ đề.
export const ListV3: React.FC<z.infer<typeof listSchema>> = ({
  title,
  titleLines,
  titleSize,
  items,
  itemLines,
  itemSize,
  top,
  step,
}) => {
  const { frame, fps, enter, exit } = useEnterExit();
  const tLines = titleLines.length ? titleLines : [title];
  const badge = Math.round(itemSize * 1.3);

  return (
    <Stage top={top}>
      <div
        style={{
          ...cardStyle,
          minWidth: 760,
          padding: "12px 36px",
          opacity: Math.min(enter * 1.4, 1) * exit,
          transform: `translateX(${(1 - enter) * -260}px)`,
        }}
      >
        <div style={{ textAlign: "center", marginBottom: 28 }}>
          {tLines.map((l, i) => (
            <div
              key={i}
              style={{ fontSize: titleSize * FONT_FIT, lineHeight: 1.3, whiteSpace: "nowrap" }}
            >
              {l}
            </div>
          ))}
          {step ? <StepBar step={step} delay={8} /> : null}
        </div>
        {items.map((_, i) => {
          const s = spring({
            frame: frame - (8 + i * 7),
            fps,
            config: { damping: 15, stiffness: 180 },
          });
          const lines = itemLines[i]?.length ? itemLines[i] : [items[i]];
          return (
            <div
              key={i}
              style={{
                display: "flex",
                alignItems: "flex-start",
                gap: 20,
                marginBottom: i === items.length - 1 ? 0 : 18,
                opacity: s,
                transform: `translateX(${(1 - s) * 80}px)`,
              }}
            >
              <div
                style={{
                  flex: "0 0 auto",
                  width: badge,
                  height: badge,
                  borderRadius: badge / 2,
                  background: YELLOW,
                  color: INK,
                  fontSize: itemSize * 0.8,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                {i + 1}
              </div>
              <div style={{ fontSize: itemSize * FONT_FIT, lineHeight: 1.3 }}>
                {lines.map((l, j) => (
                  <div key={j} style={{ whiteSpace: "nowrap" }}>
                    {l}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};
