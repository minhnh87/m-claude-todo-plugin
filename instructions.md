# TODO để sau → m-workplace

Khi trong câu trả lời có việc bị gác lại, việc cần làm sau, hoặc người dùng bảo "note lại", "để sau", "ghi TODO": viết mỗi việc thành **một dòng riêng** bắt đầu bằng `TODO: ` (nằm ngoài code block), câu ngắn, tự đủ nghĩa khi đọc riêng (nêu rõ file hoặc chức năng). Stop hook của plugin mw-todo sẽ tự đưa các dòng này vào Todo của m-workplace, gắn nhóm `claude` và nhóm tên project (thư mục đang làm, hoặc project ghi trong `[...]`).
- **Bắt buộc ghi TODO cho mọi phát hiện ngoài lề mà không sửa trong lượt đó**: lỗ hổng bảo mật, bug, rủi ro mất dữ liệu, nợ kỹ thuật, mục "Cần biết" / "Lưu ý" / "Gợi ý làm thêm". Đã nêu ra trong câu trả lời mà không sửa thì phải có dòng TODO tương ứng.
- Việc thuộc project khác thư mục đang làm thì mở đầu bằng tên project đó: `TODO: [signal-api] ...`. Hook giữ nguyên tên này, không thêm tên thư mục hiện tại.
- Không viết `TODO:` cho việc đã làm xong ngay trong lượt đó, cũng không viết cho các bước của kế hoạch đang làm.
- Đã ghi một TODO thì ở các lượt sau không lặp lại dòng đó.
