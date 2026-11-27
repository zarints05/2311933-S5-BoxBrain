// Turns the answer of a "many at once" action into one sentence for a message.
// Example: "2 banned. Skipped #5: Admins can't be banned"

import type { ManyResult } from "../../types"

export function manyResultText(result: ManyResult, verb: string): string {
  const skipped = result.skipped.map((s) => `#${s.id}: ${s.reason}`).join("; ")
  return `${result.done.length} ${verb}.` + (skipped ? ` Skipped ${skipped}` : "")
}
