import React from "react";
import { AbsoluteFill, Easing, Sequence, interpolate, spring, useCurrentFrame } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { z } from "zod";
import { Icon } from "./Icon";
import { CtaSticker } from "../overlays/CtaSticker";

// Lớp hiệu ứng "Claude làm": MỘT composition trong suốt dài bằng cả video, scripts/claude_dung.py truyền danh sách thẻ.
// Vùng dùng được khi thạc sĩ ngồi nói (đo 30/12/2026): trên đầu 5–21 %, hai bên đầu rộng ~310 px, ngực 55–72 %; phụ đề ở ~78 %.
const { fontFamily: F } = loadFont("normal", { weights: ["800"], subsets: ["vietnamese", "latin"] });
const NAVY = "#051B3A", VANG = "#FFC107", KEM = "#FFF8E1", XANH = "#1E9E5A", DO = "#E23D3D", FPS = 30;

export const lopSchema = z.object({ durationSec: z.number(), the: z.array(z.any()) });
type O = Record<string, any>;
const kep = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const lx = (f: number, tre = 0, d = 12, s = 170) => spring({ frame: f - tre, fps: FPS, config: { damping: d, stiffness: s, mass: 0.7 } });
const tl = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], { ...kep, easing: Easing.inOut(Easing.cubic) });

const The: React.FC<{ D: number; top?: number; vien?: string; children: React.ReactNode }> = ({ D, top = 5.5, vien, children }) => {
  const f = useCurrentFrame(), e = lx(f), ra = tl(f, D - 9, D - 1);
  return (
    <div style={{ position: "absolute", top: `${top}%`, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div style={{ background: "#fff", borderRadius: 34, padding: "26px 36px", maxWidth: 1000, boxSizing: "border-box", color: NAVY,
        border: vien ? `7px solid ${vien}` : undefined, boxShadow: "0 16px 44px rgba(5,27,58,0.30)",
        opacity: Math.min(1, e * 1.5) * (1 - ra), transform: `translateY(${(1 - e) * -90 - ra * 50}px) scale(${0.85 + 0.15 * e})` }}>
        {children}
      </div>
    </div>
  );
};

/** Chữ từng dòng trượt vào; dòng cuối có vệt bút dạ vàng quét ngang. */
const Chu: React.FC<{ dong: string[]; co: number; tre?: number; canh?: "left" | "center"; to?: string }> = ({ dong, co, tre = 4, canh = "left", to = VANG }) => {
  const f = useCurrentFrame();
  return (
    <div style={{ textAlign: canh }}>
      {dong.map((d, i) => {
        const a = tl(f, tre + i * 4, tre + 9 + i * 4), cuoi = i === dong.length - 1;
        return (
          <div key={i} style={{ fontSize: co, lineHeight: 1.22, whiteSpace: "nowrap", opacity: a, transform: `translateX(${(1 - a) * 40}px)` }}>
            <span style={{ position: "relative", display: "inline-block", padding: "0 8px", margin: "0 -8px" }}>
              {cuoi ? <span style={{ position: "absolute", left: 0, bottom: "8%", height: "40%", borderRadius: 8, background: to, opacity: 0.75, width: `${tl(f, tre + 14, tre + 28) * 100}%` }} /> : null}
              <span style={{ position: "relative" }}>{d}</span>
            </span>
          </div>
        );
      })}
    </div>
  );
};

const O_Icon: React.FC<{ ten: string; co?: number; nen?: string; mau?: string; tre?: number }> = ({ ten, co = 132, nen = NAVY, mau = VANG, tre = 3 }) => {
  const f = useCurrentFrame(), e = lx(f, tre, 9);
  return (
    <div style={{ width: co, height: co, flexShrink: 0, borderRadius: co * 0.28, background: nen, display: "flex", alignItems: "center", justifyContent: "center",
      transform: `scale(${e}) rotate(${(1 - e) * -30 + Math.sin(f / 9) * 2.5}deg)` }}>
      <Icon ten={ten} co={co * 0.64} mau={mau} p={tl(f, tre + 4, tre + 24)} />
    </div>
  );
};

/** Bước 1/3: số to trong vòng tiến độ, biểu tượng, chữ, chấm tiến độ. */
const Buoc: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), R = 62, C = 2 * Math.PI * R, e = lx(f, 3, 8);
  const p = interpolate(tl(f, 8, 28), [0, 1], [(o.so - 1) / o.tong, o.so / o.tong]);
  return (
    <The D={D}>
      <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
        <div style={{ position: "relative", width: 146, height: 146, flexShrink: 0, transform: `scale(${e})` }}>
          <svg width={146} height={146} style={{ position: "absolute", transform: "rotate(-90deg)" }}>
            <circle cx={73} cy={73} r={R} fill={NAVY} stroke="#DCE3EC" strokeWidth={13} />
            <circle cx={73} cy={73} r={R} fill="none" stroke={VANG} strokeWidth={13} strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - p)} />
          </svg>
          <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 78 }}>{o.so}</div>
        </div>
        <Chu dong={o.dong} co={o.co} tre={6} />
        {o.icon ? <div style={{ flexShrink: 0 }}><Icon ten={o.icon} co={104} mau={NAVY} p={tl(f, 12, 34)} /></div> : null}
      </div>
      <div style={{ display: "flex", gap: 10, marginTop: 18 }}>
        {Array.from({ length: o.tong }, (_, i) => (
          <div key={i} style={{ flex: 1, height: 11, borderRadius: 6, background: "#E3E8EF", overflow: "hidden" }}>
            <div style={{ height: "100%", borderRadius: 6, background: VANG, width: `${i < o.so - 1 ? 100 : i === o.so - 1 ? tl(f, 12, 28) * 100 : 0}%` }} />
          </div>
        ))}
      </div>
    </The>
  );
};

const Y: React.FC<{ o: O; D: number }> = ({ o, D }) => (
  <The D={D}>
    <div style={{ display: "flex", alignItems: "center", gap: 30 }}>
      <O_Icon ten={o.icon} />
      <Chu dong={o.dong} co={o.co} />
    </div>
  </The>
);

const CanhBao: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame();
  return (
    <The D={D} vien={DO}>
      <div style={{ display: "flex", alignItems: "center", gap: 28, transform: `translateX(${f > 6 && f < 22 ? Math.sin(f * 2.1) * 7 : 0}px)` }}>
        <div style={{ transform: `scale(${1 + Math.max(0, Math.sin(f / 5)) * 0.08})` }}><O_Icon ten={o.icon ?? "canh_bao"} nen={DO} mau="#fff" /></div>
        <Chu dong={o.dong} co={o.co} to="#FFC9C9" />
      </div>
    </The>
  );
};

const DungSai: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), tre = Math.round((o.tre ?? 1.2) * FPS);
  const hang = (ten: string, mau: string, chu: string, t: number, gach: boolean) => {
    const a = tl(f, t, t + 9);
    return (
      <div style={{ display: "flex", alignItems: "center", gap: 24, opacity: a, transform: `translateX(${(1 - a) * -60}px)` }}>
        <div style={{ width: 84, height: 84, borderRadius: 42, background: mau, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, transform: `scale(${lx(f, t + 2, 8)})` }}>
          <Icon ten={ten} co={48} mau="#fff" net={8} p={tl(f, t + 5, t + 16)} />
        </div>
        <span style={{ position: "relative", fontSize: o.co ?? 50, whiteSpace: "nowrap", color: gach ? "#5B6675" : NAVY }}>
          {chu}
          {gach ? <span style={{ position: "absolute", left: 0, top: "54%", height: 7, borderRadius: 4, background: DO, width: `${tl(f, t + 14, t + 26) * 100}%` }} /> : null}
        </span>
      </div>
    );
  };
  return (
    <The D={D}>
      <div style={{ display: "flex", flexDirection: "column" }}>
        {hang("x", DO, o.sai, 4, true)}
        {/* thẻ một dòng, tới lúc nói vế "nên" mới nở thêm dòng hai cho khỏi trống */}
        <div style={{ height: tl(f, tre - 4, tre + 5) * 104, display: "flex", flexDirection: "column", justifyContent: "flex-end" }}>{hang("v", XANH, o.dung, 4 + tre, false)}</div>
      </div>
    </The>
  );
};

/** Hai đầu nối nhau; vong = true: vòng luẩn quẩn, mũi tên chạy hai chiều. */
const Noi: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), W = 290, H = 174, mau = o.vong ? DO : VANG;
  const nut = (icon: string, chu: string, t: number) => (
    <div style={{ width: 270, display: "flex", flexDirection: "column", alignItems: "center", gap: 12, opacity: tl(f, t, t + 6) }}>
      <O_Icon ten={icon} tre={t} />
      <span style={{ fontSize: 40, lineHeight: 1.15, textAlign: "center" }}>{chu}</span>
    </div>
  );
  const cung = (y: number, len: boolean) => {
    const q = tl(f, len ? 12 : 20, len ? 28 : 38), d = len ? `M20 78 Q150 ${y} 270 72` : `M280 102 Q150 ${y} 30 108`;
    const day = 0.5 + 0.5 * Math.sin(f / 6 + (len ? 0 : 3));
    return (
      <g>
        <path d={d} fill="none" stroke={mau} strokeWidth={13} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - q} opacity={q > 0.01 ? 0.75 + 0.25 * day : 0} />
        <path d={len ? "M246 40 L278 76 L232 84" : "M54 140 L22 104 L68 96"} fill="none" stroke={mau} strokeWidth={13} strokeLinecap="round" strokeLinejoin="round" opacity={q > 0.95 ? 1 : 0}
          transform={`translate(${(len ? 1 : -1) * day * 6} 0)`} />
      </g>
    );
  };
  return (
    <The D={D} vien={o.vong ? DO : undefined}>
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "center" }}>
        {nut(o.a[0], o.a[1], 2)}
        <svg width={W} height={H} viewBox="0 0 300 180" style={{ marginTop: -14 }}>{cung(-40, true)}{cung(220, false)}</svg>
        {nut(o.b[0], o.b[1], 9)}
      </div>
    </The>
  );
};

/** Nhiều biểu tượng hiện lần lượt đúng lúc đọc tới: muc = [[icon, chữ, giây tính từ đầu thẻ], …] */
const Day: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame();
  return (
    <The D={D}>
      <div style={{ display: "flex", gap: 22, justifyContent: "center" }}>
        {o.muc.map(([ic, chu, s]: [string, string, number], i: number) => {
          const t = Math.round(s * FPS), on = tl(f, t, t + 6);
          return (
            <div key={i} style={{ width: Math.min(250, 900 / o.muc.length), display: "flex", flexDirection: "column", alignItems: "center", gap: 12 }}>
              <div style={{ position: "relative", width: 124, height: 124, borderRadius: 36, background: "#E9EDF3" }}>{on > 0 ? <O_Icon ten={ic} co={124} tre={t} /> : null}</div>
              <span style={{ fontSize: 37, lineHeight: 1.12, textAlign: "center", opacity: on }}>{chu}</span>
            </div>
          );
        })}
      </div>
    </The>
  );
};

/** Con số lớn trong mặt đồng hồ đang chạy. */
const So: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), p = tl(f, 6, 30), R = 88, C = 2 * Math.PI * R;
  const so = String(o.so).replace(/\d+/g, (m) => String(Math.round(Number(m) * p)));
  return (
    <The D={D}>
      <div style={{ display: "flex", alignItems: "center", gap: 34 }}>
        {o.icon ? <O_Icon ten={o.icon} co={180} /> : <svg width={200} height={200} style={{ flexShrink: 0 }}>
          <circle cx={100} cy={100} r={R} fill={KEM} stroke="#E3E8EF" strokeWidth={14} />
          <circle cx={100} cy={100} r={R} fill="none" stroke={VANG} strokeWidth={14} strokeLinecap="round" transform="rotate(-90 100 100)" strokeDasharray={C} strokeDashoffset={C * (1 - tl(f, 6, 40))} />
          <line x1={100} y1={100} x2={100} y2={46} stroke={NAVY} strokeWidth={10} strokeLinecap="round" transform={`rotate(${tl(f, 6, 40) * 360 + f * 0.6} 100 100)`} />
          <line x1={100} y1={100} x2={132} y2={100} stroke={NAVY} strokeWidth={10} strokeLinecap="round" transform={`rotate(${tl(f, 6, 40) * 60} 100 100)`} />
          <circle cx={100} cy={100} r={10} fill={DO} />
        </svg>}
        <div>
          <div style={{ fontSize: 46, whiteSpace: "nowrap", opacity: tl(f, 3, 12) }}>{o.nhan}</div>
          <div style={{ whiteSpace: "nowrap", lineHeight: 1.02 }}><span style={{ fontSize: 136 }}>{so}</span><span style={{ fontSize: 66 }}> {o.duoi}</span></div>
        </div>
      </div>
    </The>
  );
};

/** Nhãn dán nhỏ cạnh đầu (trái / phải), không che mặt. */
const Dan: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), e = lx(f, 0, 9, 190), ra = tl(f, D - 7, D - 1), trai = o.ben !== "phai", h = trai ? -1 : 1;
  return (
    <div style={{ position: "absolute", top: `${o.top ?? 30}%`, [trai ? "left" : "right"]: 14, width: 290, display: "flex", flexDirection: "column", alignItems: "center",
      opacity: Math.min(1, e * 1.6) * (1 - ra), transform: `translate(${(1 - e) * 260 * h}px, ${Math.sin(f / 14) * 7}px) rotate(${h * 4 + Math.sin(f / 18) * 1.5}deg) scale(${0.6 + 0.4 * e - ra * 0.3})` }}>
      <div style={{ width: 164, height: 164, borderRadius: 82, background: "#fff", border: `9px solid ${o.do ? DO : VANG}`, boxSizing: "border-box", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 10px 28px rgba(5,27,58,0.35)" }}>
        <Icon ten={o.icon} co={96} mau={o.do ? DO : NAVY} p={tl(f, 4, 22)} />
      </div>
      <div style={{ marginTop: -14, background: o.do ? DO : NAVY, color: "#fff", borderRadius: 18, padding: "9px 18px", fontSize: o.co ?? 40, lineHeight: 1.12, textAlign: "center", boxShadow: "0 8px 22px rgba(5,27,58,0.35)" }}>
        {o.dong.map((d: string, i: number) => <div key={i} style={{ whiteSpace: "nowrap" }}>{d}</div>)}
      </div>
    </div>
  );
};

/** Vào cảnh minh hoạ: dải màu quét chéo qua chỗ cắt, khung góc vẽ dần, nhãn cảnh ở góc dưới trái. Thẻ bắt đầu sớm 6 khung. */
const Canh: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), SOM = 6, q = tl(f, SOM + 5, SOM + 24), het = D - 6, ra = tl(f, het - 8, het);
  const quet = (t0: number) => [[VANG, 0, 210], ["#FFFFFF", 2, 90], [NAVY, 3, 150]].map(([m, tre, w], i) => {
    const x = interpolate(f, [t0 + (tre as number), t0 + 12 + (tre as number)], [-700, 1700], { ...kep, easing: Easing.inOut(Easing.quad) });
    return <div key={t0 + "-" + i} style={{ position: "absolute", top: -200, height: 2320, width: w as number, left: x, background: m as string, opacity: 0.94, transform: "skewX(-14deg)" }} />;
  });
  const goc = (st: React.CSSProperties, r: number) => (
    <svg width={130} height={130} viewBox="0 0 130 130" style={{ position: "absolute", ...st, transform: `rotate(${r}deg)`, opacity: 1 - ra }}>
      <path d="M8 122 V30 Q8 8 30 8 H122" fill="none" stroke={VANG} strokeWidth={11} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - q} opacity={q > 0.01 ? 1 : 0} />
    </svg>
  );
  const e = lx(f, SOM + 10, 13);
  return (
    <AbsoluteFill>
      {goc({ left: 34, top: 44 }, 0)}{goc({ right: 34, top: 44 }, 90)}{goc({ right: 34, bottom: 44 }, 180)}{goc({ left: 34, bottom: 44 }, 270)}
      {o.dong ? (
        <div style={{ position: "absolute", left: 60, top: "64.5%", display: "flex", alignItems: "center", gap: 18, background: NAVY, color: "#fff", borderRadius: 24, borderLeft: `14px solid ${VANG}`, padding: "16px 28px 16px 20px",
          opacity: Math.min(1, e * 1.5) * (1 - ra), transform: `translateX(${(1 - e) * -420 - ra * 120}px)`, boxShadow: "0 12px 30px rgba(0,0,0,0.35)" }}>
          <Icon ten={o.icon} co={64} mau={VANG} p={tl(f, SOM + 16, SOM + 36)} />
          <span style={{ fontSize: 44, whiteSpace: "nowrap" }}>{o.dong.join(" ")}</span>
        </div>
      ) : null}
      {quet(0)}
    </AbsoluteFill>
  );
};

/** Ô bình luận: chữ tự gõ, bấm gửi. */
const BinhLuan: React.FC<{ o: O; D: number }> = ({ o, D }) => {
  const f = useCurrentFrame(), e = lx(f), ra = tl(f, D - 9, D - 1), go: string = o.go, n = Math.floor(interpolate(f, [22, 22 + Math.max(6, go.length * 3)], [0, go.length], kep));
  const bam = f > 62 ? 1 - 0.14 * Math.max(0, Math.sin(Math.min(Math.PI, (f - 62) / 3))) : 1, da = f > 66;
  return (
    <div style={{ position: "absolute", top: "55.5%", left: 60, right: 60, color: NAVY, opacity: Math.min(1, e * 1.5) * (1 - ra), transform: `translateY(${(1 - e) * 160 + ra * 60}px)` }}>
      <div style={{ display: "inline-flex", alignItems: "center", gap: 18, background: VANG, borderRadius: "28px 28px 0 0", padding: "14px 30px 12px", marginLeft: 26, fontSize: 46 }}>
        <Icon ten={o.icon ?? "giay"} co={58} mau={NAVY} p={tl(f, 6, 26)} />{o.dong.join(" ")}
      </div>
      <div style={{ background: "#fff", borderRadius: 34, padding: "24px 26px", display: "flex", alignItems: "center", gap: 22, boxShadow: "0 16px 44px rgba(5,27,58,0.35)" }}>
        <div style={{ width: 92, height: 92, borderRadius: 46, background: NAVY, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}><Icon ten="nguoi" co={56} mau="#fff" /></div>
        <div style={{ flex: 1, background: "#EEF1F6", borderRadius: 46, height: 92, padding: "0 34px", fontSize: 50, display: "flex", alignItems: "center" }}>
          {n ? go.slice(0, n) : <span style={{ color: "#8A94A3", fontSize: 40 }}>Viết bình luận…</span>}
          {n && f % 20 < 11 ? <span style={{ width: 5, height: 50, background: NAVY, marginLeft: 5 }} /> : null}
        </div>
        <div style={{ width: 92, height: 92, borderRadius: 46, background: da ? XANH : "#2F7BEA", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, transform: `scale(${bam})` }}>
          {da ? <Icon ten="v" co={52} mau="#fff" net={8} p={tl(f, 66, 76)} /> : <svg width={50} height={50} viewBox="0 0 64 64"><path d="M6 8 L60 32 L6 56 L14 34 L38 32 L14 30 Z" fill="#fff" /></svg>}
        </div>
      </div>
    </div>
  );
};

const KIEU: Record<string, React.FC<{ o: O; D: number }>> = { buoc: Buoc, y: Y, canh_bao: CanhBao, dung_sai: DungSai, noi: Noi, day: Day, so: So, dan: Dan, canh: Canh, binh_luan: BinhLuan };

export const ClaudeLop: React.FC<z.infer<typeof lopSchema>> = ({ the }) => (
  <AbsoluteFill style={{ fontFamily: F, fontWeight: 800 }}>
    {the.map((o: O, i: number) => {
      const D = Math.max(2, Math.round(o.dai * FPS)), K = KIEU[o.kieu];
      return (
        <Sequence key={i} from={Math.max(0, Math.round(o.t * FPS))} durationInFrames={D}>
          {o.kieu === "follow" || o.kieu === "like" ? <CtaSticker kind={o.kieu} durationSec={o.dai} top={o.kieu === "like" ? 65 : 67.8} /> : <K o={o} D={D} />}
        </Sequence>
      );
    })}
  </AbsoluteFill>
);
