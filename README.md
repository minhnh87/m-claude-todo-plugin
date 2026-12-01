# mw-todo

Plugin Claude Code: Claude viết việc để sau thành dòng `TODO: ...`, Stop hook tự thêm vào Todo của m-workplace qua Todo API của signal-api (`POST /redisorj32hro32h/todo`, nhóm `claude` và nhóm tên project, bỏ qua việc trùng tên với việc chưa xong).

- `instructions.md`: quy ước viết TODO, hook SessionStart nạp vào context mỗi phiên.
- `hooks/save-todo.py`: Stop hook, đọc lượt trả lời cuối trong transcript rồi đẩy lên glukus.

## Cài trên máy mới

```sh
# 1. API key (bí mật, không nằm trong repo): lấy auth.api-key trong signal-api/src/main/resources/application.properties
mkdir -p ~/.config/m-workplace && chmod 700 ~/.config/m-workplace
printf '%s' '<api-key>' > ~/.config/m-workplace/api-key && chmod 600 ~/.config/m-workplace/api-key

# 2. Plugin (git URL của repo này, hoặc đường dẫn thư mục local)
claude plugin marketplace add <git-url-hoặc-đường-dẫn>
claude plugin install mw-todo@minh-personal
```

Cập nhật sau khi sửa repo: `claude plugin marketplace update minh-personal && claude plugin update mw-todo@minh-personal`.

## File trên máy

`~/.config/m-workplace/`: `api-key`; `sent.jsonl` (mọi việc đã đẩy); `pending.jsonl` (việc chưa đẩy được, tự đẩy lại ở lượt sau).

Cần Python 3, không cần thư viện ngoài.
