import { IconTile } from "@resana/ui/icon-tile";
import { PlatformIcon, platformOf } from "@resana/ui/platform-icon";
import type { ReactNode } from "react";

const HOSTS: Record<string, string> = { "t.me": "telegram", "telegram.me": "telegram", "ble.ir": "bale" };

/** The service behind a name or an address, by its own domain only: "telegram.example.com" is not Telegram. */
export function originOf(hint: string | null | undefined) {
  if (!hint) return undefined;
  const host = hint.replace(/^https?:\/\//i, "").split(/[/?#:]/, 1)[0]!.toLowerCase().replace(/^www\./, "");
  return platformOf(hint) ?? platformOf(HOSTS[host] ?? (host.includes(".") ? host.split(".").at(-2) : undefined));
}

/** The real logo of the place a record comes from; without one, the sign of what the record is. */
export function OriginIcon({ from, icon, size = 40 }: { from: readonly (string | null | undefined)[]; icon: ReactNode; size?: number }) {
  const name = from.map(originOf).find(Boolean);
  return name ? <PlatformIcon name={name} size={size} /> : <IconTile soft size={size < 36 ? "sm" : "md"}>{icon}</IconTile>;
}
