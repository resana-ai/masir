import { RefineFor } from "@resana/ui/refine";
import { cookies } from "next/headers";
import { unstable_rethrow } from "next/navigation";
import type { ComponentProps } from "react";
import { ORG_COOKIE } from "@/lib/constants";
import { copilotContext, copilotUrl } from "@/lib/copilot";
import { getMe } from "@/lib/session";

/** Keep manual editing available when the verified workspace required by /api/copilot/refine is absent. */
export async function WorkspaceRefineFor(props: ComponentProps<typeof RefineFor>) {
  if (!copilotUrl()) return null;
  try {
    const person = await getMe();
    const context = copilotContext(person?.org_id, person?.orgs);
    if (!context) return null;
    const choice = (await cookies()).get(ORG_COOKIE)?.value;
    if (choice !== undefined && choice !== context.org) return null;
  } catch (error) {
    unstable_rethrow(error);
    return null;
  }
  return <RefineFor {...props} />;
}
