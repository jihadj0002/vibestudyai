import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { I18nProvider, useI18n } from "@/i18n";

function Probe() {
  const { lang, toggleLang, t } = useI18n();
  return (
    <button onClick={toggleLang}>
      {lang}:{t.nav.chat}
    </button>
  );
}

describe("i18n", () => {
  it("switches between English and Bengali", () => {
    localStorage.clear();
    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );
    const button = screen.getByRole("button");
    expect(button).toHaveTextContent("en:Chat");
    fireEvent.click(button);
    expect(button).toHaveTextContent("bn:চ্যাট");
  });
});
