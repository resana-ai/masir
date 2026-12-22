import "server-only";
import { cache } from "react";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";

/** The roadmap of the address with its milestones in order, read once per request. */
export const getRoadmap = cache(async (roadmap_id: string) => {
  const roadmap = unwrap(await (await api()).GET("/api/v1/roadmaps/{roadmap_id}", { params: { path: { roadmap_id } } }));
  return { ...roadmap, milestones: (roadmap.milestones ?? []).toSorted((a, b) => a.sequence_order - b.sequence_order) };
});
