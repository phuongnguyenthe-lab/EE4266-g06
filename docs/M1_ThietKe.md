# BÁO CÁO THIẾT KẾ HỆ THỐNG – MỐC M1
**Học phần:** EE4266 – Thiết kế IoT Gateway dịch CoAP ↔ MQTT  
**Nhóm thực hiện:** g06  

---

## 1. Sơ đồ kiến trúc 3 tầng và các luồng dữ liệu

Hệ thống được thiết kế theo mô hình phân tầng chuẩn nhằm đánh giá độ tin cậy và hiệu năng truyền thông giữa thiết bị ngoại vi, bộ chuyển đổi giao thức và máy chủ trung tâm:

![Sơ đồ kiến trúc hệ thống 3 tầng](./architecture.png)

### Các khối thành phần chính:
* **Thiết bị IoT (ESP32):**
  * Kết nối Wi-Fi nhận địa chỉ IP động `DHCP 10.42.0.x`.
  * Chạy client CoAP gửi dữ liệu định kỳ qua `POST /telemetry` (Luồng A).
  * Chạy client MQTT kết nối trực tiếp lên Server (Luồng B).
  * Khởi tạo server CoAP cung cấp các tài nguyên `/actuator/led` (nhận lệnh điều khiển) và `/time` (phục vụ kiểm tra độ lệch đồng hồ).
  * Quản lý bộ đếm nguồn và gắn mốc thời gian cục bộ cho từng mẫu đo.
* **Gateway (PC Linux):**
  * Giao diện Wi-Fi (`<IF_WIFI>`): Phát Hotspot mạng cục bộ dải `10.42.0.0/24`, gán IP tĩnh `10.42.0.1`, cấu hình NAT chuyển tiếp gói tin.
  * Giao diện Uplink (`<IF_UP>`): Nối mạng có dây tĩnh dải `192.168.100.0/24`, gán IP tĩnh `192.168.100.1`.
  * Đóng vai trò máy chủ thời gian NTP (`chrony`), phân giải và đồng bộ đồng hồ cho toàn hệ thống.
  * Vận hành tiến trình Bridge biên dịch giao thức CoAP ↔ MQTT kèm hàng đợi FIFO 500 mẫu hỗ trợ cơ chế lưu giữ và chuyển tiếp (Store-and-forward).
  * Bắt gói tin đồng thời trên cả hai giao diện mạng (`Wireshark`/`tcpdump`) và thực thi giả lập suy giảm đường truyền (`tc netem`).
* **Server (PC):**
  * Gán địa chỉ IP tĩnh `192.168.100.2`.
  * Vận hành MQTT Broker (`Mosquitto 2.x`) lắng nghe trên cổng mặc định `1883`.
  * Chạy tiến trình Logger thu thập và ghi nhận log thô mọi gói tin dữ liệu.
  * Đồng bộ thời gian với Gateway qua giao thức NTP.

---

## 2. Yêu cầu định lượng của 3 hồ sơ ứng dụng (U1 – U3)

Hệ thống hướng tới việc đánh giá thực nghiệm để tư vấn giải pháp kỹ thuật tối ưu cho ba hồ sơ ứng dụng điển hình:

| Hồ sơ | Bối cảnh ứng dụng | Tần suất & Điều kiện mạng | Chỉ số chấp nhận cốt lõi | Thí nghiệm đối chiếu |
| :--- | :--- | :--- | :--- | :--- |
| **U1 – Giám sát định kỳ** | Quan trắc môi trường, độ ẩm đất nông nghiệp | 1 mẫu/s; mạng bình thường hoặc suy hao nhẹ | • Tỉ lệ mất mẫu $\le 5\%$<br>• Tối ưu overhead băng thông nhỏ nhất | E1, E2 |
| **U2 – Cảnh báo quan trọng** | Hệ thống báo cháy, kiểm soát nhiệt kho lạnh | 1 mẫu/s; mất gói 10%, đứt mạng uplink 60s | • Tỉ lệ mất mẫu tuyệt đối bằng 0%<br>• Độ trễ phân vị $p95 \le 3\text{ s}$ khi mất gói 10%<br>• Bảo toàn 100% dữ liệu khi mất kết nối 60s | E2, E3, E5 |
| **U3 – Điều khiển chấp hành** | Bật/tắt đèn chiếu sáng, đóng ngắt van khẩn cấp | 1 lệnh / 2s; mất gói Wi-Fi 10% | • Độ trễ khứ hồi lệnh $p95 \le 1\text{ s}$<br>• Lệnh lặp không gây sai logic trạng thái<br>• Trạng thái cuối của actuator khớp với lệnh có `ver` lớn nhất | E6 |

### Phân tích tiêu chí kỹ thuật:
1. **Hồ sơ U1 (Giám sát định kỳ):** Cho phép đánh đổi độ tin cậy để tối ưu tài nguyên đường truyền. Hệ thống chấp nhận mất mát một lượng nhỏ số liệu ($\le 5\%$) nhằm triệt tiêu các bản tin xác nhận nhiều chặng, giảm thiểu số byte tiêu tốn trên mỗi đơn vị tải trọng hữu ích.
2. **Hồ sơ U2 (Cảnh báo quan trọng):** Đặt tính toàn vẹn dữ liệu lên mức ưu tiên cao nhất. Khi xảy ra sự cố đứt đường truyền Uplink kéo dài 60 giây, Gateway bắt buộc phải duy trì hàng đợi đệm để lưu trữ toàn bộ dữ liệu phát sinh cục bộ và xả bù đúng tuần tự ngay khi mạng được tái lập.
3. **Hồ sơ U3 (Điều khiển):** Yêu cầu thời gian phản hồi tức thời và tính lũy đẳng (Idempotency) chặt chẽ. Hệ thống sử dụng cơ chế định danh lệnh (`cmd_id`), số phiên bản tăng dần (`ver`) và thời gian sống (`ttl_ms`) nhằm đảm bảo khi mạng chập chờn gây truyền lặp lại, thiết bị không bị thực thi sai thao tác hoặc bị lệnh trễ ghi đè lên trạng thái mới.

---

## 3. Thiết kế Topic, Payload và Giải thích lý do

### 3.1. Cấu trúc Topic MQTT (Nhóm g06)
* **Dữ liệu đo cảm biến:** `ee4266/g06/<dev>/sensor/<tên>`  
  *(Ví dụ thực tế: `ee4266/g06/esp32-1/sensor/temp`)*
* **Trạng thái thiết bị:** `ee4266/g06/<dev>/status`  
  *(Bật cờ **Retained**, thiết lập bản tin di chúc **LWT** mang payload `offline`)*
* **Lệnh điều khiển actuator:** `ee4266/g06/<dev>/cmd/led`  
  *(Mức dịch vụ QoS 1, cờ retained = false)*
* **Xác nhận kết quả lệnh:** `ee4266/g06/<dev>/cmd/led/ack`

### 3.2. Cấu trúc Payload và Giải thích ý nghĩa các trường
Mọi mẫu đo truyền trên hệ thống (dù qua Luồng A CoAP hay Luồng B MQTT) đều tuân thủ cấu trúc chuỗi JSON sau:

```json
{"run":"E1-BQ1-r1", "dev":"esp32-1", "boot":1, "seq":1, "ts":1762156800123, "v":27.5}
```

**Ý nghĩa cụ thể từng trường:**
* `run`: Chuỗi định danh lượt chạy đo đạc do kịch bản kiểm thử thiết lập trước khi phát mẫu (ví dụ: `E1-BQ1-r1`).
* `dev`: Tên định danh duy nhất của thiết bị phát phần cứng trong hệ thống (`esp32-1`).
* `boot`: Biến đếm số lần khởi động của vi điều khiển ESP32, được lưu trữ cố định trong bộ nhớ Flash không khả biến (NVS) và tự động tăng thêm 1 mỗi khi chip bị reset phần cứng hoặc ngắt nguồn.
* `seq`: Số thứ tự mẫu đo trong khuôn khổ một lượt chạy, khởi tạo từ 1 và tăng dần đều theo chu kỳ phát mẫu.
* `ts`: Mốc thời gian sinh mẫu thực tế tính bằng mili-giây (Timestamp epoch ms), lấy trực tiếp từ hệ thống thời gian nội tại của ESP32 sau khi đồng bộ chuẩn với Gateway qua SNTP.
* `v`: Giá trị đo đạc vật lý của cảm biến (ở giai đoạn M1 được giả lập bằng thuật toán nội tại trong firmware, ví dụ nhiệt độ `27.5`).

### 3.3. Giải thích lý do thiết kế kỹ thuật
* **Phân cấp không gian Topic (`ee4266/g06/<dev>/...`):** Cấu trúc phân tầng rõ ràng theo mã môn học, định danh nhóm (`g06`) và thiết bị giúp cách ly hoàn toàn dữ liệu với các nhóm khác khi chia sẻ chung hạ tầng mạng hoặc Broker. Cách tổ chức này cho phép tiến trình Logger phía Server dễ dàng gom toàn bộ dữ liệu bằng ký tự đại diện (`ee4266/g06/#`).
* **Khóa duy nhất 4 trường `(run, dev, boot, seq)`:** Bộ 4 khóa này tạo thành một định danh đơn nhất tuyệt đối cho từng mẫu đo trên toàn hệ thống. Nhờ đó, chương trình phân tích có thể kiểm đếm chính xác số lượng gói nhận, phát hiện các bản tin trùng lặp phát sinh do cơ chế truyền lại của TCP/MQTT. Đặc biệt, trường `boot` cho phép phát hiện tức thời trường hợp vi điều khiển bị sập nguồn hoặc reset ngoài ý muốn giữa chừng; bất kỳ lượt chạy nào có biến `boot` biến thiên sẽ lập tức bị hủy bỏ và thực hiện đo lại.
* **Gắn mốc thời gian `ts` tại nguồn:** Giá trị `ts` được đọc ngay tại thời điểm timer kích hoạt tác vụ sinh mẫu, trước khi gói tin được đẩy vào hàng đợi truyền thông. Kết hợp với việc đồng bộ thời gian chặt chẽ giữa ESP32, Gateway và Server, trường dữ liệu này là cơ sở duy nhất để tính toán chính xác độ trễ truyền dẫn đầu-cuối: $t_{\text{latency}} = t_{\text{recv}}(\text{Server}) - ts$.
* **Cơ chế Retained kết hợp LWT trên Topic trạng thái:** 
  * Cờ **Retained** đảm bảo Broker luôn lưu trữ bản tin trạng thái hoạt động gần nhất (`online`), giúp bất kỳ bên giám sát nào khi vừa kết nối vào mạng đều nắm bắt ngay trạng thái hiện hành của thiết bị mà không cần chờ đợi chu kỳ gửi tiếp theo.
  * Cấu hình **LWT (Last Will and Testament)** với tải trọng `offline` kết hợp với tham số `Keep Alive` (cấu hình 10 giây ở Mốc M1) đảm bảo rằng Broker sẽ tự động công bố bản tin báo mất kết nối nếu ESP32 gặp sự cố phần cứng hoặc đứt mạng đột ngột mà không kịp gửi gói ngắt kết nối `DISCONNECT` hợp lệ.

  ---

## 5. Minh chứng kiểm thử và phân tích gói tin (Mốc M1)

Tệp bắt gói thô được lưu tại `docs/m1_mqtt_capture.pcapng` (bắt trên giao diện Mobile Hotspot giữa ESP32 `192.168.137.177` và Broker `192.168.137.1`, cổng TCP `1883`).

### 5.0. Thiết lập kết nối (CONNECT / CONNACK), khai báo LWT và trạng thái Retained
![Minh chứng gói tin MQTT CONNECT, CONNACK và status online](images/connect_connack.PNG)

* **Frame 23 (ESP32 → Broker) — `Connect Command` (116 bytes):**
  * **Header Flags:** `0x10` (`Message Type = 1` – Connect Command), giao thức `MQTT v3.1.1 (4)`.
  * **Connect Flags:** `0x2e` (nhị phân `0010 1110`): `Will Flag = 1`, `Will QoS = 1`, `Will Retain = 1`, `Clean Session = 1`.
  * **Keep Alive:** `10` giây.
  * **Khai báo LWT & Client ID (quan sát ở khung Hex/ASCII):** Client ID `ESP32_30DF18`, Will Topic `ee4266/g06/esp32-1/status`, Will Message `offline`.
* **Frame 26 (Broker → ESP32) — `Connect Ack` (58 bytes):** Broker chấp nhận kết nối từ ESP32.
* **Frame 27 – 28 — Trạng thái `online` (Retained, QoS 1):** Ngay sau khi kết nối thành công, ESP32 gửi `Publish Message (id=12810)` lên topic `ee4266/g06/esp32-1/status` (91 bytes) và nhận `Publish Ack (id=12810)` (58 bytes) từ Broker.

### 5.1. Luồng truyền tin QoS 0 và cặp Keep Alive (PINGREQ / PINGRESP)
![Minh chứng gói tin MQTT QoS 0 và PINGREQ/PINGRESP](images/qos0.PNG)

* **Phân tích gói tin (Frame 49):**
  * **Header Flags:** `0x30` (`Message Type = 3` – Publish Message, `DUP = 0`, `QoS = 0` – *At most once delivery*, `Retain = 0`).
  * **Topic:** `ee4266/g06/esp32-1/sensor/temp`, độ dài gói 161 bytes.
  * **Payload JSON (đủ 6 trường):** `{"run":"M1-TEST-r1","dev":"esp32-1","boot":12,"seq":6,"ts":7552,"v":27.6}`.
  * **Cơ chế:** Không có trường `Message Identifier` và Broker không gửi gói xác nhận (Fire and Forget).
* **Keep Alive:** Các cặp `Ping Request` (Frame 46, 59) và `Ping Response` (Frame 47, 60) dài 56 bytes xác nhận kết nối TCP vẫn duy trì ổn định.

### 5.2. Luồng truyền tin QoS 1 (Bắt tay 2 bước)
![Minh chứng gói tin MQTT QoS 1](images/qos1.PNG)

* **Phân tích chuỗi gói tin (Frame 62 – 63):**
  * **Frame 62 (ESP32 → Broker):** `Publish Message (id=17397)`, `Header Flags = 0x32` (`QoS = 1` – *At least once delivery*), mang mẫu `seq: 11`, `boot: 12`, `v: 27.1` (165 bytes, tăng 4 bytes so với QoS 0 do có thêm 2 bytes `Message Identifier` và thay đổi độ dài chữ số `seq`/`ts`).
  * **Frame 63 (Broker → ESP32):** `Publish Ack (id=17397)` (58 bytes), xác nhận Broker đã nhận được bản tin có cùng `Message Identifier = 17397`.

### 5.3. Luồng truyền tin QoS 2 (Bắt tay 4 bước)
![Minh chứng gói tin MQTT QoS 2](images/qos2.PNG)

* **Phân tích chuỗi 4 bước cho `Message Identifier = 28805` (mẫu `seq: 21`, `boot: 12`, `v: 27.1`):**
  1. **Frame 94 (ESP32 → Broker):** `Publish Message (id=28805)`, `Header Flags = 0x34` (`QoS = 2` – *Exactly once delivery*, 165 bytes).
  2. **Frame 95 (Broker → ESP32):** `Publish Received (id=28805)` (`PUBREC`, 58 bytes).
  3. **Frame 96 (ESP32 → Broker):** `Publish Release (id=28805)` (`PUBREL`, 58 bytes).
  4. **Frame 97 (Broker → ESP32):** `Publish Complete (id=28805)` (`PUBCOMP`, 58 bytes), kết thúc chu trình giao nhận đúng một lần.

### 5.4. Kiểm chứng cơ chế Last Will and Testament (LWT) trên Logger
![Minh chứng Logger nhận bản tin LWT offline](images/lwt_offline.PNG)

* **Kịch bản kiểm thử:** Thiết lập `Keep Alive = 10 s`, LWT topic `ee4266/g06/esp32-1/status` với payload `offline` (`QoS 1`, `Retain = 1`), sau đó rút nguồn đột ngột ESP32.
* **Kết quả ghi nhận trên `server/logger.py`:**
  * Bản tin dữ liệu cuối cùng (`seq: 41`) nhận lúc `t_recv_ms = 1795939164119`.
  * Bản tin LWT `{"topic": "ee4266/g06/esp32-1/status", "qos": 1, "payload": "offline"}` được Broker phát và Logger nhận lúc `t_recv_ms = 1795939179303`.
  * **Thời gian phát hiện mất kết nối:** $1795939179303 - 1795939164119 = 15.184\text{ ms} \approx 15,18\text{ s}$, khớp chính xác với quy định $1,5 \times \text{Keep Alive}$ ($1,5 \times 10\text{ s} = 15\text{ s}$) của chuẩn MQTT 3.1.1.

  ### 5.5. Kiểm chứng Logger (SUBACK QoS 2, bản tin Retained và định dạng log thô)
![Minh chứng Logger nhận SUBACK QoS 2 và bản tin Retained online](images/suback.png)

* **Xác nhận `SUBACK` (F7):** Khi `server/logger.py` đăng ký `ee4266/g06/#` với `Clean Session = 0` và Client ID cố định, Broker trả về `SUBACK granted_qos=[ReasonCode(Suback, 'Granted QoS 2')]`.
* **Kiểm chứng cờ `Retain`:** Ngay sau khi `logger.py` kết nối và đăng ký thành công (dù ESP32 đã kết nối từ trước), Broker lập tức gửi lại bản tin trạng thái lưu sẵn:
  `{"t_recv_ms": 1795938294165, "topic": "ee4266/g06/esp32-1/status", "qos": 1, "dup": false, "retain": true, "payload": "online"}`.
* **Ghi log thô:** Mọi bản tin dữ liệu (`seq: 256` trở đi, `boot: 6`, `qos: 2`) đều được ghi đầy đủ 6 trường metadata (`t_recv_ms`, `topic`, `qos`, `dup`, `retain`, `payload`) vào file `server/m1_raw_log.jsonl`.