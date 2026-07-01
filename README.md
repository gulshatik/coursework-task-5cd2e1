# Повторный экзамен: Граф с рефлексией и доработкой

## Описание задания

В этом проекте реализован **LangGraph**‑агент, который:
1. Генерирует краткий ответ (5–10 предложений) на заданный вопрос.
2. Подаёт его в отдельный узел‑критик, где LLM оценивает качество ответа и выдаёт 2–3 конкретных замечания.
3. Если критика требует доработки (`needs_revision`), агент переписывает ответ с учётом замечаний.  
   Процесс повторяется максимум `max_rounds` раз (по умолчанию — 2).

Таким образом, студент получает «самопроверку» без случайных инструментов и фокусируется на рефлексии LLM.

## Стек технологий

- Python 3.10+
- `langgraph`
- `langchain-openai` **или** `langchain-ollama`

```bash
pip install langgraph langchain-openai langchain-ollama
```

> ⚠️ Если вы используете Ollama, убедитесь, что модель доступна по адресу `http://localhost:11434`.

## Структура проекта

| Файл | Содержание |
|------|------------|
| `state.py` | Определение `TypedDict` — `ReflectState`. |
| `nodes.py` | Реализация трёх узлов: `draft_answer`, `reflect`, `rewrite`. |
| `graph.py` | Построение графа согласно схеме. |
| `main.py` | Точка входа, запуск демо‑запроса и вывод логов. |
| `requirements.txt` | Список зависимостей. |

## Как запустить

1. **Клонируйте репозиторий** (или скопируйте файлы в папку).  
2. Установите зависимости:

   ```bash
   pip install -r requirements.txt
   ```

3. Запустите демо‑пример:

   ```bash
   python main.py
   ```

### Что вы увидите

```
Round 0:
Draft: ...
Verdict: needs_revision
Critique:
- ...
- ...

Round 1:
Draft: ...
Verdict: ok
Critique:
- ...
```

Если ответ не удовлетворяет критике, будет выполнена доработка. После достижения лимита `max_rounds` граф завершится независимо от результата.

## Детали реализации

### 1. Состояние (`state.py`)

```python
from typing import TypedDict

class ReflectState(TypedDict):
    question: str          # Вопрос пользователя
    draft: str             # Текущий черновик ответа
    critique: str          # Комментарии критика
    verdict: str           # "ok" | "needs_revision"
    round: int             # Номер текущего раунда (0‑начало)
    max_rounds: int        # Максимальное число доработок
```

### 2. Узлы (`nodes.py`)

- **draft_answer**  
  Генерирует ответ длиной 5–10 предложений.

- **reflect**  
  Принимает `draft`, выдаёт JSON‑объект с полями `verdict` и `critique`.  
  Пример промпта:  
  ```
  You are a meticulous reviewer. Given the following draft, decide if it is satisfactory.
  Output:
  {
    "verdict": "ok" | "needs_revision",
    "critique": "- point1\n- point2"
  }
  ```

- **rewrite**  
  Переписывает `draft`, учитывая `critique`. Увеличивает `round` на 1.

### 3. Граф (`graph.py`)

```text
START → draft_answer → reflect
         ↑ ok → END
         needs_revision & round < max_rounds → rewrite → reflect
         иначе → END
```

Логика перехода реализована через функцию‑условие, возвращающую имя следующего узла.

### 4. Демонстрация (`main.py`)

```python
from graph import build_graph

if __name__ == "__main__":
    g = build_graph()
    initial_state = {
        "question": "Explain to a student the difference between tool and resource in MCP",
        "draft": "",
        "critique": "",
        "verdict": "",
        "round": 0,
        "max_rounds": 2
    }
    result, history = g.invoke(initial_state)
    for i, step in enumerate(history):
        print(f"Round {i}:")
        print("Draft:", step["draft"])
        print("Verdict:", step["verdict"])
        print("Critique:\n", step["critique"])
```

## Как проверить

1. Убедитесь, что вывод содержит хотя бы один раунд с `needs_revision`.
2. Проверьте, что после достижения лимита (`max_rounds`) граф завершается.
3. Попробуйте изменить вопрос и посмотреть, как меняется логика.

## FAQ

| Вопрос | Ответ |
|--------|-------|
| Как поменять модель? | В файле `nodes.py` замените `ChatOpenAI()` на нужный провайдер (`ChatOllama`, `ChatAnthropic` и т.д.). |
| Что делать, если LLM не возвращает JSON в `reflect`? | Добавьте явное указание формата ответа или используйте парсер `json.loads`. |
| Как увеличить лимит доработок? | Передайте `max_rounds=5` при создании начального состояния. |

## Лицензия

MIT © 2026

--- 

**Удачной рефлексии!**
