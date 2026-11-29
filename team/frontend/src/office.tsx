import { memo, useEffect, useRef, useState } from "react";

type Developer = { id: string; name: string; appearance?: number | null };
type Pose = "idle" | "walk" | "type" | "coffee" | "rest" | "cheer";
type Direction = "left" | "right" | "front" | "back";
type Point = readonly [number, number];

const looks = [
  ["#50332e", "#f3bd8d", "#3f8b7b", 0],
  ["#372f40", "#e6a679", "#a85761", 1],
  ["#936139", "#ffcc9e", "#467396", 0],
  ["#47312a", "#b97a57", "#e0a450", 2],
  ["#664234", "#efb488", "#715c8e", 1],
  ["#463735", "#cc8d68", "#627f49", 0],
  ["#533830", "#ffca98", "#b35644", 2],
  ["#695447", "#df9c76", "#376971", 1],
] as const;

function appearanceFor(person: Developer) {
  let seed = 0;
  for (const char of person.id) seed = (seed * 31 + char.charCodeAt(0)) >>> 0;
  return person.appearance ?? seed % looks.length;
}

const Sprite = memo(function Sprite({ index, pose = "idle", direction = "front", frame = 0 }: {
  index: number; pose?: Pose; direction?: Direction; frame?: number;
}) {
  const sprite = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = sprite.current?.getContext("2d");
    if (!ctx) return;
    const [hair, skin, shirt, cut] = looks[index] ?? looks[0];
    const outline = "#493b36";
    const side = direction === "left" || direction === "right";
    const back = direction === "back";
    const stride = pose === "walk" ? [0, 2, 0, -2][frame % 4] : 0;
    const rise = pose === "walk" && stride !== 0 ? 1 : 0;
    const seated = pose === "rest" || pose === "type";
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, 28, 32);
    const pixel = (x: number, y: number, w: number, h: number, fill: string) => {
      ctx.fillStyle = fill;
      ctx.fillRect(x, y, w, h);
    };

    pixel(7, 30, 14, 1, "#65452d65");
    pixel(9, 29, 10, 3, "#65452d45");
    if (direction === "left") ctx.setTransform(-1, 0, 0, 1, 28, 0);
    ctx.translate(0, (seated ? 3 : 0) - rise);

    const footY = seated ? 27 : 29;
    for (const [foot, swing] of [[10, stride], [15, -stride]]) {
      const x = side ? foot + swing : foot;
      const lift = !side && swing > 0 ? 1 : 0;
      pixel(x, footY - 5 - lift, 4, 6, "#525563");
      pixel(x - 1, footY - lift, side ? 6 : 5, 2, outline);
      pixel(x, footY - lift, 3, 1, "#887064");
    }

    pixel(9, 17, 10, 9, outline);
    pixel(10, 18, 8, 7, shirt);
    pixel(10, 23, 8, 2, "#2929212c");
    pixel(11, 18, 5, 1, "#fff2b666");

    const reaching = pose === "type";
    const raised = pose === "cheer";
    const leftArm = raised ? 12 : reaching ? 13 + frame % 2 : 19 + stride / 2;
    const rightArm = raised ? 12 : reaching ? 14 - frame % 2 : pose === "coffee" && frame < 2 ? 15 : 19 - stride / 2;
    for (const [x, y] of [[7, leftArm], [18, rightArm]]) {
      pixel(x, y, 3, 6, outline);
      pixel(x + 1, y + 1, 2, 4, shirt);
      pixel(x + 1, reaching || raised ? y : y + 4, 2, 2, skin);
    }

    const headY = pose === "rest" ? 2 : 0;
    pixel(9, 6 + headY, 10, 11, outline);
    pixel(7, 9 + headY, 14, 6, outline);
    pixel(10, 7 + headY, 8, 9, back ? hair : skin);
    pixel(8, 10 + headY, 12, 4, back ? hair : skin);
    pixel(8, 8 + headY, 12, 3, hair);
    pixel(10, 6 + headY, 8, 3, hair);
    pixel(10, 7 + headY, 6, 1, "#ffdb9a55");
    pixel(8, 10 + headY, side ? 4 : 2, cut === 1 ? 6 : 3, hair);
    if (cut === 1 || back) pixel(18, 10 + headY, 2, 6, hair);
    if (cut === 2) {
      pixel(11, 4 + headY, 6, 3, hair);
      pixel(12, 4 + headY, 3, 1, "#ffdb9a55");
    }
    if (back) {
      pixel(9, 9 + headY, 2, 4, "#ffe3a32c");
      pixel(11, 8 + headY, 5, 2, "#ffe3a32c");
      pixel(17, 10 + headY, 2, 5, "#36251d4a");
      pixel(11, 15 + headY, 6, 1, "#36251d4a");
      if (cut !== 1) pixel(12, 16 + headY, 4, 2, skin);
    } else {
      pixel(side ? 17 : 11, 11 + headY, 1, pose === "rest" ? 1 : 2, outline);
      if (!side) pixel(16, 11 + headY, 1, pose === "rest" ? 1 : 2, outline);
      pixel(side ? 18 : 13, 14 + headY, 2, 1, "#b36c56");
    }
    if (pose === "coffee") {
      pixel(19, rightArm + 2, 4, 4, outline);
      pixel(19, rightArm + 2, 3, 3, "#fff4c9");
    }
  }, [index, direction, pose, frame]);

  return <canvas ref={sprite} className="avatar" width={28} height={32} aria-hidden="true" />;
});

export function Avatar({ person }: { person: Developer }) {
  return <Sprite index={appearanceFor(person)} />;
}

export function AppearancePreview({ index }: { index: number }) {
  return <Sprite index={index} />;
}

const tracks: ReadonlyArray<{ home: Point; aisle: Point; turn: Point; pose: Pose; facing: Direction }> = [
  { home: [20.3, 36.5], aisle: [26, 38], turn: [28, 41], pose: "type", facing: "back" },
  { home: [45, 36.5], aisle: [51, 38], turn: [53, 41], pose: "type", facing: "back" },
  { home: [71.3, 36.5], aisle: [77, 38], turn: [80, 41], pose: "type", facing: "back" },
  { home: [24, 80], aisle: [24, 86], turn: [34, 86], pose: "coffee", facing: "left" },
  { home: [38, 72], aisle: [35, 78], turn: [34, 84], pose: "idle", facing: "front" },
  { home: [54, 96], aisle: [55, 97], turn: [66, 97], pose: "idle", facing: "front" },
  { home: [82, 84], aisle: [89, 87], turn: [89, 96], pose: "rest", facing: "left" },
  { home: [13, 95], aisle: [13, 90], turn: [21, 90], pose: "idle", facing: "front" },
];

function scene(track: typeof tracks[number], time: number, celebrate: boolean) {
  const { home, aisle, turn, pose, facing } = track;
  const paths = [home, aisle, turn, aisle, home];
  const travel = 6000;
  if (time >= travel) {
    return { x: home[0], y: home[1], pose: celebrate ? "cheer" as const : pose, direction: celebrate ? "front" as const : facing };
  }
  const segment = Math.floor(time / (travel / 4));
  const portion = (time % (travel / 4)) / (travel / 4);
  const [x, y] = paths[segment];
  const dx = paths[segment + 1][0] - x;
  const dy = paths[segment + 1][1] - y;
  const direction = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "front" : "back");
  return { x: x + dx * portion, y: y + dy * portion, pose: "walk" as const, direction: direction as Direction };
}

export function Office({ people, selected, celebrations, counts, onSelect }: {
  people: Developer[]; selected: string | null; celebrations: string[]; counts: Map<string, number>;
  onSelect: (id: string) => void;
}) {
  const [elapsed, setElapsed] = useState<number | null>(null);
  const [lineup, setLineup] = useState(() => people.map((person) => person.id));
  const [held, setHeld] = useState<{ id: string; elapsed: number | null } | null>(null);
  useEffect(() => {
    setLineup((current) => {
      const active = new Set(people.map((person) => person.id));
      const retained = current.filter((id) => active.delete(id));
      return [...retained, ...active];
    });
  }, [people]);
  useEffect(() => {
    if (!people.length) return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    let timer: number | undefined;
    let elapsedTime = 0;
    function syncClock() {
      window.clearInterval(timer);
      if (media.matches) setElapsed(null);
      else if (!document.hidden) {
        setElapsed(elapsedTime);
        timer = window.setInterval(() => {
          elapsedTime += 125;
          setElapsed(elapsedTime);
        }, 125);
      }
    }
    syncClock();
    media.addEventListener("change", syncClock);
    document.addEventListener("visibilitychange", syncClock);
    return () => {
      window.clearInterval(timer);
      media.removeEventListener("change", syncClock);
      document.removeEventListener("visibilitychange", syncClock);
    };
  }, [people.length]);

  const byId = new Map(people.map((person) => [person.id, person]));
  return <div className="office" aria-label="발행 이력을 재현하는 사무실">
    {lineup.slice(0, tracks.length).map((id, index) => {
      const person = byId.get(id);
      if (!person) return null;
      const celebrate = celebrations.includes(person.id);
      const track = tracks[index];
      const actorTime = elapsed !== null && held?.id === person.id ? held.elapsed : elapsed;
      const poseTime = actorTime === null ? 6000 : (actorTime + index * 2100) % 14500;
      const { x, y, pose, direction } = scene(track, poseTime, celebrate);
      const frame = pose === "walk" || pose === "type" || pose === "coffee" ? Math.floor((actorTime ?? 0) / 125) % 4 : 0;
      const count = counts.get(person.id) ?? 0;
      return <button type="button" className="actor" key={person.id} data-activity={pose}
        aria-pressed={selected === person.id} style={{ left: x + "%", top: y + "%", zIndex: 1 + Math.round(y) }}
        onClick={() => onSelect(person.id)}
        onFocus={() => setHeld({ id: person.id, elapsed })} onBlur={() => setHeld(null)}>
        <span className="label">{person.name}<small>오늘 {count}건</small></span>
        <Sprite index={appearanceFor(person)} pose={pose} direction={direction} frame={frame} />
        {celebrate && <span aria-hidden="true" className="office-spark" />}
      </button>;
    })}
  </div>;
}
