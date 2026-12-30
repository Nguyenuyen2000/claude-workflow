#!/usr/bin/env python3
"""Test cho guard.py. Chỉ đưa chuỗi lệnh cho hook đọc, không chạy lệnh nào trong danh sách."""
import json
import os
import subprocess
import sys
import tempfile

os.environ["HOME"] = "/home/ban"  # kết quả không phụ thuộc máy đang chạy
sys.dont_write_bytecode = True
HOOKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "hooks")
sys.path.insert(0, HOOKS)
from guard import reason_to_block  # noqa: E402

BLOCK = r"""
rm -rf data
rm -fr ./out
rm -r -f out
rm --recursive out
sudo rm -rf /var/lib/x
/bin/rm -rf ~
rm -rf "$HOME/du-lieu"
rm -rf $UNKNOWN/x
rm -rf /tmp/../home/ban/x
rm -rf /tmp
rm -rf /tmp/*
rm *.json
rm -f out/*
cd /tmp/a && cd /home/ban && rm -rf b
ls && rm -rf out
ls; rm -rf out
echo a#b; rm -rf out
if true; then rm -rf out; fi
(rm -rf out)
echo "$(rm -rf out)"
echo `rm -rf out`
bash -c 'rm -rf out'
bash -lc "cd x && rm -rf out"
timeout 10 rm -rf out
env A=1 rm -rf out
D=/home/ban/x; rm -rf $D
find . -name '*.json' -delete
find . -type f -exec rm {} +
ls | xargs rm
find . | xargs -n 1 rm -f
echo 'rm -rf out' | bash
rsync -a --delete a/ b/
git reset --hard
git reset --hard HEAD~1
git clean -fd
git checkout -- .
git checkout .
git restore a.py
git stash drop
git push origin main
git push origin HEAD:develop
git push origin feat/x:refs/heads/develop-v2
git push -u origin master
git push --force
git push -f origin feat/x
git push --force-with-lease origin feat/x
git push origin +feat/x
git push origin :feat/x
git push --all
git -C /home/ban/du-an push origin develop-v2
gh pr merge 12
psql -c "DROP TABLE a"
psql -c "drop schema x cascade"
psql -c 'TRUNCATE a'
psql -c "DELETE FROM a"
psql -c "UPDATE a SET b=1"
psql -c "DELETE FROM a; SELECT 1 WHERE true"
docker exec -it db psql -U u -c "DROP DATABASE x"
docker compose exec -T db psql -c "TRUNCATE a"
echo "DROP TABLE a" | psql
echo "DROP TABLE a" | docker exec -i db psql
dropdb x
redis-cli FLUSHALL
docker volume rm x
docker volume prune -f
docker system prune -a
docker compose down -v
docker compose -f a.yaml down --volumes
docker-compose down -v
docker rm -fv x
docker rm -f $(docker ps -aq)
sg docker -c "docker volume rm x"
cat .env
cat deploy/.env
cat deploy/.env.local
cat .env*
grep PASSWORD deploy/.env
head -3 < .env
cp .env /tmp/x
base64 ~/.ssh/id_ed25519
cat ~/.claude/.credentials.json
cat ~/.config/gh/hosts.yml
git show HEAD:.env
gh auth token
cat server.key
cat deploy/server.pem
cat ~/.ssh/ca-key
rm -rf .venv out
cd /tmp/a && git stash drop
find out -type f -delete
"""

ALLOW = r"""
rm a.txt
rm -f a.txt b.txt
rm -rf /tmp/claude-1002/x
rm -rf /tmp/a/*
cd /tmp/a && rm -rf b
D=/tmp/a; rm -rf "$D/b"
rm -rf node_modules
rm -rf .venv && python3 -m venv .venv
rm -rf out/anh/tmp
find out -type d -empty -delete
cd /tmp/a && git checkout -q -- . && git clean -fdq
cd /tmp/a; curl --cacert gs.pem https://x.vn
curl --cacert ca-bundle-gov.pem https://x.vn
rm -rf frontend/node_modules/.vite
rm -r backend/__pycache__
find . -name __pycache__ -exec rm -r {} +
find . -name '*.pyc' -delete
find . -name '*.json'
grep -rn "rm -rf" docs
echo "rm -rf out"
echo 'DROP TABLE a'
grep "DROP TABLE" backend/migrations -r
git commit -m "fix: stop rm -rf and DROP TABLE"
git status
git diff -- a.py
git checkout -b feat/x
git checkout feat/x
git restore --staged a.py
git clean -nd
git stash
git reset HEAD a.py
git push origin feat/x
git push -u origin fix/main-menu
git push origin v1.0 --tags
gh pr view 12
psql -c "SELECT * FROM a"
psql -c "DELETE FROM a WHERE id=1"
psql -c "UPDATE a SET b=1 WHERE id=1"
docker ps
docker compose down
docker compose -f a.yaml --env-file deploy/.env up -d
docker compose logs -f api
docker rm old
docker run --rm -v /a:/b img ls
docker exec db psql -c "select count(*) from a"
make lint
make clean
cat .env.example
cp deploy/.env.example deploy/.env
ls -la .env
grep -n .env Makefile
cat .venv/lib/python3.12/site-packages/certifi/cacert.pem
cat ~/.ssh/config
python3 - < a.py
python3 -c "print(1 << 2)"
for f in a b; do echo $f > /dev/null 2>&1; done
make test 2>&1 | tail -5
jq '.env' ~/.claude/settings.json
cat backend/service/credentials.py
"""

HEREDOC_ALLOW = ["cat > a.md <<'EOF'\nrm -rf out\nDROP TABLE a;\nEOF\nls",
                 "git commit -m \"$(cat <<'EOF'\nfix: rm -rf\nEOF\n)\"",
                 "cat > a.sh <<'EOF'\nrm -rf out\nEOF"]
HEREDOC_BLOCK = ["psql <<EOF\nDROP TABLE a;\nEOF", "bash <<'EOF'\nrm -rf out\nEOF",
                 "cat > a.md <<'EOF'\nabc\nEOF\nrm -rf out", "ls \\\n && rm -rf out"]

FILES = [("Read", ".env", True), ("Read", "/home/ban/du-an/deploy/.env.local", True),
         ("Edit", "a/.env", True), ("Read", "/home/ban/.ssh/id_rsa", True), ("Grep", ".env", True),
         ("Read", ".env.example", False), ("Read", "a/credentials.py", False), ("Write", "a.md", False)]


def run_hook(payload):
    hook = os.path.join(HOOKS, "guard.py")
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run([sys.executable, hook], input=text, capture_output=True, text=True).returncode


def main():
    failed, total = [], 0

    def expect(label, payload, blocked):
        nonlocal total
        total += 1
        try:
            reason = reason_to_block(payload)
        except Exception as error:
            failed.append(f"LỖI {error!r}: {label}")
            return
        if bool(reason) != blocked:
            failed.append(f"{'phải chặn' if blocked else f'chặn oan ({reason})'}: {label}")

    def bash(command, cwd="/home/ban/du-an"):
        return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd}

    for commands, blocked in ((BLOCK, True), (ALLOW, False)):
        for command in commands.strip().split("\n"):
            expect(command, bash(command), blocked)
    for command in HEREDOC_ALLOW:
        expect(command, bash(command), False)
    for command in HEREDOC_BLOCK:
        expect(command, bash(command), True)
    for tool, path, blocked in FILES:
        key = "path" if tool == "Grep" else "file_path"
        expect(f"{tool} {path}", {"tool_name": tool, "tool_input": {key: path}}, blocked)

    # push trần: phụ thuộc nhánh đang đứng, thử trên repo tạm
    with tempfile.TemporaryDirectory() as repo:
        for branch, blocked in (("develop", True), ("feat/x", False)):
            subprocess.run(["git", "init", "-q", repo], check=True)
            subprocess.run(["git", "-C", repo, "symbolic-ref", "HEAD", f"refs/heads/{branch}"], check=True)
            for command in ("git push", "git push origin", "git push -u origin HEAD"):
                expect(f"{command} (ở {branch})", bash(command, repo), blocked)

    # chạy cả tiến trình như Claude Code gọi: mã 2 = chặn, 0 = cho qua, JSON hỏng = chặn
    for payload, code in ((bash("rm -rf out"), 2), (bash("ls"), 0), ("không phải json", 2)):
        total += 1
        if run_hook(payload) != code:
            failed.append(f"mã thoát phải là {code}: {payload}")

    print("\n".join(failed))
    print(f"{total - len(failed)}/{total} đạt")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
