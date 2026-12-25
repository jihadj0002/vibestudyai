import type { TopicData, TopicStatusKey } from "@/lib/api";

export interface TopicNode extends TopicData {
  children: TopicNode[];
}

export const TOPIC_STATUSES: TopicStatusKey[] = [
  "not_started",
  "learning",
  "practicing",
  "needs_revision",
  "understood",
  "completed",
];

export function buildTopicTree(rows: TopicData[]): TopicNode[] {
  const nodes = new Map<number, TopicNode>();
  for (const row of rows) {
    nodes.set(row.id, { ...row, children: [] });
  }
  const roots: TopicNode[] = [];
  for (const row of rows) {
    const node = nodes.get(row.id)!;
    const parent = row.parent !== null ? nodes.get(row.parent) : undefined;
    if (parent) {
      parent.children.push(node);
    } else {
      roots.push(node);
    }
  }
  const sortLevel = (level: TopicNode[]) => {
    level.sort((a, b) => a.position - b.position || a.id - b.id);
    for (const node of level) sortLevel(node.children);
  };
  sortLevel(roots);
  return roots;
}

export function flattenTopicTree(nodes: TopicNode[]): TopicNode[] {
  const out: TopicNode[] = [];
  for (const node of nodes) {
    out.push(node);
    out.push(...flattenTopicTree(node.children));
  }
  return out;
}
