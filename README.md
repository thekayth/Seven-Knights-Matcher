# Seven Knights Matcher - Hybrid Auto-Play Assistant

A Python-based automation tool for the "Seven Knights" memory card mini-game. It uses computer vision (OpenCV) and a hybrid matching algorithm (Color Histogram + Perceptual Hash) to solve the game automatically.

---

## 🇹🇭 คู่มือการใช้งาน (Thai)

### การติดตั้ง (Installation)
1. **ติดตั้ง Python**: ตรวจสอบว่ามี Python 3.x ติดตั้งอยู่ในเครื่อง
2. **ติดตั้งไลบรารีที่จำเป็น**:
   เปิด Terminal หรือ Command Prompt แล้วรันคำสั่ง:
   ```bash
   pip install -r requirements.txt
   ```

### วิธีใช้ (Usage)
1. **เปิดโปรแกรม**:
   รันไฟล์ `overlay.py`:
   ```bash
   python overlay.py
   ```
2. **เลือกหน้าต่างเกม**:
   - ในหัวข้อ "1. เลือกหน้าต่างเกม" ให้เลือกชื่อหน้าต่างของ Emulator ที่เปิดเกมอยู่ (เช่น LDPlayer, BlueStacks)
   - ถ้าไม่เจอชื่อ ให้กดปุ่ม "รีเฟรชรายชื่อ"
3. **ตั้งค่าตำแหน่งไพ่**:
   - เปิดหน้าเกมไปที่หน้าก่อนกดเริ่ม
   - กดปุ่ม **"ลากเส้นตาราง (Overlay Mode)"**
   - ลากเมาส์ครอบพื้นที่ของไพ่ทั้งหมด 24 ใบ
   - กด Yes เพื่อยืนยัน
4. **เริ่มบอท**:
   - กด **F9** ก่อนกดเริ่มเกม
   - รอจนไพ่เปิดครบ
   - กด **F10** เพื่อหยุดอัดและเริ่มAutoclick
   - โปรแกรมจะคลิกจับคู่ไพ่อัตโนมัติ

**การหยุดฉุกเฉิน**: กด **F10** หรือปุ่ม **Stop** บนหน้าจอเพื่อหยุดการทำงานทันที

---

## 🇬🇧 User Guide (English)

### Installation
1. **Install Python**: Ensure Python 3.x is installed.
2. **Install Dependencies**:
   Open Terminal/Command Prompt and run:
   ```bash
   pip install -r requirements.txt
   ```

### Usage
1. **Launch the App**:
   Run the script:
   ```bash
   python overlay.py
   ```
2. **Select Game Window**:
   - Under "1. เลือกหน้าต่างเกม" (Select Game Window), choose your emulator window from the dropdown.
   - Click "Refresh" if your window is not listed.
3. **Calibrate Grid**:
   - Go to the memory game screen in-game.
   - Click **"Overlay Mode"**.
   - Drag to select the area covering all 24 cards.
   - Confirm the selection.
4. **Start Automation**:
   - Press **F9** before start game.
   - Wait until the cards flip back over.
   - Press **F10** to stop recording and solve.
   - The bot will auto-click them.

**Emergency Stop**: Press **F10** or the **Stop** button to halt immediately.
