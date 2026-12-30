"""Run from the project folder: python -m scripts.seed_data  (safe to run again)."""
import os
from werkzeug.security import generate_password_hash
from app import create_app

# language: (notes, example, explanation, output, practice)
L = {
"Python": ("Indentation marks blocks. Variables need no type.\nTypes: int, float, str, list. Operators: + - * / == and or.\nUse if/elif/else, for, while, def, class.",
  'name = "Asha"\nfor i in range(2):\n    print("Hi", name)', "range(2) repeats the loop twice.", "Hi Asha\nHi Asha",
  "Beginner: read two integers and print the sum. Input 2, 3 -> 5\nIntermediate: reverse a string. Input abc -> cba"),
"Java": ("Code lives in classes and starts at main.\nTypes: int, double, boolean, String. Supports OOP.",
  'public class Main {\n  public static void main(String[] args) {\n    int x = 5;\n    System.out.println(x * 2);\n  }\n}', "Declares an int and prints its double.", "10",
  "Beginner: check even or odd. 4 -> Even\nIntermediate: largest value in an array. 1 9 3 -> 9"),
"C": ("Procedural, compiled language. Declare a type for each variable. Arrays are fixed size; strings are char arrays.",
  '#include <stdio.h>\nint main(void) {\n    for (int i = 1; i <= 3; i++) printf("%d ", i);\n    return 0;\n}', "A for loop prints 1 to 3.", "1 2 3",
  "Beginner: add two numbers. 2 3 -> 5\nIntermediate: factorial. 4 -> 24"),
"C++": ("Extends C with classes, references and the standard library (vector, string).",
  '#include <iostream>\nint main() {\n    std::cout << 7 / 2;\n}', "Integer division drops the fraction.", "3",
  "Beginner: print 1 to N. 3 -> 1 2 3\nIntermediate: make a Rectangle class. 2 3 -> area 6"),
"SQL": ("Queries relational tables: SELECT, WHERE, ORDER BY, GROUP BY, JOIN.",
  "SELECT 2 + 3 AS total;", "Computes a column named total.", "total\n5",
  "Beginner: list students with marks above 50.\nIntermediate: average marks per department."),
"JavaScript": ("Runs in browsers and Node.js. Use let and const. Functions are values.",
  "const sq = n => n * n;\nconsole.log(sq(4));", "An arrow function returns the square.", "16",
  "Beginner: sum an array. [1,2,3] -> 6\nIntermediate: count vowels. hello -> 2"),
}

def seed(db, email, password):
    if len(password) < 8:
        raise SystemExit("Set ADMIN_PASSWORD (8+ characters) in .env")
    db.users.update_one({"email": email.lower()}, {"$setOnInsert": {"name": "Admin", "role": "admin",
        "password": generate_password_hash(password), "completed": []}}, upsert=True)
    for lang, values in L.items():
        title = f"{lang} basics"
        db.learning_modules.update_one({"title": title}, {"$setOnInsert": dict(
            zip(("notes", "example", "explanation", "output", "practice"), values), language=lang)}, upsert=True)
        mid = db.learning_modules.find_one({"title": title})["_id"]
        answer = values[3]
        quizzes = [("output", f"{lang}: predict the output", [{"prompt": "What does this print?", "code": values[1], "answer": answer}])]
        if lang == "Python":
            quizzes += [
              ("mcq", "Python quiz", [{"prompt": "Which keyword defines a function?", "options": ["func", "def", "fn", "lambda_"], "answer": "def"},
                                      {"prompt": "Type of 3.5?", "options": ["int", "str", "float", "list"], "answer": "float"}]),
              ("coding", "Python coding: add", [{"prompt": "Read two integers, one per line, and print their sum.",
                  "tests": [{"input": "2\n3", "output": "5"}, {"input": "-1\n1", "output": "0"}]}]),
              ("debugging", "Python debugging", [{"prompt": "Fix this program so it prints the square of the input.",
                  "code": "n = input()\nprint(n * n)", "tests": [{"input": "4", "output": "16"}]}])]
        for kind, name, qs in quizzes:
            db.assessments.update_one({"title": name}, {"$setOnInsert": {"type": kind, "module_id": mid, "questions": qs}}, upsert=True)

if __name__ == "__main__":
    app = create_app()
    seed(app.db, os.getenv("ADMIN_EMAIL", "admin@example.com"), os.getenv("ADMIN_PASSWORD", ""))
    print("Sample data ready.")
