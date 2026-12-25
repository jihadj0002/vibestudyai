import { describe, expect, it } from "vitest";

import { buildTopicTree, flattenTopicTree, type TopicNode } from "@/lib/academic";
import type { TopicData } from "@/lib/api";

function row(id: number, title: string, parent: number | null, position = 0): TopicData {
  return {
    id,
    parent,
    title,
    description: "",
    position,
    status: "not_started",
    confidence: 0,
    updated_by: "",
    prerequisites: [],
  };
}

describe("academic helpers", () => {
  it("builds a nested tree from flat rows ordered by position then id", () => {
    const rows = [
      row(1, "03. Root Finding Methods", null, 3),
      row(2, "01. Introduction", null, 1),
      row(3, "Newton-Raphson Method", 1, 3),
      row(4, "Bisection Method", 1, 1),
      row(5, "False Position Method", 1, 2),
      row(6, "02. Error Analysis", null, 2),
    ];
    const tree = buildTopicTree(rows);
    expect(tree.map((n) => n.title)).toEqual([
      "01. Introduction",
      "02. Error Analysis",
      "03. Root Finding Methods",
    ]);
    const rootFinding = tree[2];
    expect(rootFinding.children.map((n) => n.title)).toEqual([
      "Bisection Method",
      "False Position Method",
      "Newton-Raphson Method",
    ]);
    expect(flattenTopicTree(tree).map((n) => n.id)).toEqual([2, 6, 1, 4, 5, 3]);
  });

  it("treats orphaned rows as roots and does not mutate input", () => {
    const rows = [row(1, "Child", 999)];
    const tree = buildTopicTree(rows);
    expect(tree).toHaveLength(1);
    expect(rows[0]).not.toHaveProperty("children");
  });

  it("nesting helper type is assignable", () => {
    const tree: TopicNode[] = buildTopicTree([]);
    expect(tree).toEqual([]);
  });
});
