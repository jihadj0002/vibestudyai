import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Markdown } from "@/components/chat/Markdown";

describe("Markdown", () => {
  it("renders headings, GFM tables, highlighted code and KaTeX maths", () => {
    const content = `# Worked example

Inline $a^2 + b^2 = c^2$ and display:

$$
\\int_0^1 x^2 \\, dx = \\frac{1}{3}
$$

| Step | Value |
| --- | --- |
| Integrate | $x^3/3$ |

\`\`\`python
print('hi')
\`\`\`
`;
    const { container } = render(<Markdown content={content} />);

    expect(screen.getByRole("heading", { name: "Worked example" })).toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByText("Integrate")).toBeInTheDocument();

    const pre = container.querySelector("pre");
    expect(pre).not.toBeNull();
    expect(pre?.textContent).toContain("print('hi')");
    expect(container.querySelector(".hljs")).not.toBeNull();

    expect(container.querySelector(".katex")).not.toBeNull();
    expect(container.querySelector(".katex-display")).not.toBeNull();
    expect(container.textContent).not.toContain("$a^2");
  });
});
