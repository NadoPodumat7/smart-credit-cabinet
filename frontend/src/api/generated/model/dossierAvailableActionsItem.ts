/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type DossierAvailableActionsItem = typeof DossierAvailableActionsItem[keyof typeof DossierAvailableActionsItem];


export const DossierAvailableActionsItem = {
  ASSIGN: 'ASSIGN',
  RELEASE: 'RELEASE',
  DECIDE: 'DECIDE',
  REQUEST_INFO: 'REQUEST_INFO',
} as const;
