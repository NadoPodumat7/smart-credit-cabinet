/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

/**
 * Роль внутри организации клиента. ACCOUNTANT — заполняет анкету, отвечает на дозапросы, загружает
 * документы; AUTHORIZED — ещё и подаёт заявку; OWNER — ещё и принимает оферту и подписывает договор.
 */
export type OrgRole = typeof OrgRole[keyof typeof OrgRole];


export const OrgRole = {
  OWNER: 'OWNER',
  ACCOUNTANT: 'ACCOUNTANT',
  AUTHORIZED: 'AUTHORIZED',
} as const;
