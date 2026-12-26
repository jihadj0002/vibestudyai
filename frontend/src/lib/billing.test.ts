import { describe, expect, it } from "vitest";

import { conversationQueryString } from "@/lib/api";
import { formatBdt, formatCredits, formatDateTime, formatUsd, toNumber } from "@/lib/billing";

describe("billing formatting", () => {
  it("parses decimal strings safely", () => {
    expect(toNumber("12.500000")).toBe(12.5);
    expect(toNumber("")).toBe(0);
    expect(toNumber(null)).toBe(0);
    expect(toNumber("not-a-number")).toBe(0);
  });

  it("formats credits, USD and BDT", () => {
    expect(formatCredits("1234.5678")).toBe("1,234.57");
    expect(formatCredits("5.000000", 4)).toBe("5");
    expect(formatUsd("0.0012345", 4)).toBe("$0.0012");
    expect(formatBdt("499.00")).toBe("৳499");
  });

  it("formats dates and handles empty/invalid values", () => {
    expect(formatDateTime(null)).toBe("—");
    expect(formatDateTime("not-a-date")).toBe("not-a-date");
    expect(formatDateTime("2026-12-27T10:00:00Z")).not.toBe("—");
  });
});

describe("conversationQueryString", () => {
  it("serializes search, folder, course and topic filters", () => {
    expect(conversationQueryString({})).toBe("");
    expect(conversationQueryString({ q: "  newton ", folder: "unfiled" })).toBe(
      "?q=newton&folder=unfiled",
    );
    expect(conversationQueryString({ folder: 4, course: 2, topic: 9 })).toBe(
      "?folder=4&course=2&topic=9",
    );
  });
});
