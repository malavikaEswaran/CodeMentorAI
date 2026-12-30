# CodeMentor AI

## Setup (Windows, VS Code)
1. Right-click the ZIP, choose Extract All. In VS Code: File > Open Folder > CodeMentorAI (the folder containing run.py).
2. Install Python 3.10+ (tick "Add to PATH"). Open Terminal > New Terminal:

       python -m venv venv
       venv\Scripts\python -m pip install -r requirements.txt

3. MongoDB Atlas: create a free cluster, add a database user (Database Access), add your IP (Network Access), then Connect > Drivers and copy the URI.
4. `copy .env.example .env` and fill in every value. URL-encode special characters in the database password.
5. For coding and debugging tests, install Docker Desktop, start it, then run `docker pull python:3.12-alpine`.
6. Load data and start:

       venv\Scripts\python -m scripts.seed_data
       venv\Scripts\python run.py

7. Student: http://127.0.0.1:5000  Admin: http://127.0.0.1:5000/admin/login (email and password from .env).

## Try every feature
- Register, log in, open a module, mark it complete (its reminder disappears).
- Take the Python quiz, output, coding (`print(int(input())+int(input()))`) and debugging (`n=int(input())` / `print(n*n)`) tests.
- Check the dashboard scores, chart and advice.
- Log in as admin: add, edit or delete modules and assessments; view students and results.
- Automated tests: `venv\Scripts\python -m pytest`

## Design notes
- Collections: users (role = student/admin), learning_modules (notes, example, practice), assessments (embedded questions, module_id), submissions (student_id, module_id, assessment_id).
- Performance, recommendations and reminders are calculated from these, not stored.
- The decision tree only reproduces fixed score bands (40/60/80). It is rule-based, not advanced AI.
- Code tests run Python only, inside a network-less, limited Docker container. This is suitable for a local demo, not a hardened public judge.
- Run locally only.
