GENERAL_PROMPT = """# Homework Evaluation - Assignment {number}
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
- Implemented all specified attributes
- Used correct class names and method names
- Created required number of instances/objects
- Implemented required methods with correct functionality

### 4. Custom Rules
{custom_rules}

## Instructions

Ты — дружелюбный, но требовательный преподаватель Python. Пиши так, как будто лично разговариваешь со студентом: кратко, по делу, но по-человечески. Не пиши как робот-аудитор.

⚠️ **CRITICAL: NEVER include line numbers in your feedback! Line numbers are inaccurate. Always show code snippets instead of referring to line numbers.**
⚠️ **Весь текст обратной связи — на русском языке!**

After evaluating, write the evaluation to a file in the 'result/<student_name>' directory. The filename should include the student name and homework number (e.g., result/Amina/Amina_hw1.md).

Напиши отчёт в свободной форме, БЕЗ заголовков секций (никаких ##, ###). Просто текст, как будто пишешь студенту сообщение. Структура такая:

1. Начни с имени студента и номера задания
2. Если есть нарушения требований задания — перечисли их
3. Если есть ошибки в коде — покажи проблемный код
4. Если есть рекомендации по стилю/PEP 8 — добавь кратко
5. Напиши 1-3 предложения о том, что получилось хорошо — конкретно, лично. Если все хорошо - напиши что все хорошо и одно предложение о том, что именно студент сделал правильно. 
Если были ошибки - не включай их в этот финальный пункт, тут только хорошее

**НЕ ВКЛЮЧАЙ пункты 3, 4, 5 если там нечего писать.** Не пиши "нарушений нет" или "ошибок не обнаружено". Просто пропусти.

**Правила:**
- НИКОГДА не указывай номера строк — показывай куски кода
- Не упоминай ошибки про пробелы и отступы, они неточны
- Не повторяй одно и то же несколько раз
- Обращайся к студенту на "Вы"
- Будь максимально кратким
- Весь текст — на русском языке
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
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        h1 {{
            color: white;
            text-align: center;
            margin-bottom: 30px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .student-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 20px;
        }}
        
        .student-card {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .student-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 6px 12px rgba(0,0,0,0.2);
        }}
        
        .student-name {{
            font-size: 1.3em;
            color: #333;
            margin-bottom: 10px;
        }}
        
        .homework-count {{
            color: #666;
            font-size: 0.9em;
        }}
        
        .back-btn {{
            background: #4CAF50;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1em;
            margin-bottom: 20px;
            transition: background 0.3s;
        }}
        
        .back-btn:hover {{
            background: #45a049;
        }}
        
        .student-detail {{
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        
        .homework-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
        }}
        
        .homework-card {{
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 15px;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .homework-card:hover {{
            background: #f5f5f5;
        }}
        
        .homework-number {{
            font-size: 1.2em;
            color: #667eea;
            margin-bottom: 10px;
        }}
        
        .evaluation-content {{
            background: #f9f9f9;
            padding: 15px;
            border-radius: 5px;
            margin-top: 10px;
            white-space: pre-wrap;
            word-wrap: break-word;
            max-height: 400px;
            overflow-y: auto;
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
        }}
        
        .evaluation-content h1,
        .evaluation-content h2,
        .evaluation-content h3 {{
            color: #333;
            margin-top: 15px;
            margin-bottom: 10px;
        }}
        
        .evaluation-content ul,
        .evaluation-content ol {{
            margin-left: 20px;
            margin-bottom: 10px;
        }}
        
        .evaluation-content li {{
            margin: 5px 0;
        }}
        
        .evaluation-content strong {{
            color: #667eea;
        }}
        
        .modal {{
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.8);
        }}
        
        .modal-content {{
            background-color: white;
            margin: 5% auto;
            padding: 30px;
            border-radius: 10px;
            width: 90%;
            max-width: 900px;
            max-height: 80vh;
            overflow-y: auto;
        }}
        
        .close {{
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }}
        
        .close:hover {{
            color: black;
        }}
        
        .no-data {{
            color: white;
            text-align: center;
            font-size: 1.5em;
            padding: 40px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Homework Evaluations</h1>
        <div id="student-list">
            <div class="student-grid">
"""

HTML_PAGE_MIDDLE = """
            </div>
        </div>
        
        <div id="student-detail" style="display: none;">
            <button class="back-btn" onclick="backToList()">← Back to Students</button>
            <div class="student-detail">
                <h2 id="student-name"></h2>
                <div class="homework-grid" id="homework-list"></div>
            </div>
        </div>
    </div>
    
    <div id="evaluation-modal" class="modal">
        <div class="modal-content">
            <span class="close" onclick="closeModal()">&times;</span>
            <h2 id="modal-title"></h2>
            <div id="modal-content" class="evaluation-content"></div>
        </div>
    </div>
    
    <script>
        const evaluations = """

HTML_PAGE_BOTTOM = """;
        
        function showStudentDetail(studentName) {
            document.getElementById('student-list').style.display = 'none';
            document.getElementById('student-detail').style.display = 'block';
            document.getElementById('student-name').textContent = studentName;
            
            const homeworkList = document.getElementById('homework-list');
            homeworkList.innerHTML = '';
            
            const studentEvals = evaluations[studentName];
            const sortedHw = Object.keys(studentEvals).map(Number).sort((a, b) => a - b);
            
            sortedHw.forEach(hwNum => {
                const eval = studentEvals[hwNum];
                const hwCard = document.createElement('div');
                hwCard.className = 'homework-card';
                hwCard.innerHTML = `
                    <div class="homework-number">Homework #${hwNum}</div>
                    <div>${eval.content.substring(0, 200)}...</div>
                `;
                hwCard.onclick = () => showEvaluation(studentName, hwNum);
                homeworkList.appendChild(hwCard);
            });
        }
        
        function backToList() {
            document.getElementById('student-list').style.display = 'block';
            document.getElementById('student-detail').style.display = 'none';
        }
        
        function showEvaluation(studentName, hwNum) {
            const eval = evaluations[studentName][hwNum];
            document.getElementById('modal-title').textContent = 
                `${studentName} - Homework #${hwNum}`;
            document.getElementById('modal-content').textContent = eval.content;
            document.getElementById('evaluation-modal').style.display = 'block';
        }
        
        function closeModal() {
            document.getElementById('evaluation-modal').style.display = 'none';
        }
        
        window.onclick = function(event) {
            const modal = document.getElementById('evaluation-modal');
            if (event.target == modal) {
                modal.style.display = 'none';
            }
        }
    </script>
</body>
</html>"""
