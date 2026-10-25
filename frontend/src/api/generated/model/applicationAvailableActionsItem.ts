/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type ApplicationAvailableActionsItem = typeof ApplicationAvailableActionsItem[keyof typeof ApplicationAvailableActionsItem];


export const ApplicationAvailableActionsItem = {
  EDIT: 'EDIT',
  SUBMIT: 'SUBMIT',
  CANCEL: 'CANCEL',
  ANSWER_INFO_REQUEST: 'ANSWER_INFO_REQUEST',
  ACCEPT_OFFER: 'ACCEPT_OFFER',
  DECLINE_OFFERS: 'DECLINE_OFFERS',
  SIGN: 'SIGN',
} as const;
