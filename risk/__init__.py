"""Риск-модель. Владелец — Risk & AI.

- features.py — признаки заявки
- api.py — score() и decide()
- scorecard.py — scorecard v1, принимает решение
- scorecard_v2.py — scorecard v2 (логистическая регрессия), считается рядом как challenger
- policy.py — стоп-факторы, ставка, лимит; цифры в policy/v1.yaml
- products.py — продукты
- calc.py — платёж и график
- synth.py — синтетические компании для обучения и моков
- explain.py — объяснение решения через LLM
- training/ — обучение scorecard v2, models/ — обученная модель и её метрики
"""
