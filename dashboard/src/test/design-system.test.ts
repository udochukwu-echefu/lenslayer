import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

describe("LensLayer design-system policies", () => {
  it("does not reintroduce unreadable 8-11px text", () => {
    const css = fs.readFileSync(path.resolve(process.cwd(), "src/app/globals.css"), "utf8");
    expect(css).not.toMatch(/font-size:\s*(?:8|9|10|11)px/);
  });

  it("keeps primary controls at least 44px", () => {
    const css = fs.readFileSync(path.resolve(process.cwd(), "src/app/globals.css"), "utf8");
    expect(css).toContain(".button {\n  min-height: 44px");
    expect(css).toContain(".icon-button { width: 44px; height: 44px");
  });

  it("bounds long notification feeds with internal scrolling", () => {
    const css = fs.readFileSync(path.resolve(process.cwd(), "src/app/globals.css"), "utf8");
    expect(css).toMatch(/\.notification-scroll\s*\{[^}]*max-height:[^}]*overflow-y:\s*auto/);
  });
});
