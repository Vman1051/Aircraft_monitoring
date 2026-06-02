import { labelFor } from "../lib/format";
import type { Severity } from "../types";

export function Pill({ severity }: { severity: Severity }) {
  return <span className={`pill pill-${severity}`}>{labelFor(severity)}</span>;
}
