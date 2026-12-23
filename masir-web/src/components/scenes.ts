import type { Scene, Solid, Vec3 } from "@resana/ui/iso/engine";
import { bars, block, bubble, keys, papers, person, phone, scene, screen, shield, tiles } from "@resana/ui/iso/kit";

type At = Vec3;

/** A flag on its pole; the cloth is a key of its own. */
const flag = ([x, y, z]: At, height = 44, on = false): Solid[] => [
  { at: [x, y, z], size: [3, 3, height], tone: "ink" },
  { at: [x + 3, y, z + height - 23], size: [32, 3, 22], cut: "front", tone: "tint", key: true, on, poly: [[0, 0], [1, 0.12], [0.72, 0.5], [1, 0.88], [0, 1]] },
];

/** Steps that climb towards the back, the highest first. */
const stairs = ([x, y, z]: At, count: number, [w, d, rise]: At, on: readonly number[]): Solid[] =>
  Array.from({ length: count }, (_, i) => ({
    at: [x + i * (w + 2), y, z], size: [w, d, (count - i) * rise], r: 2, key: true, tone: i % 2 ? "tint" : "paper", on: on.includes(i),
    marks: [{ on: "front", line: [[w * 0.28, rise * 0.55], [w * 0.45, rise * 0.32], [w * 0.74, rise * 0.78]], when: "on", bold: true }],
  }));

/** A board on a signpost, pointing left or right. */
const sign = ([x, y, z]: At, w: number, left: boolean, on = false): Solid => ({
  at: [x, y, z], size: [w, 5, 20], cut: "front", key: true, group: "sign", on, tone: left ? "tint" : "paper",
  poly: left ? [[0, 0.5], [0.16, 0], [1, 0], [1, 1], [0.16, 1]] : [[0, 0], [0.84, 0], [1, 0.5], [0.84, 1], [0, 1]],
  marks: [{ on: "front", line: [[w * 0.24, 12], [w * 0.74, 12]], bold: true }, { on: "front", line: [[w * 0.24, 7], [w * 0.55, 7]] }],
});

/** Books standing on a shelf, spines to the viewer. */
const books = ([x, y, z]: At, sizes: readonly (readonly [w: number, h: number])[], on: readonly number[] = []): Solid[] => {
  let at = x;
  return sizes.map(([w, h], i) => {
    const book: Solid = {
      at: [at, y, z], size: [w, 17, h], r: 1.5, key: true, tone: (["paper", "tint", "accent"] as const)[i % 3], on: on.includes(i),
      marks: [{ on: "front", line: [[w * 0.3, h * 0.78], [w * 0.7, h * 0.78]] }, { on: "front", line: [[w * 0.3, h * 0.68], [w * 0.7, h * 0.68]] }],
    };
    at += w + 1.5;
    return book;
  });
};

/** A pile of closed books, one key each. */
const pile = ([x, y, z]: At, count: number, w = 46, d = 32): Solid[] =>
  Array.from({ length: count }, (_, i) => ({
    at: [x + (i % 2) * 4, y + (i % 3) * 2, z + i * 9], size: [w - (i % 2) * 6, d - (i % 3) * 3, 8], r: 2, key: true, tone: (["accent", "paper", "tint"] as const)[i % 3],
    marks: [{ on: "front", line: [[4, 4], [w - 14, 4]] }],
  }));

const STAR = Array.from({ length: 10 }, (_, i) => {
  const angle = -Math.PI / 2 + (i * Math.PI) / 5;
  const reach = i % 2 ? 0.5 : 0.21;
  return [0.5 + Math.cos(angle) * reach, 0.5 + Math.sin(angle) * reach] as const;
});

const BELL = [[0.42, 0.06], [0.58, 0.06], [0.62, 0.16], [1, 0.16], [0.94, 0.28], [0.86, 0.4], [0.82, 0.68], [0.7, 0.85], [0.56, 0.91], [0.55, 1], [0.45, 1], [0.44, 0.91], [0.3, 0.85], [0.18, 0.68], [0.14, 0.4], [0.06, 0.28], [0, 0.16], [0.38, 0.16]] as const;

const MOON = [
  ...Array.from({ length: 13 }, (_, i) => {
    const angle = -Math.PI * 0.62 + (i / 12) * Math.PI * 1.24 + Math.PI;
    return [0.55 + Math.cos(angle) * 0.5, 0.5 + Math.sin(angle) * 0.5] as const;
  }).reverse(),
  ...Array.from({ length: 11 }, (_, i) => {
    const angle = -Math.PI * 0.46 + (i / 10) * Math.PI * 0.92 + Math.PI;
    return [0.84 + Math.cos(angle) * 0.46, 0.5 + Math.sin(angle) * 0.46] as const;
  }),
].reverse();

/** A piece of road with its middle line. */
const road = (at: At, w: number, d: number): Solid => ({
  at, size: [w, d, 3], r: 1, tone: "depth",
  marks: [{ line: w > d ? [[4, d / 2], [w - 4, d / 2]] : [[w / 2, 4], [w / 2, d - 4]], dash: true }],
});

const stop = ([x, y]: readonly [number, number], on = false): Solid => ({
  at: [x - 15, y - 15, 0], size: [30, 30, 11], round: true, key: true, tone: "tint", on,
  marks: [{ circle: [15, 15, 9] }, { line: [[10, 16], [14, 20], [21, 11]], when: "on", bold: true }],
});

/** Masir's isometric scenes. Every section shows what is done there. */
export const scenes = {
  /** From today's skills up the steps to the flag, one week at a time. */
  home: scene(
    [
      { id: "goal", pin: [40, 44, 142], solids: flag([32, 44, 90], 48, true) },
      { id: "path", pin: [70, 46, 76], solids: [...stairs([20, 24, 0], 5, [25, 44, 18], [3, 4]), ...person([170, 34, 0], 1, true)] },
      { id: "skills", pin: [56, 134, 16], solids: [block([20, 100, 0], [78, 74, 5], { r: 8 }), ...tiles([27, 107, 5], 3, 3, [18, 17], { on: [0, 1, 3], height: 8 })] },
      { id: "week", pin: [160, 132, 80], solids: [...screen([122, 126, 0], 80, 74), ...keys([130, 135, 9], 4, 3, [12, 11], { gap: 5, on: [0, 1, 5] })] },
    ],
    [[[59, 98, 0], [59, 84, 0], [181, 84, 0], [181, 62, 0]], [[100, 140, 0], [112, 140, 0], [112, 84, 0], [160, 84, 0], [160, 122, 0]]],
  ),
  /** A signpost of roles, what each one asks for and how often. */
  roles: scene(
    [
      {
        id: "roles", pin: [58, 68, 132],
        solids: [
          block([44, 52, 0], [26, 26, 6], { round: true, tone: "accent" }), block([54, 62, 6], [6, 5, 116], { r: 1, tone: "ink" }),
          sign([40, 67, 92], 76, false, true), sign([10, 67, 64], 72, true), sign([44, 67, 36], 68, false),
        ],
      },
      { id: "market", pin: [178, 40, 86], solids: bars([132, 30, 0], [24, 44, 60, 78], 15, 5, [2]) },
      {
        id: "needs", pin: [160, 120, 88],
        solids: [
          { at: [126, 118, 0], size: [72, 7, 84], cut: "front", r: 6, marks: [40, 56, 72, 24].map((v) => ({ on: "front", line: [[26, v - 4], [v % 3 ? 62 : 52, v - 4]], bold: true })) },
          block([150, 117, 78], [24, 10, 10], { tone: "accent", r: 2 }),
          ...keys([134, 125, 14], 1, 4, [11, 11], { on: [0, 1] }),
        ],
      },
      { id: "you", pin: [48, 134, 44], solids: person([36, 122, 0], 1.15) },
    ],
    [[[64, 134, 0], [112, 134, 0], [112, 92, 0], [70, 92, 0]], [[112, 92, 0], [160, 92, 0], [160, 50, 0]]],
  ),
  /** The target, how close it is and the hours of a week. */
  goals: scene(
    [
      {
        id: "target", pin: [70, 60, 104],
        solids: [
          block([34, 34, 0], [10, 12, 30], { tone: "ink", r: 1 }), block([96, 34, 0], [10, 12, 30], { tone: "ink", r: 1 }),
          { at: [24, 36, 8], size: [92, 8, 92], cut: "front", round: true, tone: "accent" },
          { at: [36, 44, 20], size: [68, 4, 68], cut: "front", round: true, tone: "paper", key: true },
          { at: [48, 48, 32], size: [44, 4, 44], cut: "front", round: true, tone: "tint", key: true },
          { at: [60, 52, 44], size: [20, 4, 20], cut: "front", round: true, tone: "ink", key: true, on: true },
          { at: [68, 56, 52], size: [4, 44, 4], r: 1, tone: "paper", key: true },
          { at: [65, 92, 53], size: [10, 12, 2], r: 0, tone: "accent" },
        ],
      },
      {
        id: "ready", pin: [170, 46, 86],
        solids: Array.from({ length: 5 }, (_, i): Solid => ({ at: [148, 32, i * 15], size: [46, 34, 13], r: 5, key: true, on: i < 3, tone: i < 3 ? "tint" : "paper" })),
      },
      {
        id: "hours", pin: [166, 134, 78],
        solids: [
          block([140, 128, 0], [10, 12, 10], { tone: "ink", r: 1 }), block([174, 128, 0], [10, 12, 10], { tone: "ink", r: 1 }),
          {
            at: [130, 130, 6], size: [64, 9, 64], cut: "front", round: true, key: true,
            marks: [
              { on: "front", circle: [32, 32, 25], fill: "tint" }, { on: "front", circle: [32, 32, 2.5], fill: "ink" },
              { on: "front", line: [[32, 32], [32, 50]], bold: true }, { on: "front", line: [[32, 32], [44, 26]], bold: true },
            ],
          },
        ],
      },
      { id: "next", pin: [52, 140, 26], solids: papers([24, 116, 0], 56, 58, 3) },
    ],
    [[[84, 146, 0], [108, 146, 0], [108, 98, 0], [170, 98, 0], [170, 70, 0]]],
  ),
  /** What one knows, as columns by level, and the pieces still missing. */
  skills: scene(
    [
      {
        id: "mine", pin: [36, 100, 30],
        solids: [
          block([20, 26, 0], [104, 104, 6], { r: 8 }),
          ...[34, 26, 12, 26, 18, 0, 10, 0, 0].flatMap((h, i): Solid[] =>
            h ? [{ at: [28 + (i % 3) * 31, 34 + Math.floor(i / 3) * 31, 6], size: [26, 26, h], r: 4, key: true, tone: i % 2 ? "paper" : "tint", on: h > 25 }] : []),
        ],
      },
      {
        id: "missing", pin: [106, 112, 56], float: 3,
        solids: [[90, 65, 26], [59, 96, 20], [90, 96, 30]].map(([x, y, z], i): Solid => ({ at: [x!, y!, z!], size: [26, 26, 14], r: 4, key: true, tone: i === 1 ? "accent" : "paper" })),
      },
      { id: "proof", pin: [178, 44, 80], solids: [block([146, 30, 0], [60, 22, 8], { tone: "accent", r: 6 }), ...shield([150, 36, 8], 52, 64)] },
      {
        id: "level", pin: [176, 130, 60],
        solids: [[0, 10], [1, 22], [2, 34], [3, 46]].map(([i, h]): Solid => ({ at: [142 + i! * 17, 112, 0], size: [15, 46, h!], r: 2, key: true, group: "level", tone: "tint", on: i === 1 })),
      },
    ],
    [[[136, 148, 0], [72, 148, 0], [72, 136, 0]], [[176, 60, 0], [176, 84, 0], [130, 84, 0]]],
  ),
  /** A road with stops: books on the way, a project beside it and a flag at the end. */
  roadmap: scene(
    [
      {
        id: "stops", pin: [166, 34, 24],
        solids: [
          road([34, 27, 0], 132, 14), road([159, 41, 0], 14, 46), road([42, 87, 0], 131, 14), road([42, 101, 0], 14, 48), road([42, 149, 0], 134, 14),
          stop([34, 34], true), stop([100, 34], true), stop([166, 34], true), stop([166, 94]), stop([100, 94]), stop([49, 94]), stop([49, 156]), stop([112, 156]),
        ].map((solid, i) => (i > 4 ? { ...solid, at: [solid.at[0], solid.at[1], 3] as Vec3 } : solid)),
      },
      { id: "books", pin: [50, 76, 40], solids: pile([56, 50, 0], 3, 50, 26) },
      { id: "project", pin: [118, 122, 52], solids: [...screen([124, 118, 0], 62, 46), ...keys([131, 127, 7], 3, 1, [12, 12], { on: [0], tick: false })] },
      { id: "finish", pin: [186, 156, 56], solids: [stop([184, 156]), ...flag([182, 154, 11], 46, true)] },
    ],
    [[[34, 34, 14], [166, 34, 14], [166, 94, 14], [49, 94, 14], [49, 156, 14], [168, 156, 14]]],
  ),
  /** Seven days with their tasks, a busy week put aside and a word about how it went. */
  week: scene(
    [
      {
        id: "days", pin: [180, 50, 30],
        solids: [
          block([16, 24, 0], [190, 82, 5], { r: 8 }),
          ...[3, 2, 3, 1, 2, 3, 0].flatMap((count, day): Solid[] => [
            { at: [24 + day * 25.5, 30, 5], size: [21, 5, 16], cut: "front", r: 2, tone: day === 3 ? "ink" : "accent" },
            ...Array.from({ length: count }, (_, i): Solid => ({ at: [24 + day * 25.5, 40 + i * 21, 5], size: [21, 17, 7 + ((day + i) % 3) * 4], r: 3, key: true, tone: i % 2 ? "paper" : "tint", on: day < 2 || (day === 2 && i === 0) })),
          ]),
        ],
      },
      {
        id: "busy", pin: [60, 146, 54],
        solids: [
          { at: [34, 134, 0], size: [58, 24, 40], r: 5, key: true, tone: "tint", marks: [{ on: "front", line: [[14, 0], [14, 40]] }, { on: "front", line: [[44, 0], [44, 40]] }] },
          { at: [52, 143, 40], size: [22, 5, 11], cut: "front", tone: "ink", poly: [[0, 0], [0.2, 0], [0.2, 0.62], [0.8, 0.62], [0.8, 0], [1, 0], [1, 1], [0, 1]] },
        ],
      },
      { id: "review", pin: [160, 132, 68], float: 2, solids: bubble([124, 130, 8], 78, 56) },
    ],
    [[[62, 128, 0], [62, 118, 0], [162, 118, 0], [162, 126, 0]]],
  ),
  /** Shelves of courses and books, with a rating and a mark for the saved ones. */
  library: scene(
    [
      {
        id: "shelf", pin: [76, 40, 124],
        solids: [
          block([20, 24, 0], [118, 5, 112], { r: 2, tone: "accent" }), block([20, 29, 0], [118, 23, 5], { r: 1 }), block([20, 29, 52], [118, 23, 5], { r: 1 }),
          ...books([26, 32, 5], [[10, 34], [13, 40], [9, 30], [14, 38], [11, 42], [9, 32], [12, 36], [10, 40]], [4]),
          ...books([26, 32, 57], [[12, 38], [10, 32], [13, 42], [9, 36], [14, 34], [10, 42], [12, 30], [9, 38]], [2]),
        ],
      },
      {
        id: "rating", pin: [48, 92, 50],
        solids: Array.from({ length: 5 }, (_, i): Solid => ({ at: [24 + i * 32, 92, 2], size: [29, 6, 29], cut: "front", key: true, on: i < 4, tone: "tint", poly: STAR })),
      },
      {
        id: "saved", pin: [58, 142, 44],
        solids: [
          ...pile([30, 130, 0], 3, 54, 36),
          { at: [48, 138, 26], size: [11, 26, 2], tone: "ink", r: 0, poly: [[0, 0], [1, 0], [1, 1], [0.5, 0.8], [0, 1]] },
        ],
      },
      { id: "learn", pin: [156, 142, 74], solids: [...screen([118, 140, 0], 78, 66), { at: [146, 149, 14], size: [24, 4, 26], cut: "front", key: true, tone: "ink", poly: [[0, 0], [1, 0.5], [0, 1]] }] },
    ],
    [[[98, 150, 0], [112, 150, 0]], [[166, 60, 0], [198, 60, 0], [198, 132, 0]]],
  ),
  /** People on their way together, the code that lets them in and what stays private. */
  cohorts: scene(
    [
      {
        id: "people", pin: [74, 50, 62],
        solids: [
          block([18, 20, 0], [124, 28, 22], { r: 3 }), block([18, 48, 0], [124, 28, 12], { r: 3 }), block([18, 76, 0], [124, 28, 4], { r: 3 }),
          ...[0, 1, 2, 3].flatMap((i) => person([24 + i * 29, 24, 22], 0.85, i === 1)),
          ...[0, 1, 2, 3].flatMap((i) => person([24 + i * 29, 52, 12], 0.85, i === 2)),
          ...[0, 1, 2, 3].flatMap((i) => person([24 + i * 29, 80, 4], 0.85, i === 0 || i === 3)),
        ],
      },
      { id: "code", pin: [66, 134, 82], solids: [...phone([46, 132, 0], 42, 76), ...keys([53, 139, 14], 3, 3, [7, 9], { gap: 3, on: [0, 4, 8], tick: false })] },
      { id: "totals", pin: [182, 40, 84], solids: bars([156, 30, 0], [70, 52, 34], 14, 4, [0]) },
      { id: "private", pin: [156, 138, 78], solids: [block([126, 132, 0], [66, 24, 7], { tone: "accent", r: 6 }), ...shield([132, 138, 7], 54, 64)] },
    ],
    [[[70, 128, 0], [70, 116, 0], [186, 116, 0], [186, 54, 0]]],
  ),
  /** A bell for the week, quiet hours and the calendar that follows. */
  reminders: scene(
    [
      { id: "bell", pin: [70, 60, 116], solids: [block([32, 42, 0], [76, 34, 8], { r: 8, tone: "accent" }), { at: [36, 54, 10], size: [68, 10, 92], cut: "front", key: true, tone: "tint", poly: BELL }] },
      { id: "quiet", pin: [172, 48, 92], float: 2.5, solids: [{ at: [148, 44, 24], size: [48, 9, 60], cut: "front", key: true, tone: "paper", poly: MOON }] },
      { id: "calendar", pin: [70, 140, 16], solids: [block([22, 102, 0], [104, 74, 6], { r: 8 }), ...tiles([30, 109, 6], 5, 3, [15, 15], { gap: 4, on: [2, 7, 12] })] },
      { id: "message", pin: [178, 138, 70], solids: bubble([144, 136, 4], 62, 52, 2) },
    ],
    [[[130, 138, 0], [140, 138, 0], [140, 92, 0], [70, 92, 0], [70, 80, 0]]],
  ),
} satisfies Record<string, Scene>;

export type SceneName = keyof typeof scenes;
