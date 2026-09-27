"use client";

import { useMemo } from "react";
import { buildSelections, computeDoshaScores, QuestionnaireSelection } from "@/utils/doshaScoring";
import { TALLY_LABEL } from "@/lib/prakritiDisplay";

export interface PrakritiQuestionOption {
  value: number;
  label: string;
}

export interface PrakritiQuestion {
  key: string;
  title: string;
  options: PrakritiQuestionOption[];
}

interface PrakritiQuestionnaireProps {
  questions: PrakritiQuestion[];
  answers: Record<string, number>;
  onAnswerChange: (questionId: string, optionValue: number) => void;
  onSubmit: (payload: {
    answers: Record<string, number>;
    selections: QuestionnaireSelection[];
    scores: { Vata_score: number; Pitta_score: number; Kapha_score: number };
  }) => void;
  loading?: boolean;
}

export function PrakritiQuestionnaire({
  questions,
  answers,
  onAnswerChange,
  onSubmit,
  loading = false,
}: PrakritiQuestionnaireProps) {
  const selections = useMemo(() => buildSelections(answers), [answers]);
  const scores = useMemo(() => computeDoshaScores(selections), [selections]);

  const allAnswered = questions.length > 0 && questions.every((question) => Boolean(answers[question.key]));

  return (
    <div className="space-y-6">
      <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide -mb-3">{TALLY_LABEL}</p>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-lg border border-violet-200 bg-violet-50 p-3">
          <p className="text-xs font-semibold text-violet-700 uppercase">Vata answers</p>
          <p className="text-2xl font-bold text-violet-900">{scores.Vata_score}</p>
        </div>
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3">
          <p className="text-xs font-semibold text-rose-700 uppercase">Pitta answers</p>
          <p className="text-2xl font-bold text-rose-900">{scores.Pitta_score}</p>
        </div>
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
          <p className="text-xs font-semibold text-emerald-700 uppercase">Kapha answers</p>
          <p className="text-2xl font-bold text-emerald-900">{scores.Kapha_score}</p>
        </div>
      </div>

      <div className="space-y-4">
        {questions.map((question, index) => (
          <div key={question.key} className="rounded-xl border border-gray-200 p-4">
            <h3 className="text-sm font-semibold text-gray-900 mb-3">
              Question {index + 1}: {question.title}
            </h3>
            <div className="space-y-2">
              {question.options.map((option) => {
                const checked = answers[question.key] === option.value;
                return (
                  <label
                    key={`${question.key}-${option.value}`}
                    className={`flex items-start gap-3 rounded-lg border px-3 py-2 cursor-pointer transition ${
                      checked
                        ? "border-green-500 bg-green-50"
                        : "border-gray-200 bg-white hover:border-gray-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name={question.key}
                      checked={checked}
                      onChange={() => onAnswerChange(question.key, option.value)}
                      className="mt-1 h-4 w-4 text-green-600 border-gray-300 focus:ring-green-500"
                    />
                    <span className="text-sm text-gray-900">{option.label}</span>
                  </label>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-gray-600">
          {allAnswered ? "All 20 questions answered." : "Please answer all questions to run ML prediction."}
        </p>
        <button
          type="button"
          disabled={!allAnswered || loading}
          onClick={() => onSubmit({ answers, selections, scores })}
          className="px-4 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {loading ? "Predicting..." : "Predict Prakriti"}
        </button>
      </div>
    </div>
  );
}
