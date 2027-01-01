"""Проверка index.html: баланс тегов и синтаксис встроенного JavaScript."""
import pathlib
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

VOID = {"meta", "link", "br", "img", "input", "hr", "source", "wbr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors = [], []
        self.in_raw = None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.in_raw = tag
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.in_raw = None
        if not self.stack or self.stack[-1][0] != tag:
            self.errors.append(f"закрывающий </{tag}> без пары на строке {self.getpos()[0]}")
            return
        self.stack.pop()


def main(path):
    html = pathlib.Path(path).read_text(encoding="utf-8")
    problems = []

    parser = Balance()
    parser.feed(html)
    problems += parser.errors
    problems += [f"не закрыт <{t}> (строка {p[0]})" for t, p in parser.stack]

    if re.search(r"(localhost|127\.0\.0\.1)", html):
        problems.append("в коде есть ссылки на localhost/127.0.0.1")

    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    if not scripts:
        problems.append("не найден блок <script>")
    for n, code in enumerate(scripts, 1):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(code)
        res = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
        if res.returncode != 0:
            problems.append(f"синтаксическая ошибка в script #{n}:\n{res.stderr}")

    if problems:
        print("Найдены проблемы:")
        for p in problems:
            print(" -", p)
        return 1
    print("index.html: теги сбалансированы, JavaScript корректен")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "index.html"))
