import type { Chapter } from "../generated/schemas";
import { sentence, useDeclared } from "../kernel/declared";
import { Sentence } from "./Sentence";

// A help's place in the manual (web.md §§ 7.1, 8.1): its chapter, and its section where it names one,
// said by the declaration's `sentences.manual` — the last template of which every chapter fills, as
// the declaration's check holds — else the chapter's title.

export function ManualPlace({ chapter }: { chapter: Chapter }) {
  const { sentences } = useDeclared().page;
  return <Sentence text={sentence(sentences.manual, { ...chapter }) ?? chapter.title} />;
}
