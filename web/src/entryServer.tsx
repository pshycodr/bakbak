import { renderToString } from "react-dom/server";

import { HomePage } from "@/pages/HomePage";

export function renderPage(): string {
  return renderToString(<HomePage />);
}
