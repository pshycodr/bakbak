import { useState } from "react";
import type { ReactElement } from "react";

import { useOS } from "@/hooks";
import type { OsId } from "@/types";

const PREVIEW_OPTIONS: Array<{ id: OsId; label: string }> = [
  { id: "linux", label: "Linux" },
  { id: "windows", label: "Windows" },
  { id: "mac", label: "macOS" },
  { id: "phone", label: "Phone" },
];

export function OsPreviewBar(): ReactElement {
  const { setPreviewOs } = useOS();
  const [selected, setSelected] = useState<OsId | null>(null);

  const choose = (next: OsId | null): void => {
    setSelected(next);
    setPreviewOs(next);
  };

  return (
    <div className="ld-ospv" role="group" aria-label="Preview install instructions by OS">
      <span>Preview OS:</span>
      <button type="button" aria-pressed={selected === null} onClick={() => choose(null)}>
        Auto
      </button>
      {PREVIEW_OPTIONS.map((option) => (
        <button
          key={option.id}
          type="button"
          aria-pressed={selected === option.id}
          onClick={() => choose(option.id)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
