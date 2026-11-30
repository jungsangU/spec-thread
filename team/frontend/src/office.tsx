import { memo, useEffect, useRef, useState, type CSSProperties } from "react";

type Developer = { id: string; name: string; appearance?: number | null };
type Pose = "idle" | "walk" | "type" | "coffee" | "rest" | "cheer";
type Direction = "left" | "right" | "front" | "back";
type Point = readonly [number, number];

const sheets = [
  { file: "/office-sprites.webp", matte: true, grounds: [323, 688, 1050, 1424] },
  { file: "/office-sprites-bob.webp", matte: false, grounds: [326, 692, 1053, 1430] },
  { file: "/office-sprites-curls.webp", matte: false, grounds: [326, 692, 1053, 1430] },
] as const;

const appearances = [
  { character: 0, tint: [0, 0, 0] },
  { character: 1, tint: [0, 0, 0] },
  { character: 2, tint: [0, 0, 0] },
  { character: 0, tint: [32, 12, -19] },
  { character: 1, tint: [36, -10, 8] },
  { character: 2, tint: [1, -22, -25] },
  { character: 0, tint: [28, -16, -19] },
  { character: 1, tint: [-12, 11, -14] },
] as const;

const sources = new Map<string, Promise<HTMLImageElement>>();
const atlases = new Map<number, Promise<HTMLCanvasElement>>();

function appearanceAt(index: number) {
  return appearances[index] ?? appearances[0];
}

function atlasFor(index: number) {
  const cached = atlases.get(index);
  if (cached) return cached;
  const { character, tint } = appearanceAt(index);
  const sheet = sheets[character];
  let source = sources.get(sheet.file);
  if (!source) {
    source = new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = reject;
      image.src = sheet.file;
    });
    sources.set(sheet.file, source);
  }

  const processed = source.then((image) => {
    const atlas = document.createElement("canvas");
    atlas.width = image.naturalWidth;
    atlas.height = image.naturalHeight;
    const ctx = atlas.getContext("2d", { willReadFrequently: true })!;
    ctx.drawImage(image, 0, 0);
    if (!sheet.matte && tint.every((value) => value === 0)) return atlas;
    const pixels = ctx.getImageData(0, 0, atlas.width, atlas.height);
    const [red, green, blue] = tint;
    const isJacket = [
      (r: number, g: number, b: number) => r - g >= -4 && r - g <= 21 && g - b > 12 && g - b < 58,
      (r: number, g: number, b: number) => g - r > 8 && b - g > 5,
      (r: number, g: number, b: number) => b - g > 8 && r - g > 10,
    ][character];
    for (let i = 0; i < pixels.data.length; i += 4) {
      const [r, g, b] = [pixels.data[i], pixels.data[i + 1], pixels.data[i + 2]];
      if (sheet.matte) {
        const tone = Math.min(r, g, b);
        const chroma = Math.max(r, g, b) - tone;
        // Remove the neutral matte from this atlas while retaining warm highlights.
        pixels.data[i + 3] = tone > 205 && chroma < 22 ? Math.max(0, (239 - tone) * 7) : 255;
      }
      if (pixels.data[i + 3] && r > 62 && r < 203 && isJacket(r, g, b)) {
        pixels.data[i] = r + red;
        pixels.data[i + 1] = g + green;
        pixels.data[i + 2] = b + blue;
      }
    }
    ctx.putImageData(pixels, 0, 0);
    return atlas;
  });
  atlases.set(index, processed);
  return processed;
}

function appearanceFor(person: Developer) {
  let seed = 0;
  for (const char of person.id) seed = (seed * 31 + char.charCodeAt(0)) >>> 0;
  return person.appearance ?? seed % appearances.length;
}

const Sprite = memo(function Sprite({ index, pose = "idle", direction = "front", frame = 0 }: {
  index: number; pose?: Pose; direction?: Direction; frame?: number;
}) {
  const sprite = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = sprite.current?.getContext("2d");
    if (!ctx) return;
    const cycle = [0, 1, 0, 2][frame % 4];
    const side = direction === "left" || direction === "right";
    let row = side ? 1 : direction === "back" ? 2 : 0;
    let column = pose === "walk" ? cycle : 0;
    if (pose === "cheer") [row, column] = [0, 3];
    if (pose === "coffee") [row, column] = [1, 3];
    // The atlas typing cell is a side view. At these rear-facing desks it
    // leaves the room keyboard showing through the torso; use the rear silhouette.
    if (pose === "type") [row, column] = [2, 0];
    if (pose === "rest") [row, column] = [3, side ? 1 : 0];
    let cancelled = false;
    void atlasFor(index).then((atlas) => {
      if (cancelled) return;
      const cellWidth = atlas.width / 4;
      const x = cellWidth * column;
      const grounds = sheets[appearanceAt(index).character].grounds;
      const ratio = atlas.height / 1448;
      const ground = grounds[row] * ratio;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, 112, 128);
      ctx.imageSmoothingEnabled = true;
      if (direction === "left") ctx.setTransform(-1, 0, 0, 1, 112, 0);
      const lift = pose === "walk" && frame % 2 === 1 ? 2 : 0;
      const shift = 0;
      const top = 10;
      const height = 116;
      ctx.drawImage(atlas, x, Math.max(0, ground - 330 * ratio), cellWidth, 330 * ratio,
        8 + shift, top - lift, 96, height);
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [index, direction, pose, frame]);

  return <canvas ref={sprite} className="avatar" width={112} height={128} aria-hidden="true" />;
});

export function Avatar({ person }: { person: Developer }) {
  return <Sprite index={appearanceFor(person)} />;
}

export function AppearancePreview({ index }: { index: number }) {
  return <Sprite index={index} />;
}

const tracks: ReadonlyArray<{ home: Point; pose: Pose; facing: Direction }> = [
  { home: [20.3, 36.5], pose: "type", facing: "back" },
  { home: [45, 36.5], pose: "type", facing: "back" },
  { home: [71.3, 36.5], pose: "type", facing: "back" },
  { home: [24, 80], pose: "coffee", facing: "left" },
  { home: [38, 72], pose: "idle", facing: "front" },
  { home: [54, 96], pose: "idle", facing: "front" },
  { home: [82, 84], pose: "rest", facing: "left" },
  { home: [13, 95], pose: "idle", facing: "front" },
];


export function Office({ people, selected, celebrations, counts, onSelect }: {
  people: Developer[]; selected: string | null; celebrations: string[]; counts: Map<string, number>;
  onSelect: (id: string) => void;
}) {
  const [lineup, setLineup] = useState(() => people.map((person) => person.id));
  useEffect(() => {
    setLineup((current) => {
      const active = new Set(people.map((person) => person.id));
      const retained = current.filter((id) => active.delete(id));
      return [...retained, ...active];
    });
  }, [people]);

  const byId = new Map(people.map((person) => [person.id, person]));
  return <div className="office" aria-label="발행 이력을 재현하는 사무실">
    {lineup.slice(0, tracks.length).map((id, index) => {
      const person = byId.get(id);
      if (!person) return null;
      const celebrate = celebrations.includes(person.id);
      const track = tracks[index];
      const [x,y]=track.home;
      const pose: Pose=celebrate ? "cheer" : track.pose;
      const direction: Direction=celebrate ? "front" : track.facing;
      const frame=0;
      const count = counts.get(person.id) ?? 0;
      // The chair stays in the room art. Clip the actor only where their lower
      // sprite passes behind the chair, then reveal it sideways into the aisle.
      const chairEdge = track.pose !== "type" ? 0
        : x === track.home[0] ? 100 : Math.max(0, 50 + (track.home[0] + 2.2 - x) * 13);
      const style = { left: x + "%", top: y + "%", zIndex: 1 + Math.round(y),
        "--chair-edge": chairEdge + "%" } as CSSProperties;
      return <button type="button" className="actor" key={person.id} data-activity={pose}
        aria-pressed={selected === person.id} style={style}
        data-behind-chair={chairEdge > 0 ? "true" : undefined}
        onClick={() => onSelect(person.id)}>
        <span className="label">{person.name}<small>오늘 {count}건</small></span>
        <Sprite index={appearanceFor(person)} pose={pose} direction={direction} frame={frame} />
        {celebrate && <span aria-hidden="true" className="office-spark" />}
      </button>;
    })}
  </div>;
}
