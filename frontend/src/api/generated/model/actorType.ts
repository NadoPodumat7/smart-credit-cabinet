/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type ActorType = typeof ActorType[keyof typeof ActorType];


export const ActorType = {
  CLIENT: 'CLIENT',
  UNDERWRITER: 'UNDERWRITER',
  ADMIN: 'ADMIN',
  SYSTEM: 'SYSTEM',
} as const;
