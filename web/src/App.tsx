import { Agentation } from "agentation";
import type { ReactElement } from "react";

import { HomePage } from "@/pages/HomePage";

export function App(): ReactElement {
  return (
    <>
      <HomePage />
      {import.meta.env.DEV && <Agentation />}
    </>
  );
}
