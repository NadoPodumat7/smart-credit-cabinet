import type { Goal, Product, ProductCode } from '@/api/generated/model'

export type Collateral = 'yes' | 'no' | 'unknown'

export interface Answers {
  goal: Goal
  amount: number
  term: number
  collateral: Collateral
}

// Какой продукт под какую задачу подходит лучше — по порядку. Правила мастера живут на фронте (openapi, info)
const PREFERENCE: Record<Goal, ProductCode[]> = {
  cash_gap: ['OVERDRAFT', 'CREDIT_LINE', 'EXPRESS'],
  working: ['EXPRESS', 'CREDIT_LINE', 'OVERDRAFT', 'DEVELOPMENT'],
  equipment: ['DEVELOPMENT', 'EXPRESS', 'CREDIT_LINE'],
  other: ['EXPRESS', 'CREDIT_LINE', 'DEVELOPMENT', 'OVERDRAFT'],
}

function fits(product: Product, { amount, term, collateral }: Answers) {
  return (
    amount >= product.min_amount_rub &&
    amount <= product.max_amount_rub &&
    term >= product.min_term_months &&
    term <= product.max_term_months &&
    // «Не знаю» не отсекает залоговый продукт: про залог спросит банк
    !(product.collateral_required && collateral === 'no')
  )
}

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value))

/**
 * Продукт под ответы мастера. Сначала — подходящий по сумме, сроку и залогу в порядке задачи;
 * если ни один не подошёл — первый по задаче, а сумму и срок подгоняем под его рамки.
 */
export function recommend(products: Product[], answers: Answers) {
  const byCode = new Map(products.map((p) => [p.code, p]))
  const ordered = [
    ...PREFERENCE[answers.goal].map((code) => byCode.get(code)).filter((p): p is Product => Boolean(p)),
    ...products.filter((p) => !PREFERENCE[answers.goal].includes(p.code)),
  ]
  const exact = ordered.find((p) => fits(p, answers))
  const product = exact ?? ordered.find((p) => !(p.collateral_required && answers.collateral === 'no')) ?? ordered[0]
  if (!product) return null
  return {
    product,
    exact: Boolean(exact),
    amount: clamp(answers.amount, product.min_amount_rub, product.max_amount_rub),
    term: clamp(answers.term, product.min_term_months, product.max_term_months),
  }
}
