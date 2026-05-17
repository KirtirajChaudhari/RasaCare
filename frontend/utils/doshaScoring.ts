export type DoshaMapping = "Vata" | "Pitta" | "Kapha" | "Balanced";

export interface QuestionnaireSelection {
  question_id: string;
  selected_option: number;
  dosha_mapping: DoshaMapping;
}

export interface DoshaScores {
  Vata_score: number;
  Pitta_score: number;
  Kapha_score: number;
}

export const DOSHA_OPTION_MAP: Record<string, Record<number, DoshaMapping>> = {
  q1: { 1: "Vata", 2: "Balanced", 3: "Kapha", 4: "Vata" },
  q2: { 1: "Vata", 2: "Balanced", 3: "Kapha", 4: "Vata" },
  q3: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Vata" },
  q4: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Vata" },
  q5: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q6: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Vata" },
  q7: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q8: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Vata" },
  q9: { 1: "Kapha", 2: "Vata", 3: "Pitta", 4: "Balanced" },
  q10: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q11: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q12: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Vata" },
  q13: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q14: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Vata" },
  q15: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q16: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q17: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q18: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q19: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
  q20: { 1: "Vata", 2: "Pitta", 3: "Kapha", 4: "Balanced" },
};

export const getDoshaMapping = (questionId: string, selectedOption: number): DoshaMapping => {
  return DOSHA_OPTION_MAP[questionId]?.[selectedOption] ?? "Balanced";
};

export const buildSelections = (answers: Record<string, number>): QuestionnaireSelection[] => {
  return Object.entries(answers)
    .sort(([a], [b]) => Number(a.replace("q", "")) - Number(b.replace("q", "")))
    .map(([question_id, selected_option]) => ({
      question_id,
      selected_option,
      dosha_mapping: getDoshaMapping(question_id, selected_option),
    }));
};

export const computeDoshaScores = (selections: QuestionnaireSelection[]): DoshaScores => {
  return selections.reduce(
    (acc, item) => {
      if (item.dosha_mapping === "Vata") acc.Vata_score += 1;
      if (item.dosha_mapping === "Pitta") acc.Pitta_score += 1;
      if (item.dosha_mapping === "Kapha") acc.Kapha_score += 1;
      return acc;
    },
    { Vata_score: 0, Pitta_score: 0, Kapha_score: 0 }
  );
};
