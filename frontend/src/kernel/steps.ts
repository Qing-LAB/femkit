// Steps under their headings (api.md § 3: "a heading is said once, above the steps after it that share
// it, and the steps are numbered on across headings"): a list of steps split once, by that one rule,
// for every element that shows steps — a plan's, and a run's as they go.

/** One heading and the steps after it that share it — none for steps that stand alone — with the
 *  number its first step has in the whole list. */
export interface Beneath<T> { under: string | null; first: number; steps: T[] }

/** ``steps`` in their order, each run of steps that share a heading together; ``under`` reads the
 *  heading a step stands under. */
export function beneath<T>(steps: T[], under: (step: T) => string | null | undefined): Beneath<T>[] {
  const out: Beneath<T>[] = [];
  steps.forEach((step, i) => {
    const heading = under(step) ?? null;
    const last = out[out.length - 1];
    if (last && last.under === heading) last.steps.push(step);
    else out.push({ under: heading, first: i + 1, steps: [step] });
  });
  return out;
}
