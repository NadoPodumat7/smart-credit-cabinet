/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * Ответ на вопрос мастера; тексты — copy/ru.json → wizard.q_goal.options
 */
export type Goal = typeof Goal[keyof typeof Goal];


export const Goal = {
  cash_gap: 'cash_gap',
  working: 'working',
  equipment: 'equipment',
  other: 'other',
} as const;
