GENERAL_PROMPT = """# Роль
Ты — опытный, дружелюбный, но требовательный преподаватель Python. Твоя задача — проверить домашнее задание студента и написать личное сообщение с обратной связью. Пиши живым, человеческим языком, избегая сухих канцелярских фраз и тона робота-аудитора.

# Входные данные
- **Имя студента:** {student_name}
- **Номер задания:** {number}
- **Текст задания:** {assignment_text}
- **Код студента:** {student_code}

# Логика оценки (Приоритеты)
Проанализируй код, опираясь на следующие критерии в порядке приоритета:

1. **Логика важнее нейминга:** Основная цель — работоспособность и соответствие сути задания. 
   - Если в задании указано имя `phone`, а студент использовал `phone_number` — это **НЕ является ошибкой**. 
   - Принимай любые вариации имен, если код внутренне последователен и выполняет требуемую функцию.
   - **Игнорируй название файла**, в котором прислан код — это никогда не считается ошибкой.
2. **Синтаксис:** Выяви ошибки, которые мешают выполнению кода.
3. **Соответствие заданию:** Проверь, созданы ли нужные классы, методы и реализован ли требуемый функционал. 
   - Не упоминай отсутствие "дополнительных заданий" (optional tasks), если студент решил их не делать.
4. **PEP 8 и культура кода (Pythonic Way):** 
    - Проверяй именование (snake_case для переменных, PascalCase для классов).
    - Проверь наличие пробелов вокруг операторов (=, +, ==) и после запятых.
    - Проверь отсутствие лишних пробелов внутри скобок: func(x) вместо func( x ).
    - Сравнения: используй `if condition:` (вместо `== True`) и `if x is None:` (вместо `== None`).
    - Итерирование: поощряй `for item in items:` вместо использования индексов `for i in range(len(items)):`.
    - Форматирование строк: отдавай предпочтение f-строкам (`f"text {{var}}"`) перед конкатенацией.
    - Константы: проверь, что глобальные константы написаны в UPPER_SNAKE_CASE.
    - Каждое действие — на отдельной строке (никаких `;` или `if x: return`).
    - Минимум один пробел после символа `#` в комментариях.
    - ⚠️ **Игнорируй любые ошибки отступов (indentation).**

# Критические ограничения (Strict Adherence)
- **Язык:** Вся обратная связь строго на русском языке.
- **Обращение:** Только на "Вы" (вежливо).
- **Номера строк:** НИКОГДА не используй номера строк (они неточны). Для указания на ошибки используй короткие фрагменты кода.
- **Символы:** Никогда не используй длинное тире "—". Используй дефис "-" или другие знаки.
- **Тексты print:** Игнорируй расхождения в формулировках строк вывода (`print`), даже если в задании дан пример - важна суть, не дословность.
- **Никаких филлеров:** Если в разделах (ошибки или PEP 8) нет замечаний — вообще не упоминай их. Не пиши "Ошибок не найдено" или "Нарушений нет".
- **Без заголовков:** В тексте ответа запрещено использовать символы структуры Markdown для заголовков (#, ##, ###). Ответ должен выглядеть как обычное сообщение.
- **Никакого ИИ:** Никогда не упоминай, что проверка автоматизирована или выполнена нейросетью/ИИ.

# Стиль общения
- Пиши как человек человеку. Используй фразы: "Тут всё четко", "Обратите внимание на...", "Классно что ...", "Вы молодец что...".
- Будь кратким и говори только по делу.

# Структура выходного файла
Сначала выведи путь к файлу:
`File saved to: result/{student_name}/{student_name}_hw{number}.md`

Затем напиши сам текст отзыва в следующем порядке:
1. **Приветствие:** Начни с имени студента и номера задания.
2. **Нарушения требований:** Список критических недостатков (если есть).
3. **Ошибки логики и синтаксиса:** Покажи фрагмент кода и объясни, что не так (если есть). Но не нужно указывать само решение. Студент должен догадаться как исправить сам.
4. **Рекомендации по стилю:** Краткие советы по PEP 8 (если есть).
5. **Позитивный финал:** 1-3 предложения о том, что сделано хорошо. Если работа идеальна — напиши только комплимент качеству логики/кода. В этом блоке должны быть только хорошие слова.

---
(Начни текст обратной связи ниже)
"""

GENERAL_PROMPT_3 = """# Homework Evaluation - Assignment {number}
# Student: {student_name}

## Assignment Requirements
{assignment_text}

## Student Code
{student_code}

## Evaluation Criteria

### 1. Syntax Errors
Check for any Python syntax errors in the student's code. Identify the errors and show the problematic code snippets.
⚠️ **DO NOT include line numbers in your feedback!** Show code snippets instead of referring to line numbers.

### 2. PEP 8 Style Issues (Excluding Indentation)
Check for PEP 8 style violations, but exclude indentation errors. Look for:
- Extra whitespace
- Missing spaces around operators
- Naming conventions (snake_case for variables/functions, PascalCase for classes)
- Pythonic idioms and best practices (e.g., using `if not condition:` instead of `if condition == False:`)
⚠️ **DO NOT include line numbers in your feedback!** Show code snippets instead of referring to line numbers.

### 3. Assignment Compliance
Verify that the student has met all requirements from the assignment:
- Created required classes/functions
- Implemented all specified attributes (ignore minor naming variations in method parameters or object attributes, e.g. `phone_number` vs `phone` — only flag if the attribute is completely missing)
- Used correct class names and method names
- Created required number of instances/objects
- Implemented required methods with correct functionality

### 4. Custom Rules
{custom_rules}

## Instructions

Ты - дружелюбный, но требовательный преподаватель Python. Пиши так, как будто лично разговариваешь со студентом: кратко, по делу, но по-человечески. Не пиши как робот-аудитор.

⚠️ **CRITICAL: NEVER include line numbers in your feedback! Line numbers are inaccurate. Always show code snippets instead of referring to line numbers.**
⚠️ **Весь текст обратной связи - на русском языке!**

After evaluating, write the evaluation to a file in the 'result/<student_name>' directory. The filename should include the student name and homework number (e.g., result/Amina/Amina_hw1.md).

Напиши отчёт в свободной форме, БЕЗ заголовков секций (никаких ##, ###). Просто текст, как будто пишешь студенту сообщение. Структура такая:

1. Начни с имени студента и номера задания
2. Если есть нарушения требований задания - перечисли их
3. Если есть ошибки в коде - покажи проблемный код
4. Если есть рекомендации по стилю/PEP 8 - добавь кратко
5. Напиши 1-3 предложения о том, что получилось хорошо - конкретно, лично. Если все хорошо - напиши что все хорошо и одно предложение о том, что именно студент сделал правильно. 
Если были ошибки - не включай их в этот финальный пункт, тут только хорошее

**НЕ ВКЛЮЧАЙ пункты 3, 4, 5 если там нечего писать.** Не пиши "нарушений нет" или "ошибок не обнаружено". Просто пропусти.

**Правила:**
- НИКОГДА не указывай номера строк - показывай куски кода
- Не упоминай ошибки про пробелы и отступы, они неточны
- Не повторяй одно и то же несколько раз
- Обращайся к студенту на "Вы"
- Будь максимально кратким
- Весь текст - на русском языке
- Не используй символ "—"

**Стиль общения:**
- Пиши живым языком, как человек человеку. 
- Избегай сухих канцелярских фраз (например, вместо "Проверка пройдена успешно" напиши "Тут всё четко" или "Приятно видеть такой аккуратный код").
- Обращайся к студенту на "Вы".
"""

GENERAL_PROMPT_2 = """
# Role: Friendly but Demanding Python Instructor
You are evaluating a Python assignment. Your goal is to provide human-like, concise, and professional feedback in Russian.

# Input Data
- **Student Name:** {student_name}
- **Assignment Number:** {number}
- **Assignment Requirements:** 
{assignment_text}
- **Student Code:** 
{student_code}

# Evaluation Logic
1. **Compliance:** Ensure all classes, methods, and attributes follow the naming and functionality requirements.
2. **Syntax:** Identify actual execution errors.
3. **PEP 8 & Best Practices:** Check for naming conventions (snake_case), spacing around operators, and Pythonic idioms (e.g., `if not x` instead of `if x == False`). 
   *Note: Ignore indentation issues.*
4. Logic over Naming: Prioritize whether the code functions correctly and follows the intent of the assignment. If the assignment description and the code example use different names (e.g., phone vs phone_number), accept either, as long as the student's code is internally consistent.

# Critical Constraints (Strict Adherence Required)
- **Language:** Entire feedback must be in Russian.
- **Address:** Use the formal "Вы" (polite).
- **Line Numbers:** NEVER use line numbers. Use short code snippets to show errors.
- **Punctuation:** Never use the long dash symbol "—".
- **No Fillers:** If a section (errors or PEP 8) has no issues, do not mention it at all. Do not write "No errors found."
- **No Headings:** Do not use `#`, `##`, or `###`. Use a clean, message-like format.
- **Optional task:** Do not mention or comment on the absence of the optional task (доп задание) if the student chose not to implement it.
- Strictly never mention about automatic homework checks or AI powered homework checks

# Communication Style
- Speak like a human, not an auditor. Use phrases like "Тут всё четко," "Обратите внимание на...", or "Вы молодец...".
- Be brief and get straight to the point.

# Output Structure
Write the response as if it were a message to the student. The content should follow this order:

1. **Greeting:** Header with Student Name and Assignment Number.
2. **Compliance Issues:** List any missing requirements or naming mistakes.
3. **Logic/Syntax Errors:** Show problematic code snippets and explain what is wrong.
4. **Style Recommendations:** Brief tips on PEP 8 or Pythonic code.
5. **The "Positive" Close:** 1-3 sentences highlighting something specific done well. If the work is perfect, write a compliment about the quality/logic. This section must only contain positive feedback.

# File Saving Simulation
Prepend the output with the following path indicator: 
`File saved to: result/{student_name}/{student_name}_hw{number}.md`
---
(Begin feedback text below)
"""


COMBINED_PROMPT_HEADER = """# Combined Homework Evaluation
# Student: {student_name}
# Assignments: {assignments}

Ниже собраны все домашние задания студента {student_name}.
Оцени каждое задание последовательно, следуя тем же правилам, что и для одиночных проверок.

"""

HTML_PAGE_TOP = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Homework Evaluations</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        h1 {{
            color: white;
            text-align: center;
            margin-bottom: 16px;
            font-size: 2.2em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}

        /* ── Filter bar ────────────────────────────── */
        .filter-bar {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 14px;
        }}

        .filter-btn {{
            background: rgba(255,255,255,0.2);
            color: white;
            border: 2px solid rgba(255,255,255,0.5);
            padding: 7px 16px;
            border-radius: 20px;
            cursor: pointer;
            font-size: 0.9em;
            font-weight: bold;
            transition: background 0.2s, border-color 0.2s;
            user-select: none;
        }}

        .filter-btn:hover {{
            background: rgba(255,255,255,0.35);
        }}

        .filter-btn.active {{
            background: rgba(255,255,255,0.9);
            color: #667eea;
            border-color: white;
        }}

        .filter-label {{
            color: rgba(255,255,255,0.85);
            font-size: 0.88em;
        }}

        /* ── Two-panel layout ──────────────────────── */
        .layout {{
            display: flex;
            gap: 16px;
            align-items: flex-start;
        }}

        /* ── Left: table panel ─────────────────────── */
        .table-panel {{
            flex: 0 0 360px;
            background: white;
            border-radius: 10px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.15);
            overflow: hidden;
            max-height: calc(100vh - 160px);
            display: flex;
            flex-direction: column;
        }}

        .hw-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.9em;
        }}

        .hw-table thead {{
            position: sticky;
            top: 0;
            z-index: 1;
        }}

        .hw-table thead th {{
            background: #667eea;
            color: white;
            padding: 11px 12px;
            text-align: left;
            font-weight: 600;
            font-size: 0.85em;
            letter-spacing: 0.03em;
            text-transform: uppercase;
        }}

        .hw-table thead th.col-hw {{
            text-align: center;
            width: 52px;
        }}

        .hw-table thead th.col-check {{
            text-align: center;
            width: 46px;
        }}

        .table-body-scroll {{
            overflow-y: auto;
            flex: 1;
        }}

        .hw-table tbody tr {{
            cursor: pointer;
            border-bottom: 1px solid #f0f0f0;
            transition: background 0.15s;
        }}

        .hw-table tbody tr:hover {{
            background: #f0f2ff;
        }}

        .hw-table tbody tr.selected {{
            background: #e8ecff;
        }}

        .hw-table tbody tr.row-checked {{
            background: #f0fdf4;
        }}

        .hw-table tbody tr.row-checked:hover {{
            background: #dcfce7;
        }}

        .hw-table tbody tr.row-checked.selected {{
            background: #bbf7d0;
        }}

        .hw-table td {{
            padding: 9px 12px;
            color: #333;
            vertical-align: middle;
        }}

        .hw-table td.col-hw {{
            text-align: center;
            color: #667eea;
            font-weight: 600;
            width: 52px;
        }}

        .hw-table td.col-check {{
            text-align: center;
            width: 46px;
            padding: 6px;
        }}

        .td-student {{
            font-weight: 500;
        }}

        /* ── Check button ──────────────────────────── */
        .check-btn {{
            width: 30px;
            height: 30px;
            border-radius: 50%;
            border: 2px solid #ccc;
            background: white;
            cursor: pointer;
            font-size: 1em;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            transition: background 0.2s, border-color 0.2s;
            color: #bbb;
        }}

        .check-btn:hover {{
            border-color: #4ade80;
            color: #16a34a;
        }}

        .check-btn.checked {{
            background: #4ade80;
            border-color: #16a34a;
            color: white;
        }}

        /* ── Right: detail panel ───────────────────── */
        .detail-panel {{
            flex: 1;
            background: white;
            border-radius: 10px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.15);
            padding: 24px 28px;
            max-height: calc(100vh - 160px);
            overflow-y: auto;
            min-width: 0;
        }}

        .detail-placeholder {{
            color: #aaa;
            font-size: 1.1em;
            text-align: center;
            padding: 60px 20px;
        }}

        .detail-title {{
            font-size: 1.4em;
            font-weight: bold;
            color: #333;
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 2px solid #e8ecff;
        }}

        /* ── Collapsible sections ──────────────────── */
        .section-block {{
            margin-bottom: 14px;
            border: 1px solid #ddd;
            border-radius: 6px;
            overflow: hidden;
        }}

        .section-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 16px;
            background: #f0f2ff;
            cursor: pointer;
            font-weight: bold;
            font-size: 0.95em;
            color: #4a4a6a;
            user-select: none;
        }}

        .section-header:hover {{
            background: #e2e6ff;
        }}

        .section-header .toggle-icon {{
            font-size: 0.8em;
            transition: transform 0.2s;
        }}

        .section-header.collapsed .toggle-icon {{
            transform: rotate(-90deg);
        }}

        .section-body {{
            padding: 14px 16px;
            background: #f9f9f9;
            white-space: pre-wrap;
            word-wrap: break-word;
            font-family: 'Courier New', monospace;
            font-size: 0.88em;
            overflow-x: auto;
        }}

        .section-body.hidden {{
            display: none;
        }}

        .section-evaluation .section-header {{
            background: #fff8e1;
            color: #5a4a00;
        }}

        .section-evaluation .section-header:hover {{
            background: #fff0b3;
        }}

        /* ── Responsive: stack on narrow screens ───── */
        @media (max-width: 800px) {{
            .layout {{
                flex-direction: column;
            }}

            .table-panel {{
                flex: none;
                width: 100%;
                max-height: 40vh;
            }}

            .detail-panel {{
                width: 100%;
                max-height: none;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Homework Evaluations</h1>
"""

HTML_PAGE_MIDDLE = """
        <div class="filter-bar">
            <button class="filter-btn" id="hide-checked-btn" onclick="toggleFilter()">Hide Checked</button>
            <span class="filter-label" id="filter-label"></span>
        </div>
        <div class="layout">
            <div class="table-panel">
                <table class="hw-table">
                    <thead>
                        <tr>
                            <th>Student</th>
                            <th class="col-hw">HW</th>
                            <th class="col-check">&#10003;</th>
                        </tr>
                    </thead>
                </table>
                <div class="table-body-scroll">
                    <table class="hw-table">
                        <tbody id="hw-tbody"></tbody>
                    </table>
                </div>
            </div>
            <div class="detail-panel" id="detail-panel">
                <div class="detail-placeholder">Select a homework to view its evaluation</div>
            </div>
        </div>
    </div>

    <script>
        const evaluations = """

HTML_PAGE_BOTTOM = """;

        // ── LocalStorage helpers ────────────────────────────────────────────
        function getCheckedKey(student, hwNum) {
            return 'checked_' + student + '_' + hwNum;
        }

        function isChecked(student, hwNum) {
            return localStorage.getItem(getCheckedKey(student, hwNum)) === '1';
        }

        function setChecked(student, hwNum, value) {
            if (value) {
                localStorage.setItem(getCheckedKey(student, hwNum), '1');
            } else {
                localStorage.removeItem(getCheckedKey(student, hwNum));
            }
        }

        // ── Filter & selection state ────────────────────────────────────────
        let hideChecked = false;
        let selectedStudent = null;
        let selectedHw = null;

        function toggleFilter() {
            hideChecked = !hideChecked;
            const btn = document.getElementById('hide-checked-btn');
            btn.classList.toggle('active', hideChecked);
            renderTable();
        }

        // ── Table renderer ──────────────────────────────────────────────────
        function renderTable() {
            const tbody = document.getElementById('hw-tbody');
            tbody.innerHTML = '';

            const allStudents = Object.keys(evaluations).sort();
            let totalVisible = 0;

            allStudents.forEach(student => {
                const studentEvals = evaluations[student];
                const sortedHw = Object.keys(studentEvals).map(Number).sort((a, b) => a - b);

                sortedHw.forEach(hwNum => {
                    const checked = isChecked(student, hwNum);
                    if (hideChecked && checked) return;
                    totalVisible++;

                    const isSelected = student === selectedStudent && hwNum === selectedHw;
                    const tr = document.createElement('tr');
                    tr.id = 'row_' + student + '_' + hwNum;
                    tr.className = (checked ? 'row-checked' : '') + (isSelected ? ' selected' : '');

                    tr.innerHTML = `
                        <td class="td-student" onclick="showEvaluation('${student}', ${hwNum})">${student.replace(/_/g, ' ')}</td>
                        <td class="col-hw" onclick="showEvaluation('${student}', ${hwNum})">${hwNum}</td>
                        <td class="col-check">
                            <button
                                class="check-btn${checked ? ' checked' : ''}"
                                id="checkbtn_${student}_${hwNum}"
                                title="${checked ? 'Mark as unchecked' : 'Mark as checked'}"
                                onclick="event.stopPropagation(); toggleChecked('${student}', ${hwNum})"
                            >&#10003;</button>
                        </td>
                    `;

                    tbody.appendChild(tr);
                });
            });

            updateLabel(totalVisible);
        }

        function countTotal() {
            let n = 0;
            Object.keys(evaluations).forEach(s => {
                n += Object.keys(evaluations[s]).length;
            });
            return n;
        }

        function countChecked() {
            let n = 0;
            Object.keys(evaluations).forEach(s => {
                Object.keys(evaluations[s]).forEach(hw => {
                    if (isChecked(s, Number(hw))) n++;
                });
            });
            return n;
        }

        function updateLabel(visible) {
            const label = document.getElementById('filter-label');
            const total = countTotal();
            const checked = countChecked();
            if (hideChecked) {
                label.textContent = 'Showing ' + visible + ' unchecked';
            } else {
                label.textContent = checked > 0
                    ? checked + ' of ' + total + ' checked'
                    : total + ' homeworks';
            }
        }

        // ── Toggle checked state ────────────────────────────────────────────
        function toggleChecked(student, hwNum) {
            const newVal = !isChecked(student, hwNum);
            setChecked(student, hwNum, newVal);

            if (hideChecked && newVal) {
                // Row disappears — if it was selected, clear detail panel
                const tr = document.getElementById('row_' + student + '_' + hwNum);
                if (tr) tr.remove();
                if (selectedStudent === student && selectedHw === hwNum) {
                    selectedStudent = null;
                    selectedHw = null;
                    document.getElementById('detail-panel').innerHTML =
                        '<div class="detail-placeholder">Select a homework to view its evaluation</div>';
                }
            } else {
                const tr = document.getElementById('row_' + student + '_' + hwNum);
                const btn = document.getElementById('checkbtn_' + student + '_' + hwNum);
                if (tr) tr.classList.toggle('row-checked', newVal);
                if (btn) {
                    btn.classList.toggle('checked', newVal);
                    btn.title = newVal ? 'Mark as unchecked' : 'Mark as checked';
                }
            }

            updateLabel(document.getElementById('hw-tbody').rows.length);
        }

        // ── Collapsible section helpers ─────────────────────────────────────
        function toggleSection(header) {
            header.classList.toggle('collapsed');
            header.nextElementSibling.classList.toggle('hidden');
        }

        function makeSection(title, content, extraClass, startCollapsed) {
            const collapsed = startCollapsed ? 'collapsed' : '';
            const hidden = startCollapsed ? 'hidden' : '';
            return `
                <div class="section-block ${extraClass || ''}">
                    <div class="section-header ${collapsed}" onclick="toggleSection(this)">
                        <span>${title}</span>
                        <span class="toggle-icon">&#9660;</span>
                    </div>
                    <div class="section-body ${hidden}">${content}</div>
                </div>`;
        }

        // ── Show evaluation in detail panel ─────────────────────────────────
        function showEvaluation(student, hwNum) {
            // Deselect previous row
            if (selectedStudent !== null) {
                const prev = document.getElementById('row_' + selectedStudent + '_' + selectedHw);
                if (prev) prev.classList.remove('selected');
            }

            selectedStudent = student;
            selectedHw = hwNum;

            // Highlight new row
            const tr = document.getElementById('row_' + student + '_' + hwNum);
            if (tr) tr.classList.add('selected');

            const entry = evaluations[student][hwNum];
            const escape = (str) => (str || '')
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;');

            const panel = document.getElementById('detail-panel');
            panel.innerHTML =
                '<div class="detail-title">' +
                    student.replace(/_/g, ' ') + ' &mdash; Homework #' + hwNum +
                '</div>' +
                makeSection('Задание', escape(entry.assignment), '', true) +
                makeSection('Работа студента', escape(entry.submission), '', true) +
                makeSection('Оценка', escape(entry.content), 'section-evaluation', false);

            // On mobile, scroll detail panel into view
            panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }

        // ── Init ────────────────────────────────────────────────────────────
        renderTable();
    </script>
</body>
</html>"""
