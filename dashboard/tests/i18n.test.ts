import { t } from "@/lib/i18n";

describe("t()", () => {
  it("returns the message for a known key", () => {
    expect(t("auth.submit")).toBe("Sign in");
  });
  it("returns the key when unknown", () => {
    expect(t("nope.missing")).toBe("nope.missing");
  });
});
