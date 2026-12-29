import { describe, expect, it } from "vitest";
import { unauthenticatedDestination } from "./workspace-gate";

describe("unauthenticatedDestination", () => {
  it("sends a private root request to sign-in without a redirect loop", () => {
    expect(unauthenticatedDestination("/")).toBe("/signin?callbackUrl=%2F");
  });

  it("preserves protected deep links through sign in", () => {
    expect(unauthenticatedDestination("/contracts/demo-msa")).toBe(
      "/signin?callbackUrl=%2Fcontracts%2Fdemo-msa",
    );
  });
});
