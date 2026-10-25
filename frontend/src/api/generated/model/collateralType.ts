/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */

export type CollateralType = typeof CollateralType[keyof typeof CollateralType];


export const CollateralType = {
  REAL_ESTATE: 'REAL_ESTATE',
  VEHICLES: 'VEHICLES',
  EQUIPMENT: 'EQUIPMENT',
  OTHER: 'OTHER',
} as const;
