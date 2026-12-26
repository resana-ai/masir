import { expect, test } from "vitest";
import { originOf } from "./origin-icon";

test("a logo follows the domain itself, never a name somebody put in front of it", () => {
  expect(originOf("telegram")).toBe("telegram");
  expect(originOf("https://t.me/some_channel/12")).toBe("telegram");
  expect(originOf("https://www.linkedin.com/jobs/view/1")).toBe("linkedin");
  expect(originOf("quera.org")).toBe("quera");
  expect(originOf("https://telegram.example.com/x")).toBeUndefined();
  expect(originOf("https://example.com/linkedin.com")).toBeUndefined();
  expect(originOf(null)).toBeUndefined();
});
