# Claude workflow

Quy tắc, lệnh và hook chặn của tôi cho [Claude Code](https://code.claude.com), cài được trên nhiều máy và quản lý bằng
một lệnh: `cwf`.

> Quy tắc của dự án thật **không nằm trong repo**: `.gitignore` bỏ qua mọi thư mục trong `projects/` trừ bản mẫu `example/`.

## Có gì bên trong

| Trong repo | Cài vào | Tác dụng |
|---|---|---|
| `src/CLAUDE.md` | `~/.claude/CLAUDE.md` | Cách làm việc chung: giải thích, plan, dừng chờ duyệt, kiểm tra, Git |
| `src/skills/` | `~/.claude/skills/` | Các lệnh, xem [bên dưới](#các-lệnh) |
| `src/agents/` | `~/.claude/agents/` | Ba agent phụ, xem [bên dưới](#agent-phụ) |
| `src/hooks/guard.py` | `~/.claude/hooks/` | Hook: script tự chạy trước mỗi thao tác của Claude để chặn lệnh khó hoàn tác |
| `src/settings.json` | gộp vào `~/.claude/settings.json` | Bật hook, bỏ dòng ghi công AI trong commit và PR |
| `projects/<tên>/CLAUDE.md` | thư mục dự án | Quy tắc riêng của một dự án |
| `bin/cwf`, `install.sh` | `~/.local/bin/cwf` (liên kết) | Cài, cập nhật, kiểm, gỡ |
| `tests/` | không cài | Test của hook và của `cwf` |
| `docs/decisions.md` | không cài | Vì sao workflow được thiết kế như vậy |

## Cài trên máy mới

Cần có Claude Code, Git, Python 3.9 trở lên. Windows thì cài trong WSL (Linux chạy bên trong Windows).

```bash
git clone <địa chỉ repo> ~/claude-workflow
cd ~/claude-workflow
./install.sh --dry-run                # xem sẽ đổi gì, chưa ghi
./install.sh                          # cài phần dùng chung
cwf install --project ten-du-an ~/ten-du-an   # tuỳ chọn, sau khi tạo projects/ten-du-an/CLAUDE.md
```

Mở phiên Claude Code mới, gõ `/` và kiểm có các lệnh. Đừng xoá hay dời thư mục clone: `cwf` chạy từ đó. Máy báo không
tìm thấy `cwf` thì thêm `~/.local/bin` vào PATH, hoặc gọi `~/claude-workflow/bin/cwf`.

## Lệnh `cwf`

| Lệnh | Tác dụng |
|---|---|
| `cwf install [--dry-run]` | Cài hoặc cài lại; chạy nhiều lần không sao |
| `cwf install --project TÊN THƯ_MỤC` | Cài thêm quy tắc riêng của một dự án |
| `cwf update` | `git pull` rồi cài lại, gồm cả các dự án đã cài |
| `cwf check` | Máy này có khớp repo không: file thiếu, file bị sửa tay, repo có bản mới hơn |
| `cwf uninstall [--dry-run]` | Gỡ những gì đã cài và tắt hook |
| `cwf version` | Phiên bản của repo và phiên bản đang cài |

Script cài làm gì để an toàn:

- Chạy test của hook trên chính máy đó trước; không đạt thì không cài.
- File bị thay hoặc bị gỡ được giữ trong `~/.claude/backups/cwf-<ngày giờ>/`.
- `settings.json` chỉ được thêm phần còn thiếu. File đang hỏng thì dừng, không ghi đè.
- Chỉ gỡ file do `cwf` cài (danh sách ở `~/.claude/cwf-manifest.json`), không đụng skill khác của bạn.
- `CLAUDE.md` của dự án đang được Git quản lý thì từ chối ghi đè.

## Các lệnh

| Lệnh | Khi nào dùng |
|---|---|
| `/brainstorm` | Ý tưởng còn mơ hồ, cần làm rõ trước khi lập plan |
| `/tien-do` | Hỏi việc đang tới đâu |
| `/kiem-tra` | Trước khi báo xong việc sửa code |
| `/review-doc-lap` | Nhờ một agent khác đọc lại thay đổi |
| `/danh-gia-rag` | Chấm và so hai lần chạy RAG |
| `/web-source-search` | Tìm nguồn web mới để crawl |
| `/crawl` | Tải dữ liệu từ nguồn đã chọn |
| `/llm-extraction-prompt` | Viết prompt để LLM trích xuất dữ liệu |
| `/kiem-du-lieu` | Kiểm hoặc lọc file Excel, CSV, JSONL |
| `/report` | Viết báo cáo |

```mermaid
flowchart LR
  A["/brainstorm"] --> B[Plan] --> C{Duyệt?}
  C -->|chưa| B
  C -->|rồi| D[Làm một giai đoạn] --> E["/kiem-tra"] --> F{Còn giai đoạn?}
  F -->|còn, chờ duyệt| D
  F -->|hết| G["/review-doc-lap"] --> H[Commit khi được bảo]
```

Việc nhỏ, rõ ràng thì nói thẳng, không cần các bước này.

## Agent phụ

Agent phụ là một Claude khác, làm riêng một việc rồi trả lại kết luận. Phần đọc dài nằm ở agent phụ nên phiên chính đỡ đầy,
và cả ba chạy bằng Sonnet, rẻ hơn Opus.

| Agent | Việc | Quyền |
|---|---|---|
| `tim-web` | Tìm và đọc nhiều trang web, trả lời kèm link | Web, đọc file |
| `doc-code` | Lần theo code, tìm mọi nơi dùng, trả lời kèm `file:dòng` | Được dặn chỉ đọc |
| `viet-tai-lieu` | Viết hoặc cập nhật README, hướng dẫn theo code thật | Được dặn chỉ sửa tài liệu |

Claude tự giao khi việc phù hợp, hoặc bạn nói thẳng: «nhờ doc-code tìm mọi nơi dùng hàm X». Hook chặn cũng áp dụng cho agent
phụ. Giới hạn «chỉ đọc», «chỉ sửa tài liệu» là lời dặn, không phải khoá cứng, vì hai agent này vẫn có Bash.

## Hook chặn gì

| Nhóm | Ví dụ bị chặn |
|---|---|
| Xoá hàng loạt | `rm -r`, `rm *.json`, `find -delete` (trừ thư mục tạm và cache) |
| Mất thay đổi chưa commit | `git reset --hard`, `git clean -f`, `git restore`, `git stash drop` |
| Database, Docker | `DROP`, `TRUNCATE`, `DELETE` / `UPDATE` không có `WHERE`, xoá volume, `prune` |
| GitHub | force-push, push vào `main` / `master` / `develop` (kể cả dạng `develop-v2`), `gh pr merge` |
| Bí mật | đọc `.env`, khoá SSH, token |

Hook chỉ chặn Claude, không chặn lệnh bạn tự gõ trong terminal. Đây là dây an toàn cho lỗi thường gặp, không phải lớp bảo
mật: lệnh giấu trong script hay Makefile không bị bắt. Đổi mẫu tên nhánh ở `PROTECTED_BRANCH` trong `guard.py`.

## Cần chỉnh theo máy

- **Thư mục Claude được đọc ngoài dự án:** thêm vào `~/.claude/settings.json`
  `"permissions": {"additionalDirectories": ["/đường/dẫn"]}`.
- **Kiểm file Excel:** `pip install openpyxl` trong `.venv` của dự án.
- **Dịch vụ cục bộ:** `/web-source-search` cần SearXNG (skill có script cài). Phần dùng LLM cần một máy chủ model; địa chỉ
  và tên model trong ví dụ phải đổi theo máy.

## Sửa workflow

Sửa **trong repo này**, không sửa thẳng `~/.claude`, để các máy không lệch nhau.

```bash
python3 tests/test_guard.py       # test của hook
python3 tests/test_install.py     # test của cwf, dùng thư mục home giả
cwf install                       # áp dụng trên máy này
```

Tăng số trong `VERSION` rồi commit và push; máy khác chạy `cwf update`. Cách tăng `1.2.3`: đổi cách làm việc cũ thì tăng
số đầu, thêm lệnh mới thì tăng số giữa, sửa lỗi thì tăng số cuối.

- **Thêm lệnh:** tạo `src/skills/<tên>/SKILL.md`. Dòng `description` quyết định khi nào Claude tự chọn lệnh.
- **Thêm dự án:** chép `projects/example/` thành `projects/<tên>/`, sửa lại, rồi `cwf install --project <tên> <thư mục>`.
  File này chỉ nằm trên máy, sang máy khác thì tự chép.
- **Thêm agent:** tạo `src/agents/<tên>.md`; `description` cũng quyết định khi nào Claude giao việc. Rule thì đặt vào
  `src/rules/`. Mọi thứ trong `src/` được cài vào `~/.claude/`.
- Không đưa dữ liệu thật, mật khẩu hay token vào repo.
