/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type SlaState = typeof SlaState[keyof typeof SlaState];


export const SlaState = {
  OK: 'OK',
  WARNING: 'WARNING',
  BREACHED: 'BREACHED',
} as const;
