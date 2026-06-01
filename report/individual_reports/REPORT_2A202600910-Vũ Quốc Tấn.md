# Individual Report: Lab 3 - Chatbot vs ReAct Agent

- **Student Name:** Vũ Quốc Tấn  
- **Student ID:** 2A202600910  
- **Project Topic:** Smart Lunch Ordering Agent  
- **Date:** 2026-06-01  

---

## I. Technical Contribution

Trong bài Lab 3, nhóm xây dựng hệ thống **Smart Lunch Ordering Agent** nhằm so sánh giữa một chatbot LLM thông thường và một ReAct Agent có khả năng gọi công cụ. Use case của nhóm tập trung vào quy trình đặt cơm trưa trong nhóm/lớp/công ty, nơi người phụ trách thường gặp các vấn đề như: người dùng quên chọn món, chọn món nhưng thiếu ghi chú, khó tổng hợp đơn hàng, khó chia tiền và khó kiểm tra ai chưa thanh toán.

Phần đóng góp cá nhân của tôi tập trung vào **testing, failure analysis và documentation** cho hệ thống. Cụ thể:

- Kiểm tra luồng hoạt động của hệ thống demo thông qua `demo.py` và/hoặc `app.py`.
- Phân tích sự khác biệt giữa **Baseline Chatbot** và **ReAct Agent** trên cùng các tình huống đặt cơm.
- Đề xuất và ghi nhận các test cases so sánh hai hệ thống, gồm task đơn giản, task cần gọi tool và edge cases.
- Đọc và phân tích telemetry/logs để nhận diện cách agent gọi tool, quan sát kết quả và đưa ra câu trả lời cuối cùng.
- Hỗ trợ viết nhận định về khi nào chatbot là đủ và khi nào ReAct Agent tạo thêm giá trị.
- Đề xuất hướng cải thiện tool description/system prompt để agent gọi tool chính xác hơn trong các tình huống người dùng nhập thiếu hoặc nhập mơ hồ.

Các thành phần chính của hệ thống mà tôi đã tìm hiểu và sử dụng gồm:

| Module/File | Vai trò trong hệ thống |
|---|---|
| `src/chatbot/chatbot.py` | Chatbot baseline, trả lời trực tiếp bằng LLM, không gọi tool |
| `src/agent/agent.py` | ReAct Agent, chạy vòng Thought → Action → Observation → Final Answer |
| `src/tools/menu_tool.py` | Tool tìm món trong menu theo giá, độ cay, category hoặc keyword |
| `src/tools/order_tool.py` | Tool thêm/sửa/lấy/list đơn đặt món của từng thành viên |
| `src/tools/bill_tool.py` | Tool tổng hợp đơn, chia tiền và kiểm tra trạng thái thanh toán |
| `src/tools/user_tool.py` | Tool đọc danh sách thành viên, kiểm tra ai chưa order hoặc chưa thanh toán |
| `logs/` | Lưu structured logs phục vụ phân tích trace và debugging |
| `metrics_summary.json` | Tổng hợp một số chỉ số chạy demo, nếu được sinh ra sau quá trình chạy test |

### Code/Experiment Highlights

Một số test cases tôi sử dụng để so sánh chatbot và ReAct Agent:

| Test Case | Mục tiêu kiểm thử | Kỳ vọng |
|---|---|---|
| “Gợi ý món dưới 50k, không cay” | Kiểm tra khả năng tra menu theo điều kiện | Agent tốt hơn vì gọi `search_menu` |
| “Tôi chọn cơm gà cho Minh, ít cơm” | Kiểm tra khả năng lưu order | Agent tốt hơn vì gọi `add_order` |
| “Ai chưa chọn món?” | Kiểm tra trạng thái order của nhóm | Agent tốt hơn vì gọi `check_missing_orders` |
| “Chia bill cho từng người” | Kiểm tra tổng hợp và tính tiền | Agent tốt hơn vì gọi `split_bill` |
| “Giải thích quy trình đặt cơm” | Câu hỏi thông tin đơn giản | Chatbot đủ tốt vì không cần tool |

---

## II. Debugging Case Study

### Problem Description

Một lỗi có thể xảy ra trong hệ thống là agent gọi tool với tham số chưa phù hợp khi người dùng nhập yêu cầu bằng ngôn ngữ tự nhiên. Ví dụ, người dùng có thể hỏi:

> “Tôi muốn món gà dưới 50k.”

Với câu này, agent cần hiểu rằng **“gà” là keyword/nguyên liệu**, còn category nên là các nhóm món hợp lệ như cơm, bún/phở, món nướng, salad hoặc đồ uống tùy theo dữ liệu menu. Nếu system prompt hoặc tool description chưa đủ rõ, agent có thể truyền sai tham số, ví dụ dùng `category="chicken"` thay vì `keyword="gà"`.

### Log Source

Log cần kiểm tra nằm trong thư mục:

```text
logs/
```

Khi agent chạy đúng, trace thường có dạng:

```text
AGENT_START
LLM_RESPONSE
TOOL_CALL
OBSERVATION
AGENT_END
```

Ví dụ trace kỳ vọng cho tình huống tìm món:

```text
Thought: Cần tìm món trong menu theo điều kiện giá dưới 50k và keyword gà.
Action: {"tool": "search_menu", "args": {"max_price": 50000, "keyword": "gà"}}
Observation: Danh sách món phù hợp từ menu.
Final Answer: Gợi ý các món phù hợp cho người dùng.
```

Nếu log cho thấy agent gọi sai tool hoặc sai tham số, đó là bằng chứng để phân tích lỗi.

> Ghi chú: Khi nộp bản cuối, cần thay đoạn này bằng snippet log thật từ lần chạy của nhóm nếu giảng viên yêu cầu minh chứng cụ thể.

### Diagnosis

Nguyên nhân chính của lỗi là sự mơ hồ giữa **category** và **keyword**. Người dùng thường nói theo nguyên liệu hoặc tên món, ví dụ “gà”, “bò”, “phở”, “chay”. Nếu tool description không nói rõ cách map các từ này, LLM có thể tự suy diễn thành category không tồn tại. Đây là lỗi thường gặp ở ReAct Agent dạng text-based vì model phải tự quyết định tool name và arguments.

Ngoài ra, nếu model trả Action không phải JSON hợp lệ, parser có thể không đọc được tool call. Điều này dẫn tới lỗi parsing hoặc agent không thể tiếp tục vòng Thought → Action → Observation.

### Solution

Hướng khắc phục:

1. Cập nhật tool description cho `search_menu`:
   - Dùng `keyword` cho tên món hoặc nguyên liệu như gà, bò, phở, chay.
   - Chỉ dùng `category` cho các nhóm món hợp lệ trong menu.
   - Nếu không chắc category, ưu tiên `keyword`.

2. Cập nhật system prompt của agent:
   - Action phải là JSON hợp lệ.
   - Chỉ được dùng tool trong tool registry.
   - Không được bịa món ăn, giá tiền hoặc trạng thái thanh toán.
   - Nếu tool trả về rỗng, cần hỏi lại hoặc gợi ý điều kiện khác.

3. Dùng telemetry logs để kiểm tra lại:
   - Tool được gọi là gì?
   - Arguments có đúng schema không?
   - Observation có được dùng đúng trong final answer không?
   - Agent có dừng đúng lúc không?

### Result

Sau khi làm rõ tool description và kiểm tra logs, agent dễ chọn đúng tool hơn. Với các task cần dữ liệu thật như tìm món, ghi order, tổng hợp bill hoặc kiểm tra ai chưa thanh toán, agent đáng tin cậy hơn chatbot vì có thể dựa vào observation từ tools thay vì chỉ trả lời bằng ngôn ngữ.

---

## III. Personal Insights: Chatbot vs ReAct Agent

### 1. Reasoning

Chatbot baseline hoạt động theo cơ chế đơn giản:

```text
User → LLM → Answer
```

Điều này phù hợp với các câu hỏi không cần dữ liệu động hoặc không cần hành động, ví dụ:

- “Quy trình đặt cơm là gì?”
- “Tôi nên ăn gì hôm nay?”
- “Có thể gợi ý vài món phổ biến không?”

Tuy nhiên, khi bài toán yêu cầu nhiều bước như tìm món theo giá, ghi nhận order, tổng hợp đơn và chia tiền, chatbot không có khả năng hành động thực sự. Nó có thể đưa ra câu trả lời nghe hợp lý, nhưng không kiểm tra menu thật, không lưu trạng thái đơn hàng và không biết ai chưa thanh toán.

ReAct Agent có lợi thế vì nó tách quá trình xử lý thành các bước:

```text
Thought → Action → Observation → Final Answer
```

Thought giúp agent xác định bước tiếp theo. Action cho phép agent gọi tool. Observation cung cấp dữ liệu thật từ môi trường. Nhờ đó, final answer có căn cứ hơn.

### 2. Reliability

Agent không phải lúc nào cũng tốt hơn chatbot. Trong các câu hỏi đơn giản, agent có thể chậm hơn và tốn nhiều token hơn vì phải suy nghĩ, chọn tool hoặc kiểm tra xem có cần gọi tool không. Với câu hỏi như “Giải thích quy trình đặt cơm”, chatbot có thể trả lời nhanh và đủ tốt.

Agent có thể hoạt động tệ hơn nếu:

- Tool description không rõ.
- Parser không đọc được Action JSON.
- Model gọi tool không tồn tại.
- Model truyền sai arguments.
- Agent loop quá nhiều bước và vượt `max_steps`.

Vì vậy, agent phù hợp nhất khi task thật sự cần tool, cần nhiều bước, hoặc cần trace để audit/debug.

### 3. Observation

Observation là điểm khác biệt quan trọng giữa chatbot và ReAct Agent. Ví dụ:

- `search_menu` trả về danh sách món thật trong `menu.json`.
- `add_order` xác nhận order đã được lưu.
- `summarize_orders` trả về tổng đơn hiện tại.
- `split_bill` tính số tiền từng người cần trả.
- `check_missing_orders` cho biết ai chưa chọn món.

Nhờ observation, agent không chỉ “nói” mà còn phản ứng dựa trên kết quả thật từ hệ thống. Điều này đặc biệt quan trọng trong các workflow có state như đặt cơm nhóm.

---

## IV. Future Improvements

Nếu phát triển hệ thống này ở mức production, tôi đề xuất các hướng cải tiến sau:

### 1. Scalability

- Chuyển từ ReAct text-based parsing sang native function calling để giảm lỗi JSON parsing.
- Dùng một workflow engine như LangGraph để quản lý các bước: chọn món → xác nhận order → tổng hợp đơn → thanh toán → nhắc người chưa trả.
- Tách dữ liệu menu, order và payment sang database thay vì lưu ở file JSON nếu số lượng người dùng tăng.

### 2. Safety and Reliability

- Thêm validation cho mọi tool arguments.
- Chặn agent gọi tool ngoài whitelist.
- Thêm confirmation step trước các hành động thay đổi trạng thái như `clear_orders`, `update_order` hoặc `mark_paid`.
- Thêm fallback khi tool không tìm thấy món phù hợp hoặc khi user nhập thiếu thông tin.

### 3. Performance

- Theo dõi latency, token usage, loop count và tool error rate trong dashboard.
- Cache kết quả menu search trong ngày để giảm số lần gọi LLM/tool.
- Tối ưu prompt để agent không gọi tool không cần thiết với câu hỏi đơn giản.

### 4. User Experience

- Tích hợp hệ thống với Zalo/Slack/Discord để tự động nhắc người chưa chọn món.
- Hiển thị menu trực quan, trạng thái order và payment status trên web UI.
- Tự động tạo summary cuối buổi đặt cơm cho người phụ trách.

---

## Conclusion

Qua bài Lab 3, tôi hiểu rõ hơn sự khác biệt giữa chatbot và ReAct Agent. Chatbot phù hợp với các câu hỏi đơn giản, một bước và không cần dữ liệu thật. ReAct Agent phù hợp hơn khi bài toán cần nhiều bước, cần gọi tool, cần lưu trạng thái và cần trace để kiểm tra. Trong use case Smart Lunch Ordering Agent, agent tạo thêm giá trị rõ ràng ở các tác vụ như tìm menu thật, ghi nhận order, tổng hợp đơn, chia bill và kiểm tra ai chưa chọn món hoặc chưa thanh toán.
