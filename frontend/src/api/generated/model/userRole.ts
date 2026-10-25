/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type UserRole = typeof UserRole[keyof typeof UserRole];


export const UserRole = {
  CLIENT: 'CLIENT',
  UNDERWRITER: 'UNDERWRITER',
  ADMIN: 'ADMIN',
} as const;
