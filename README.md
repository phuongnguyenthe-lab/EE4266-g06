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
* **Kết nối Uplink (Gateway ↔ Server):** Cáp Ethernet tĩnh theo Phụ lục A.1 

### Phiên bản phần mềm
* **ESP32 (Firmware):**
  * ESP-IDF: `v5.4.5`
  * `esp-mqtt`: tích hợp theo ESP-IDF `v5.4.5`
  * `espressif/coap` (`libcoap`): *(cập nhật ở Mốc M2)*
* **PC Server & Môi trường kiểm thử M1 (Windows):**
  * Hệ điều hành: Windows 10 (Build `19045.7663`) *(Bản M1 chạy kiểm thử trực tiếp qua Mobile Hotspot trên Windows; sẽ chuyển sang PC Gateway Ubuntu LTS ở Mốc M2)*
  * Mosquitto Broker: `v2.1.4`
  * Python: `3.15.2`
  * `paho-mqtt`: `v2.2.0`
  * Công cụ bắt gói: `Wireshark`
* **PC Gateway (Linux - dự kiến Mốc M2):**
  * Hệ điều hành: Ubuntu `22.04` / `24.04` LTS
  * `aiocoap`, `chrony`, `tcpdump`, `iproute2`, `ethtool`: *(cập nhật ở Mốc M2)*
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

*(Phiên bản M1 chạy kiểm thử trực tiếp trên Windows 10 qua Mobile Hotspot; mô hình PC Gateway Ubuntu LTS với `chrony` và `netem` sẽ được triển khai ở Mốc M2).*

1. **Thiết lập mạng & tường lửa (Windows):**
   * Bật **Mobile Hotspot** (băng tần **2.4 GHz**, SSID: `EE4266-g06`, IP mặc định: `192.168.137.1`).
   * Mở cổng `1883` trên Windows Firewall (chạy Command Prompt bằng quyền Administrator):
     ```cmd
     netsh advfirewall firewall add rule name="MQTT 1883" dir=in action=allow protocol=TCP localport=1883
     ```

2. **Khởi chạy Server (mở 2 cửa sổ Command Prompt tại thư mục gốc dự án):**
   * Cửa sổ 1 — Chạy Mosquitto Broker:
     ```cmd
     "C:\Program Files\mosquitto\mosquitto.exe" -c server\mosquitto.conf -v
     ```
   * Cửa sổ 2 — Chạy Logger (trỏ về `192.168.137.1:1883`, lưu log vào `server/m1_raw_log.jsonl`):
     ```cmd
     python server\logger.py
     ```

3. **Biên dịch và nạp ESP32 (mở ESP-IDF 5.4 CMD):**
   ```cmd
   cd firmware\esp32_mqtt_m1
   idf.py set-target esp32
   idf.py -p COM5 flash monitor