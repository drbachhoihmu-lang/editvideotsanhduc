import { Composition, Folder } from "remotion";
import { CountV3, countSchema } from "./overlays/CountV3";
import { CtaSticker, ctaSchema } from "./overlays/CtaSticker";
import { ListV3, listSchema } from "./overlays/ListV3";
import { LowerThird, lowerSchema } from "./overlays/LowerThird";
import { PhraseV3, phraseSchema } from "./overlays/PhraseV3";
import { TitleWindow, titleSchema } from "./overlays/TitleWindow";
import { ClaudeLop, lopSchema } from "./claude/Lop";
import { FPS, HEIGHT, WIDTH, withDuration } from "./overlays/shared";

// Thẻ chữ cho skill ds-video-vertical — scripts/render_ov.py gọi theo id composition,
// truyền props qua --props, render ProRes 4444 có alpha rồi final.py ghép đè lên video.
export const RemotionRoot: React.FC = () => {
  return (
    <Folder name="TheChu">
      <Composition
        id="ClaudeLop"
        component={ClaudeLop}
        schema={lopSchema}
        calculateMetadata={withDuration()}
        durationInFrames={90}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ durationSec: 3, the: [] }}
      />
      <Composition
        id="PhraseV3"
        component={PhraseV3}
        schema={phraseSchema}
        calculateMetadata={withDuration()}
        durationInFrames={90}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          text: "HƯỚNG ĐIỀU TRỊ GẦN NHƯ KHÔNG ĐỔI",
          lines: ["HƯỚNG ĐIỀU TRỊ", "GẦN NHƯ KHÔNG ĐỔI"],
          fontSize: 58,
          durationSec: 3,
          top: 3.5,
          step: "",
        }}
      />
      <Composition
        id="ListV3"
        component={ListV3}
        schema={listSchema}
        calculateMetadata={withDuration()}
        durationInFrames={180}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          title: "3 DẤU HIỆU CẦN ĐI NỘI SOI",
          titleLines: ["3 DẤU HIỆU CẦN ĐI NỘI SOI"],
          titleSize: 46,
          items: ["ĐI NGOÀI PHÂN ĐEN", "SỤT CÂN KHÔNG RÕ LÝ DO", "NUỐT NGHẸN KÉO DÀI"],
          itemLines: [["ĐI NGOÀI PHÂN ĐEN"], ["SỤT CÂN KHÔNG RÕ LÝ DO"], ["NUỐT NGHẸN KÉO DÀI"]],
          itemSize: 42,
          durationSec: 6,
          top: 45,
          step: "",
        }}
      />
      <Composition
        id="CountV3"
        component={CountV3}
        schema={countSchema}
        calculateMetadata={withDuration()}
        durationInFrames={90}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          label: "NHỊN ĐÓI TRƯỚC NỘI SOI",
          value: 6,
          suffix: " GIỜ",
          durationSec: 3,
          top: 10,
        }}
      />
      <Composition
        id="LowerThird"
        component={LowerThird}
        schema={lowerSchema}
        calculateMetadata={withDuration()}
        durationInFrames={210}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          name: "BS.CKI NGUYỄN BÁCH HỘI",
          title: "Trung tâm Tiêu hóa\nBệnh viện Ung bướu Hưng Việt",
          durationSec: 7,
          top: 72,
        }}
      />
      <Composition
        id="TitleWindow"
        component={TitleWindow}
        schema={titleSchema}
        calculateMetadata={withDuration()}
        durationInFrames={76}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{
          lines: ["4 LOẠI THỊT NẰM", "TRONG DANH SÁCH", "ĐEN CỦA DẠ DÀY"],
          fontSize: 83,
          durationSec: 2.53,
          cover: true,
        }}
      />
      <Composition
        id="CtaSticker"
        component={CtaSticker}
        schema={ctaSchema}
        calculateMetadata={withDuration()}
        durationInFrames={105}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ kind: "like", durationSec: 3.5, top: 65 }}
      />
    </Folder>
  );
};
