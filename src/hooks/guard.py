#!/usr/bin/env python3
"""Hook PreToolUse: chặn các lệnh khó hoàn tác trước khi Claude chạy chúng.

Bốn nhóm: xoá hàng loạt, xoá database / volume Docker, push nhánh chính, đọc mật khẩu và khoá.
Chặn = in lý do ra stderr và thoát mã 2. Đây là dây an toàn cho lỗi thường gặp, không phải sandbox:
lệnh giấu trong script Python, Makefile hay alias không bị bắt.

Kiểm sau khi sửa: python3 tests/test_guard.py trong repo claude-workflow.
"""
import json
import os
import re
import subprocess
import sys

PROTECTED_BRANCH = re.compile(r"(main|master|develop)(-v\d+)?")
TEMP_ROOTS = ("/tmp", "/var/tmp", "/private/tmp", "/private/var/tmp")  # /private: /tmp thật trên macOS
# Thư mục sinh lại được, xoá thoải mái.
CACHE_DIRS = {"__pycache__", "node_modules", ".pytest_cache", ".mypy_cache", ".ruff_cache", "htmlcov",
              "playwright-report", "test-results", ".venv", "tmp"}
SHELLS = {"bash", "sh", "zsh", "dash"}
SQL_CLIENTS = {"psql", "mysql", "mariadb", "sqlite3", "duckdb"}
READERS = {"cat", "less", "more", "head", "tail", "grep", "egrep", "fgrep", "rg", "sed", "awk", "gawk", "cut",
           "sort", "uniq", "tac", "nl", "bat", "strings", "xxd", "od", "hexdump", "base64", "jq", "yq", "diff",
           "cp", "mv", "scp", "rsync", "curl", "wget", "tar", "zip", "tee", "vim", "nano", "python", "python3"}
PATTERN_FIRST = {"grep", "egrep", "fgrep", "rg", "sed", "awk", "gawk", "jq", "yq"}
WRAPPERS = {"sudo", "env", "timeout", "nice", "nohup", "time", "command", "exec", "stdbuf", "setsid", "ionice",
            "xargs", "sg"}
WRAPPER_VALUE_OPTS = {"sudo": {"-u", "-g"}, "env": {"-u", "-C"}, "timeout": {"-s", "-k"}, "nice": {"-n"},
                      "ionice": {"-c", "-n"}, "xargs": {"-I", "-n", "-P", "-L", "-d", "-a", "-s"}}
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{"}
REDIRECTS = {"<", ">", ">>", ">|", "<>"}


class Blocked(Exception):
    pass


# ---------------------------------------------------------------- tách lệnh shell

def close_paren(text, i):
    """Vị trí dấu ) đóng của $( mở ngay trước i."""
    depth, quote = 1, ""
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            i += 1
        elif quote:
            quote = "" if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if not depth:
                return i
        i += 1
    return len(text)


def split_shell(text):
    """Trả (các lệnh đơn dạng list token, các lệnh con nằm trong $(...) hoặc `...`)."""
    segments, subs, tokens = [], [], []
    word, started, i = "", False, 0

    def end_word():
        nonlocal word, started
        if started:
            tokens.append(word)
        word, started = "", False

    def end_segment():
        nonlocal tokens
        end_word()
        if tokens:
            segments.append(tokens)
        tokens = []

    quote = ""
    while i < len(text):
        c = text[i]
        if quote == "'":
            if c == "'":
                quote = ""
            else:
                word += c
        elif c == "\\" and i + 1 < len(text):
            i += 1
            if text[i] != "\n":
                if quote == '"' and text[i] not in '$`"\\':
                    word += "\\"
                word += text[i]
                started = True
        elif text.startswith("$(", i):
            end = close_paren(text, i + 2)
            subs.append(text[i + 2:end])
            word += "$(...)"
            started, i = True, end
        elif c == "`":
            end = text.find("`", i + 1)
            end = len(text) if end < 0 else end
            subs.append(text[i + 1:end])
            word += "$(...)"
            started, i = True, end
        elif quote == '"':
            if c == '"':
                quote = ""
            else:
                word += c
        elif c in "'\"":
            quote, started = c, True
        elif c == "#" and not started:
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            continue
        elif c in " \t\r":
            end_word()
        elif c in "<>":
            if word.isdigit():
                word, started = "", False
            end_word()
            op = c
            while i + 1 < len(text) and text[i + 1] in "<>|&" and len(op) < 3:
                i += 1
                op += text[i]
            tokens.append(op)
        elif c == "&" and i + 1 < len(text) and text[i + 1] == ">":
            end_word()
        elif c in ";|&()\n":
            end_segment()
        else:
            word += c
            started = True
        i += 1
    end_segment()
    return segments, subs


HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1")


def take_heredocs(text):
    """Bỏ thân heredoc khỏi lệnh (nó là dữ liệu); trả (lệnh còn lại, [(dòng mở, thân)])."""
    lines, kept, docs, i = text.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for match in HEREDOC.finditer(line):
            ends = [j for j in range(i, len(lines)) if lines[j].strip() == match.group(2)]
            if ends:
                docs.append((line, "\n".join(lines[i:ends[0]])))
                i = ends[0] + 1
    return "\n".join(kept), docs


# ---------------------------------------------------------------- đường dẫn

class Scope:
    def __init__(self, cwd, variables=None):
        self.cwd = cwd
        self.vars = {"HOME": os.path.expanduser("~"), "PWD": cwd, **(variables or {})}

    def expand(self, token):
        def value(match):
            name = match.group(1) or match.group(2)
            return self.vars.get(name, match.group(0))
        token = re.sub(r"\$(?:\{(\w+)\}|(\w+))", value, token)
        if token == "~" or token.startswith("~/"):
            token = os.path.expanduser("~") + token[1:]
        return token

    def path(self, token):
        """Đường dẫn tuyệt đối, hoặc None khi còn biến chưa biết."""
        token = self.expand(token)
        if "$" in token:
            return None
        full = os.path.normpath(os.path.join(self.cwd, token))
        # Theo symlink của thư mục cha: rm xoá chính symlink, nhưng nằm ở đâu thì tính theo nơi thật.
        return os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full))


def is_temp(path):
    return bool(path) and any(path.startswith(root + "/") and path != root + "/*" for root in TEMP_ROOTS)


def is_disposable(path):
    return bool(path) and (is_temp(path) or any(part in CACHE_DIRS for part in path.split("/")[2:]))


SECRET_NAMES = {".credentials.json", "credentials.json", ".netrc", ".pgpass", ".git-credentials", "kubeconfig"}
SECRET_SUFFIXES = (".key", ".pem", ".p12", ".pfx")
SECRET_PLACES = ("/.aws/", "/.kube/", "/.config/gh/hosts.yml", "/.docker/config.json")


def is_secret(token):
    path = token.split(":", 1)[1] if re.match(r"[\w./@^~-]+:[^/]", token) else token
    name = os.path.basename(path.rstrip("/"))
    if "/.ssh/" in path or path.endswith("/.ssh"):
        return not (name.endswith(".pub") or name in {"config", "known_hosts", "authorized_keys"})
    if re.match(r"\.env($|[.*?\[])", name):
        return not name.endswith((".example", ".sample", ".template", ".dist"))
    if name.endswith(".pem") and (path.startswith(TEMP_ROOTS) or re.search(r"(^|[-_.])(ca|cacert|cert|chain|bundle)", name)):
        return False  # chứng chỉ công khai của website, không phải khoá riêng
    if name.endswith(SECRET_SUFFIXES):
        return "/site-packages/" not in path and "/certs/" not in path
    return name in SECRET_NAMES or any(place in path for place in SECRET_PLACES)


# ---------------------------------------------------------------- luật từng nhóm

def check_rm(args, scope, from_xargs):
    options = [a for a in args if a.startswith("-") and a != "-"]
    targets = [a for a in args if not a.startswith("-")]
    recursive = any(o in ("--recursive",) or (not o.startswith("--") and re.search("[rR]", o)) for o in options)
    if from_xargs:
        raise Blocked("xoá hàng loạt: danh sách file cho rm đến từ lệnh khác, không biết trước sẽ xoá gì")
    for target in targets:
        path = scope.path(target)
        if is_disposable(path):
            continue
        if recursive:
            raise Blocked(f"xoá hàng loạt: rm cả thư mục «{target}»")
        if re.search(r"[*?\[]", target):
            raise Blocked(f"xoá hàng loạt: rm theo mẫu «{target}»")


def check_find(args, scope):
    if "-empty" in args and "-o" not in args and "-exec" not in args:
        return  # chỉ xoá thư mục / file rỗng
    deletes = "-delete" in args or any(
        a in ("-exec", "-execdir", "-ok") and os.path.basename((args[i + 1:] or [""])[0]) in ("rm", "shred")
        for i, a in enumerate(args))
    if not deletes:
        return
    roots = []
    for arg in args:
        if arg.startswith(("-", "(", "!")):
            break
        roots.append(arg)
    names = [args[i + 1] for i, a in enumerate(args[:-1]) if a in ("-name", "-path")]
    if roots and all(is_disposable(scope.path(r)) for r in roots):
        return
    if names and "-o" not in args and all(n in CACHE_DIRS or n == "*.pyc" for n in names):
        return
    raise Blocked("xoá hàng loạt bằng find")


SQL_DROP = re.compile(r"\bdrop\s+(database|schema|table|owned|view|materialized\s+view)\b|\btruncate\b", re.I)
SQL_CHANGE = re.compile(r"\b(delete\s+from|update\s+[\w.\"]+\s+set)\b", re.I)


def check_sql(text):
    text = re.sub(r"--[^\n]*|/\*.*?\*/", " ", text, flags=re.S)
    if match := SQL_DROP.search(text):
        raise Blocked(f"xoá dữ liệu trong database: {match.group(0).upper()}")
    for statement in text.split(";"):
        if SQL_CHANGE.search(statement) and not re.search(r"\bwhere\b", statement, re.I):
            raise Blocked("DELETE / UPDATE không có WHERE: đổi mọi dòng của bảng")


def git_output(cwd, *args):
    try:
        done = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5)
        return done.stdout.strip() if done.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def check_push(args, cwd):
    options = [a for a in args if a.startswith("-")]
    if any(o.startswith("--force") or (not o.startswith("--") and "f" in o) for o in options):
        raise Blocked("force-push: ghi đè lịch sử trên GitHub")
    if {"--mirror", "--all", "--branches"} & set(options):
        raise Blocked("push mọi nhánh, gồm cả nhánh chính")
    if "--delete" in options or "-d" in options:
        raise Blocked("xoá nhánh trên GitHub")
    names, skip = [], False
    for arg in args:
        if skip:
            skip = False
        elif arg in ("-o", "--push-option", "--repo", "--receive-pack"):
            skip = True
        elif not arg.startswith("-"):
            names.append(arg)
    refs = names[1:]
    if not refs:
        if "--tags" in options:
            return
        refs = ["HEAD"]
        push_to = git_output(cwd, "rev-parse", "--abbrev-ref", "@{push}")
        if push_to:
            refs.append(push_to.split("/", 1)[-1])
    for ref in refs:
        if ref.startswith("+"):
            raise Blocked("force-push: ghi đè lịch sử trên GitHub")
        if ref.startswith(":"):
            raise Blocked("xoá nhánh trên GitHub")
        target = ref.split(":")[-1]
        if target in ("HEAD", "@"):
            target = git_output(cwd, "symbolic-ref", "--short", "HEAD")
        if PROTECTED_BRANCH.fullmatch(target.removeprefix("refs/heads/")):
            raise Blocked(f"push thẳng vào nhánh chính «{target}»; hãy tạo nhánh riêng rồi mở PR")


def check_git(args, scope):
    cwd = scope.cwd
    while args and args[0].startswith("-"):
        if args[0] == "-C" and len(args) > 1:
            cwd = scope.path(args[1]) or cwd
        args = args[2:] if args[0] in ("-C", "-c", "--git-dir", "--work-tree") else args[1:]
    if not args:
        return
    verb, rest = args[0], args[1:]
    short = "".join(a[1:] for a in rest if re.match(r"-[a-zA-Z]", a))
    if verb == "push":
        check_push(rest, cwd)
    elif verb in ("reset", "clean", "restore", "checkout") and is_temp(os.path.realpath(cwd) + "/"):
        return  # bản sao tạm
    elif verb == "reset" and "--hard" in rest:
        raise Blocked("git reset --hard: mất thay đổi chưa commit")
    elif verb == "clean" and ("f" in short or "--force" in rest) and "n" not in short and "--dry-run" not in rest:
        raise Blocked("git clean: xoá file chưa đưa vào Git")
    elif verb == "stash" and rest[:1] in (["drop"], ["clear"]):
        raise Blocked("git stash drop / clear: mất thay đổi đã cất")
    elif verb == "restore" and ("--staged" not in rest and "S" not in short or "--worktree" in rest or "W" in short):
        raise Blocked("git restore: mất thay đổi chưa commit của file")
    elif verb == "checkout" and ("--" in rest or "." in rest or "f" in short or "--force" in rest):
        raise Blocked("git checkout file: mất thay đổi chưa commit")
    elif verb in ("show", "diff", "add", "cat-file") and any(is_secret(a) for a in rest):
        raise Blocked("file mật khẩu / khoá")


def check_docker(args, scope):
    words = [a for a in args if not a.startswith("-")]
    pairs = set(zip(words, words[1:]))
    if pairs & {("volume", "rm"), ("volume", "remove"), ("volume", "prune"), ("system", "prune")}:
        raise Blocked("xoá volume Docker: volume là nơi chứa dữ liệu database, máy này dùng chung")
    if pairs & {("container", "prune"), ("image", "prune"), ("network", "prune"), ("builder", "prune")}:
        raise Blocked("docker prune: dọn đồ của mọi người trên máy dùng chung")
    if "down" in words and any(a == "--volumes" or re.match(r"-[a-z]*v", a) for a in args[args.index("down"):]):
        raise Blocked("docker compose down -v: xoá volume chứa dữ liệu database")
    if "rm" in words:
        after = args[args.index("rm"):]
        if any(a == "--volumes" or re.match(r"-[a-z]*v", a) for a in after):
            raise Blocked("docker rm -v: xoá cả volume dữ liệu")
        if any("$(...)" in a for a in after):
            raise Blocked("xoá hàng loạt container: danh sách lấy từ lệnh khác")
    if "exec" in words:
        inner = args[args.index("exec") + 1:]
        while inner and inner[0].startswith("-"):
            has_value = inner[0] in ("-u", "--user", "-e", "--env", "-w", "--workdir", "--env-file", "--index")
            inner = inner[2 if has_value else 1:]
        check_segment(inner[1:], Scope("/", {}))


def check_segment(tokens, scope):
    """Kiểm một lệnh đơn; trả tên chương trình thật sau khi bóc sudo, timeout, env…"""
    tokens = list(tokens)
    args, i = [], 0
    while i < len(tokens):  # tách chuyển hướng: chỉ chiều đọc là quan trọng
        if tokens[i] == "<" and i + 1 < len(tokens) and is_secret(scope.expand(tokens[i + 1])):
            raise Blocked(f"file mật khẩu / khoá «{tokens[i + 1]}»")
        if tokens[i] in REDIRECTS:
            i += 2
            continue
        args.append(tokens[i])
        i += 1
    from_xargs = False
    while args:
        head = os.path.basename(args[0])
        if match := re.match(r"(\w+)=(.*)$", args[0], re.S):
            scope.vars[match.group(1)] = scope.expand(match.group(2))
            args = args[1:]
        elif head in KEYWORDS:
            args = args[1:]
        elif head in WRAPPERS:
            from_xargs = from_xargs or head == "xargs"
            args = args[1:]
            while args and args[0].startswith("-"):
                args = args[2 if args[0] in WRAPPER_VALUE_OPTS.get(head, ()) else 1:]
            if head in ("timeout", "sg"):
                args = args[1:]
                if head == "sg":
                    check_command(" ".join(a for a in args if a != "-c"), scope)
                    return head
        else:
            break
    if not args:
        return ""
    program, rest = os.path.basename(scope.expand(args[0])), args[1:]

    if program == "cd":
        scope.cwd = scope.path(rest[0]) or scope.cwd if rest else scope.vars["HOME"]
    elif program == "rm":
        check_rm(rest, scope, from_xargs)
    elif program == "find":
        check_find(rest, scope)
    elif program == "shred" or program.startswith("mkfs") or \
            program == "dd" and any(a.startswith("of=/dev/") and a != "of=/dev/null" for a in rest):
        raise Blocked(f"xoá không khôi phục được: {program}")
    elif program == "rsync" and any(a.startswith("--del") for a in rest) and not is_temp(scope.path(rest[-1])):
        raise Blocked("rsync --delete: xoá file ở thư mục đích")
    elif program == "git":
        check_git(rest, scope)
    elif program == "gh" and rest[:2] == ["pr", "merge"]:
        raise Blocked("merge PR: việc này do người làm")
    elif program == "gh" and rest[:2] in (["repo", "delete"], ["auth", "token"]):
        raise Blocked("gh " + " ".join(rest[:2]))
    elif program in ("docker", "podman"):
        check_docker(rest, scope)
    elif program == "docker-compose":
        check_docker(["compose", *rest], scope)
    elif program == "dropdb":
        raise Blocked("dropdb: xoá database")
    elif program == "redis-cli" and any(a.upper() in ("FLUSHALL", "FLUSHDB") for a in rest):
        raise Blocked("xoá toàn bộ Redis")
    elif program in SHELLS or program in ("eval", "ssh"):
        if program == "eval":
            check_command(" ".join(rest), scope)
        elif program == "ssh":
            check_command(" ".join([a for a in rest if not a.startswith("-")][1:]), Scope("/", {}))
        else:
            for i, arg in enumerate(rest[:-1]):
                if re.match(r"-[a-z]*c$", arg):
                    check_command(rest[i + 1], scope)
                    break
    if program in SQL_CLIENTS:
        check_sql(" ".join(rest))
    if program in READERS:
        operands = [a for a in rest if not a.startswith("-")]
        if program in PATTERN_FIRST and not any(a in ("-e", "-f") for a in rest):
            operands = operands[1:]
        if program in ("cp", "mv") and len(operands) > 1:
            operands = operands[:-1]
        for operand in operands:
            name = scope.expand(operand).lstrip("@")
            if is_secret(name) and is_secret(scope.path(name) or name):
                raise Blocked(f"file mật khẩu / khoá «{operand}»")
    return program


def check_command(text, scope, depth=0):
    if depth > 8:
        raise Blocked("lệnh lồng quá sâu, không kiểm được")
    text, docs = take_heredocs(text)
    segments, subs = split_shell(text)
    programs = {check_segment(s, scope) for s in segments}
    # SQL đưa vào qua pipe: echo "DROP ..." | psql
    if any(re.search(rf"\b{client}\b", " ".join(s)) for s in segments for client in SQL_CLIENTS) and "|" in text:
        for segment in segments:
            if os.path.basename(segment[0]) in ("echo", "printf"):
                check_sql(" ".join(segment))
    # sh nhận lệnh qua pipe
    if programs & SHELLS and "|" in text:
        for segment in segments:
            if os.path.basename(segment[0]) in ("echo", "printf"):
                check_command(" ".join(segment[1:]), Scope(scope.cwd, scope.vars), depth + 1)
    for sub in subs:
        check_command(sub, Scope(scope.cwd, scope.vars), depth + 1)
    for line, body in docs:
        words = set(re.findall(r"[\w-]+", HEREDOC.sub(" ", line)))
        if words & SQL_CLIENTS:
            check_sql(body)
        elif words & SHELLS and not re.search(r"\.(ba|z)?sh\b", line):
            check_command(body, Scope(scope.cwd, scope.vars), depth + 1)


def reason_to_block(payload):
    """Lý do chặn, hoặc None khi được phép."""
    tool, data = payload.get("tool_name", ""), payload.get("tool_input") or {}
    try:
        if "command" in data:
            check_command(str(data["command"]), Scope(payload.get("cwd") or os.getcwd()))
        elif tool in ("Read", "Edit", "Write", "NotebookEdit", "Grep"):
            for key in ("file_path", "notebook_path", "path", "glob"):
                value = str(data.get(key) or "")
                if value and (is_secret(value) or is_secret(os.path.realpath(os.path.expanduser(value)))):
                    raise Blocked(f"file mật khẩu / khoá «{value}»")
    except Blocked as blocked:
        return str(blocked)
    return None


def main():
    try:
        reason = reason_to_block(json.load(sys.stdin))
    except Exception as error:  # hook hỏng thì chặn và nói rõ, không âm thầm cho qua
        reason = f"guard.py bị lỗi ({type(error).__name__}: {error}); báo người dùng sửa ~/.claude/hooks/guard.py"
    if reason:
        print(f"[guard] Đã chặn: {reason}.\nĐừng tìm cách khác để làm cùng việc này. Nếu thật sự cần, hãy đưa "
              "người dùng đúng lệnh, nói nó thay đổi gì, để họ tự chạy trong terminal. Riêng việc dọn kết quả cũ do "
              "chính bạn tạo: đổi tên bằng mv sang <tên>.bak-<ngày> thay vì xoá, rồi báo người dùng.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
