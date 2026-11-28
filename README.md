# Dự án EE4266 – Thiết kế IoT Gateway dịch giao thức CoAP ↔ MQTT

**Nhóm:** g06  
**Thành viên thực hiện:**
1. Nguyễn Thế Phương – 20250960E
2. Nguyễn Minh Đức – 20250203E

---

## 1. Cấu trúc kho mã nguồn
* `firmware/`: Mã nguồn ESP32 (ESP-IDF) cho luồng MQTT (B) và CoAP (A, C).
* `gateway/`: Mã nguồn Bridge CoAP ↔ MQTT và script cấu hình `tc netem`.
* `server/`: File cấu hình `mosquitto.conf` và chương trình `logger.py` ghi log thô.
* `experiments/`: Dữ liệu đo thực nghiệm (`run.json`, log, `pcap`) theo từng lượt chạy.
* `analysis/`: Script phân tích dữ liệu và vẽ đồ thị.
* `docs/`: Tài liệu thiết kế và báo cáo các mốc M1, M2, M3.

---

## 2. Cấu hình phần cứng & Phiên bản phần mềm

### Phần cứng
* **Thiết bị IoT:** ESP32 DevKit V1 (30 chân, chip nạp CP2102).
* **Cảm biến:** Giả lập giá trị đo nhiệt độ trong firmware ESP-IDF (chu kỳ 1 mẫu/giây).
* **Actuator:** Đèn LED tích hợp trên bo mạch (GPIO 2).
* **Kết nối Uplink (Gateway ↔ Server):** Cáp Ethernet tĩnh theo Phụ lục A.1 *(nếu dùng điện thoại USB tethering theo Phụ lục A.2 thì sửa lại mục này)*.

### Phiên bản phần mềm
*(Cập nhật lại số phiên bản chính xác sau khi cài xong trên máy thực tế)*
* **ESP32 (Firmware):**
  * ESP-IDF: `v5.x.x`
  * `esp-mqtt`: tích hợp theo ESP-IDF `v5.x.x`
  * `espressif/coap` (`libcoap`): `vX.X.X` *(cập nhật ở Mốc M2)*
* **PC Gateway (Linux):**
  * Hệ điều hành: Ubuntu `22.04` / `24.04` LTS
  * Python: `3.x.x`
  * `paho-mqtt`: `vX.X.X`
  * `aiocoap`: `vX.X.X` *(cập nhật ở Mốc M2)*
  * Công cụ mạng & đồng bộ giờ: `chrony`, `Wireshark` / `tcpdump`, `iproute2`, `ethtool`
* **PC Server:**
  * Mosquitto Broker: `v2.x.x`
  * Python: `3.x.x`, `paho-mqtt`: `vX.X.X`

---

## 3. Nguồn mã tham khảo
* Dự án mẫu `protocols/mqtt/tcp` và `protocols/sntp` từ kho mã nguồn chính thức của Espressif ESP-IDF.
* Tài liệu hướng dẫn chính thức của Eclipse Mosquitto và thư viện Python `paho-mqtt`.

---

## 4. Sử dụng AI
* Nhóm sử dụng Gemini để hỗ trợ tóm tắt yêu cầu đề bài, phác thảo cấu trúc tài liệu thiết kế M1 (`docs/M1_ThietKe.md`, `README.md`) và tham khảo khung mã nguồn.
* Mọi cấu hình mạng, mã nguồn triển khai thực tế và dữ liệu đo (`log`, `pcap`, `run.json`) đều được thu thập trực tiếp từ hệ thống thật của nhóm, không dùng AI tạo hoặc chỉnh sửa dữ liệu.

---

## 5. Hướng dẫn chạy lại (Mốc M1)
1. **Thiết lập mạng & thời gian:** Cấu hình Wi-Fi Hotspot (`10.42.0.1/24`), Ethernet tĩnh (`192.168.100.1/24` – `192.168.100.2/24`) và đồng bộ `chrony` theo Phụ lục A.1.
2. **Khởi chạy Server:**
   ```bash
   sudo mosquitto -c server/mosquitto.conf -v
   python3 server/logger.py
   ```
3. **Biên dịch và nạp ESP32:**
   ```bash
   cd firmware
   idf.py set-target esp32
   idf.py build flash monitor
   ```