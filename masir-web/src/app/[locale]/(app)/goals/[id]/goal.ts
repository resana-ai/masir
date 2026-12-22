import "server-only";
import { cache } from "react";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";

/** The goal of the address, read once per request. */
export const getGoal = cache(async (goal_id: string) => unwrap(await (await api()).GET("/api/v1/goals/{goal_id}", { params: { path: { goal_id } } })));
