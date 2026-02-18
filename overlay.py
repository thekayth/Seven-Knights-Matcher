import cv2
import numpy as np
import os
import time
import threading
import tkinter as tk
from tkinter import messagebox, Toplevel, Canvas
from PIL import Image, ImageTk
import mss
import pygetwindow as gw
import keyboard
import pyautogui
import customtkinter as ctk

# Call freeze_support for multiprocessing support (if packaged later)
# import multiprocessing
# multiprocessing.freeze_support()

# --- Configuration ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ROISelector:
    """Semi-transparent window for selecting grid area."""
    def __init__(self, master, target_window_rect, callback):
        # ROISelector still uses standard tkinter Toplevel for transparency support
        self.top = Toplevel(master)
        self.top.title("Overlay")
        self.top.state('zoomed') 
        self.top.overrideredirect(True) 
        self.top.attributes('-topmost', True) 
        self.top.attributes('-alpha', 0.3)
        self.top.configure(bg='black')
        self.callback = callback
        self.window_rect = target_window_rect
        self.canvas = Canvas(self.top, cursor="cross", bg="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.start_x = None
        self.start_y = None
        self.rect_id = None
        self.grid_lines = []
        
        self.is_locking = False 
        self.canvas.bind("<ButtonPress-1>", self.on_button_press)
        self.canvas.bind("<B1-Motion>", self.on_move_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_button_release)
        self.top.bind("<Escape>", lambda e: self.top.destroy())

    def on_button_press(self, event):
        if self.is_locking: return 
        self.start_x = self.canvas.canvasx(event.x)
        self.start_y = self.canvas.canvasy(event.y)
        
        if self.rect_id: self.canvas.delete(self.rect_id)
        for line in self.grid_lines: self.canvas.delete(line)
        self.grid_lines = []

        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y, 
            outline='#FF0000', width=3
        )

    def on_move_press(self, event):
        if self.is_locking: return
        cur_x = self.canvas.canvasx(event.x)
        cur_y = self.canvas.canvasy(event.y)
        self.canvas.coords(self.rect_id, self.start_x, self.start_y, cur_x, cur_y)
        self.draw_grid(self.start_x, self.start_y, cur_x, cur_y)

    def draw_grid(self, x1, y1, x2, y2):
        for line in self.grid_lines: self.canvas.delete(line)
        self.grid_lines = []
        w = x2 - x1
        h = y2 - y1
        for i in range(1, 8):
            xx = x1 + (w * i / 8)
            line = self.canvas.create_line(xx, y1, xx, y2, fill='yellow', width=2)
            self.grid_lines.append(line)
        for i in range(1, 3):
            yy = y1 + (h * i / 3)
            line = self.canvas.create_line(x1, yy, x2, yy, fill='yellow', width=2)
            self.grid_lines.append(line)

    def on_button_release(self, event):
        if self.is_locking: return 
        self.is_locking = True 

        cur_x = self.canvas.canvasx(event.x)
        cur_y = self.canvas.canvasy(event.y)
        
        screen_x1, screen_x2 = sorted([int(self.start_x), int(cur_x)])
        screen_y1, screen_y2 = sorted([int(self.start_y), int(cur_y)])
        
        game_left = self.window_rect['left']
        game_top = self.window_rect['top']
        
        rel_x1 = max(0, screen_x1 - game_left)
        rel_y1 = max(0, screen_y1 - game_top)
        rel_x2 = screen_x2 - game_left
        rel_y2 = screen_y2 - game_top
        
        self.top.after(100, lambda: self.confirm_selection(rel_x1, rel_y1, rel_x2, rel_y2))

    def confirm_selection(self, x1, y1, x2, y2):
        confirm = messagebox.askyesno("ยืนยัน", "เส้น Grid ตรงกับไพ่เป๊ะแล้วใช่ไหม?", parent=self.top)
        if confirm:
            self.callback((x1, y1, x2, y2))
            self.top.destroy()
        else:
            self.is_locking = False

class GridRevealApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Seven Knights Matcher - Hybrid")
        self.root.geometry("600x950")
        
        self.is_recording = False
        self.is_stopping = False
        self.temp_video_path = "temp_recorded.mp4"
        self.output_image_path = "final_result.png"
        self.last_window_rect = None 
        self.custom_grid_rect = None 

        self.create_widgets()
        self.setup_hotkeys()

    def create_widgets(self):
        # Main Layout
        self.header_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        self.header_frame.pack(pady=20, padx=20, fill="x")
        
        self.lbl_title = ctk.CTkLabel(self.header_frame, text="7K Memory Helper", font=("Roboto", 24, "bold"))
        self.lbl_title.pack()
        self.lbl_subtitle = ctk.CTkLabel(self.header_frame, text="Auto-Play Assistant", font=("Roboto", 14), text_color="gray")
        self.lbl_subtitle.pack()

        # 1. Window Selection Frame
        self.frame_step1 = ctk.CTkFrame(self.root)
        self.frame_step1.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.frame_step1, text="1. เลือกหน้าต่างเกม", font=("Roboto", 16, "bold")).pack(pady=(10, 5), padx=10, anchor="w")
        
        self.window_var = tk.StringVar()
        self.combo_windows = ctk.CTkComboBox(self.frame_step1, variable=self.window_var, width=300)
        self.combo_windows.pack(pady=5, padx=10)
        
        self.btn_refresh = ctk.CTkButton(self.frame_step1, text="รีเฟรชรายชื่อ", command=self.refresh_windows, width=120)
        self.btn_refresh.pack(pady=10)
        self.refresh_windows()

        # 2. Calibration Frame
        self.frame_step2 = ctk.CTkFrame(self.root)
        self.frame_step2.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.frame_step2, text="2. ตั้งค่าตำแหน่งไพ่", font=("Roboto", 16, "bold")).pack(pady=(10, 5), padx=10, anchor="w")
        ctk.CTkLabel(self.frame_step2, text="เปิดหน้าไพ่ > กดปุ่ม > ลากเมาส์คลุมไพ่ 24 ใบ", text_color="gray").pack(pady=2)
        
        self.btn_calibrate = ctk.CTkButton(self.frame_step2, text="ลากเส้นตาราง (Overlay Mode)", 
                                           command=self.open_calibration, fg_color="#E07A5F", hover_color="#D16349")
        self.btn_calibrate.pack(pady=10, fill="x", padx=20)
        
        self.lbl_grid_status = ctk.CTkLabel(self.frame_step2, text="สถานะ: ยังไม่ได้ตั้งค่า (จะใช้ค่าเดา)", text_color="#FF6B6B")
        self.lbl_grid_status.pack(pady=5)

        # 3. Settings Frame
        self.frame_step3 = ctk.CTkFrame(self.root)
        self.frame_step3.pack(pady=10, padx=20, fill="x")
        ctk.CTkLabel(self.frame_step3, text="3. การตั้งค่า", font=("Roboto", 16, "bold")).pack(pady=(10, 5), padx=10, anchor="w")

        sk_frame = ctk.CTkFrame(self.frame_step3, fg_color="transparent")
        sk_frame.pack(pady=5)
        ctk.CTkLabel(sk_frame, text="ตัดวิดีโอช่วงต้น (วินาที):").pack(side="left", padx=5)
        self.ent_skip = ctk.CTkEntry(sk_frame, width=60)
        self.ent_skip.insert(0, "3.0")
        self.ent_skip.pack(side="left", padx=5)

        # 4. Controls Frame
        self.frame_step4 = ctk.CTkFrame(self.root)
        self.frame_step4.pack(pady=10, padx=20, fill="x")
        ctk.CTkLabel(self.frame_step4, text="4. เริ่มบอท", font=("Roboto", 16, "bold")).pack(pady=(10, 5), padx=10, anchor="w")
        
        self.btn_start = ctk.CTkButton(self.frame_step4, text="เริ่มอัด (F9)", command=self.start_recording_safe, 
                                       fg_color="#3D405B", hover_color="#2D304B", height=40, font=("Roboto", 16))
        self.btn_start.pack(pady=5, fill='x', padx=20)

        self.btn_stop = ctk.CTkButton(self.frame_step4, text="หยุดและแก้โจทย์ (F10)", command=self.stop_recording_safe, 
                                      fg_color="#81B29A", hover_color="#81B29A", text_color="black", height=40, font=("Roboto", 16), state="disabled")
        self.btn_stop.pack(pady=5, fill='x', padx=20)

        self.lbl_status = ctk.CTkLabel(self.frame_step4, text="สถานะ: พร้อมทำงาน...", font=("Roboto", 14))
        self.lbl_status.pack(pady=10)

        # Preview Image
        self.lbl_image = ctk.CTkLabel(self.root, text="[Preview Area]", width=300, height=150, fg_color="#2B2B2B", corner_radius=10)
        self.lbl_image.pack(pady=20, padx=20, expand=True, fill="both")

    def setup_hotkeys(self):
        keyboard.add_hotkey('F9', lambda: self.root.after(0, self.start_recording_safe))
        keyboard.add_hotkey('F10', lambda: self.root.after(0, self.stop_recording_safe))

    def get_window_titles(self):
        try: return [w for w in gw.getAllTitles() if w.strip() != ""]
        except: return []

    def refresh_windows(self):
        self.window_titles = self.get_window_titles()
        self.combo_windows.configure(values=self.window_titles)
        if self.window_titles: self.combo_windows.set(self.window_titles[0])

    def open_calibration(self):
        target_name = self.combo_windows.get()
        if not target_name:
            messagebox.showerror("Error", "เลือกหน้าต่างเกมก่อนครับ")
            return
        try:
            window = gw.getWindowsWithTitle(target_name)[0]
            if window.isMinimized: window.restore()
            window.activate()
            time.sleep(0.5)
            rect = {'left': window.left, 'top': window.top, 'width': window.width, 'height': window.height}
            ROISelector(self.root, rect, self.set_custom_grid)
        except Exception as e:
            messagebox.showerror("Error", f"หาหน้าต่างไม่เจอ: {e}")

    def set_custom_grid(self, rect):
        self.custom_grid_rect = rect
        w = rect[2] - rect[0]
        h = rect[3] - rect[1]
        self.lbl_grid_status.configure(text=f"ตั้งค่าแล้ว! (ขนาด: {w}x{h})", text_color="#81B29A")

    def start_recording_safe(self):
        if not self.is_recording: self.start_recording()

    def start_recording(self):
        target_name = self.combo_windows.get()
        if not target_name: return

        try:
            window = gw.getWindowsWithTitle(target_name)[0]
            if window.isMinimized: window.restore()
            window.activate()
            self.last_window_rect = {'left': window.left, 'top': window.top, 'width': window.width, 'height': window.height}
        except: return

        self.is_recording = True
        self.is_stopping = False
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.lbl_status.configure(text="กำลังอัด... (กด F10 เมื่อไพ่เปิดครบ)", text_color="#E07A5F")
        
        self.recording_thread = threading.Thread(target=self.record_screen_logic, args=(self.last_window_rect,))
        self.recording_thread.start()

    def stop_recording_safe(self):
        if self.is_recording: self.stop_recording()

    def record_screen_logic(self, rect):
        monitor = {"top": rect['top'], "left": rect['left'], "width": rect['width'], "height": rect['height']}
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.temp_video_path, fourcc, 15.0, (monitor["width"], monitor["height"]))

        with mss.mss() as sct:
            while self.is_recording:
                try:
                    img = np.array(sct.grab(monitor))
                    frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    out.write(frame)
                except: break
        out.release()
        self.root.after(100, self.process_and_solve)

    def stop_recording(self):
        self.is_recording = False
        self.is_stopping = True
        self.lbl_status.configure(text="กำลังตัดวิดีโอและวิเคราะห์...", text_color="#F2CC8F")
        self.btn_stop.configure(state="disabled")

    def process_and_solve(self):
        try:
            skip_sec = float(self.ent_skip.get())
        except:
            skip_sec = 0.0

        cap = cv2.VideoCapture(self.temp_video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frames_to_skip = int(fps * skip_sec)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if frames_to_skip >= total_frames:
            print("Skip เยอะเกินความยาวคลิป! เริ่มที่ 0 แทน")
            frames_to_skip = 0
            
        cap.set(cv2.CAP_PROP_POS_FRAMES, frames_to_skip)
        
        ret, start_frame = cap.read()
        if not ret: 
            print("อ่านไฟล์วิดีโอไม่ได้")
            self.lbl_status.configure(text="ล้มเหลว: อ่านไฟล์วิดีโอไม่ได้", text_color="red")
            self.btn_start.configure(state="normal")
            return

        h, w, _ = start_frame.shape
        if self.custom_grid_rect:
            x_start, y_start, x_end, y_end = self.custom_grid_rect
        else:
            y_start, y_end = int(h * 0.18), int(h * 0.90)
            x_start, x_end = int(w * 0.05), int(w * 0.95)

        ROWS, COLS = 3, 8
        cell_h = (y_end - y_start) // ROWS
        cell_w = (x_end - x_start) // COLS
        
        final_canvas = start_frame.copy()
        best_scores = [[-1.0]*COLS for _ in range(ROWS)]

        while True:
            ret, frame = cap.read()
            if not ret: break
            for r in range(ROWS):
                for c in range(COLS):
                    y1 = y_start + (r * cell_h)
                    y2 = y1 + cell_h
                    x1 = x_start + (c * cell_w)
                    x2 = x1 + cell_w
                    
                    roi = frame[y1+5:y2-5, x1+5:x2-5]
                    if roi.size == 0: continue
                    (_, std) = cv2.meanStdDev(roi)
                    score = np.mean(std)
                    if score > best_scores[r][c]:
                        best_scores[r][c] = score
                        final_canvas[y1:y2, x1:x2] = frame[y1:y2, x1:x2]

        cap.release()
        cv2.imwrite(self.output_image_path, final_canvas)
        self.display_result_image()
        self.btn_start.configure(state="normal")
        threading.Thread(target=self.solve_with_hybrid, args=(final_canvas, x_start, y_start, x_end, y_end)).start()

    def solve_with_hybrid(self, img, x_start, y_start, x_end, y_end):
        self.root.after(0, lambda: self.lbl_status.configure(text="ใช้ระบบ Lab Color (ตัดแสงวิบวับ)..."))
        
        target_name = self.combo_windows.get()
        try:
             window = gw.getWindowsWithTitle(target_name)[0]
             self.last_window_rect = {'left': window.left, 'top': window.top, 'width': window.width, 'height': window.height}
        except:
            print("Cannot find window during solve phase, using old rect")

        win_w = self.last_window_rect['width']
        win_h = self.last_window_rect['height']
        img_h, img_w, _ = img.shape
        scale_x = img_w / win_w
        scale_y = img_h / win_h
        
        real_x_start = int(x_start * scale_x)
        real_y_start = int(y_start * scale_y)
        real_x_end = int(x_end * scale_x)
        real_y_end = int(y_end * scale_y)

        if (real_x_end - real_x_start) < 10:
            print("Grid ผิดปกติ! ใช้ค่า Default")
            real_x_start, real_x_end = int(img_w * 0.05), int(img_w * 0.95)
            real_y_start, real_y_end = int(img_h * 0.18), int(img_h * 0.90)

        ROWS, COLS = 3, 8
        cell_h = (real_y_end - real_y_start) // ROWS
        cell_w = (real_x_end - real_x_start) // COLS

        cards = []


        for r in range(ROWS):
            for c in range(COLS):
                y1 = real_y_start + (r * cell_h)
                y2 = y1 + cell_h
                x1 = real_x_start + (c * cell_w)
                x2 = x1 + cell_w
                margin_h = int(cell_h * 0.12)
                margin_w = int(cell_w * 0.12)
                y1_cut = max(0, y1 + margin_h)
                y2_cut = min(img_h, y2 - margin_h)
                x1_cut = max(0, x1 + margin_w)
                x2_cut = min(img_w, x2 - margin_w)

                roi = img[y1_cut:y2_cut, x1_cut:x2_cut]
                if roi.size == 0: continue


                
                blurred = cv2.GaussianBlur(roi, (5, 5), 0)
                lab_img = cv2.cvtColor(blurred, cv2.COLOR_BGR2Lab)
                hist_lab = cv2.calcHist([lab_img], [1, 2], None, [32, 32], [0, 256, 0, 256])
                cv2.normalize(hist_lab, hist_lab, 0, 1, cv2.NORM_MINMAX)
                gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
                resized = cv2.resize(gray, (9, 8))
                diff = resized[:, 1:] > resized[:, :-1]
                card_hash = sum([2 ** i for (i, v) in enumerate(diff.flatten()) if v])
                center_x_img = x1 + (cell_w // 2)
                center_y_img = y1 + (cell_h // 2)
                real_click_x = self.last_window_rect['left'] + int(center_x_img / scale_x)
                real_click_y = self.last_window_rect['top'] + int(center_y_img / scale_y)

                cards.append({
                    "id": f"{r}-{c}", 
                    "hist": hist_lab, 
                    "hash": card_hash,
                    "click": (real_click_x, real_click_y), 
                    "used": False
                })

        pairs = []
        all_matches = []
        
        for i in range(len(cards)):
            for j in range(i + 1, len(cards)):
                c1 = cards[i]
                c2 = cards[j]
                score_color = cv2.compareHist(c1['hist'], c2['hist'], cv2.HISTCMP_CORREL)
                dist_hash = bin(c1['hash'] ^ c2['hash']).count('1')
                score_shape = max(0, 1.0 - (dist_hash / 32.0))
                final_score = (score_color * 0.8) + (score_shape * 0.2)

                all_matches.append({
                    "p1": c1, 
                    "p2": c2, 
                    "score": final_score
                })
        
        all_matches.sort(key=lambda x: x['score'], reverse=True)

        for m in all_matches:
            if len(pairs) >= 12: break
            if m['p1']['used'] or m['p2']['used']: continue
            
            if m['score'] < 0.75: continue
            
            m['p1']['used'] = True
            m['p2']['used'] = True
            pairs.append((m['p1'], m['p2']))
            print(f"Match: {m['p1']['id']}-{m['p2']['id']} Score: {m['score']:.2f}")

        # เริ่มคลิก
        self.root.after(0, lambda: self.lbl_status.configure(text=f"เจอ {len(pairs)} คู่! กำลังคลิก...", text_color="#81B29A"))
        time.sleep(1.0)
        
        self.is_stopping = False
        for p1, p2 in pairs:
            if self.is_stopping:
                print("Force stopped clicking")
                break
            
            pyautogui.click(p1["click"][0], p1["click"][1])
            time.sleep(0.1)
            pyautogui.click(p2["click"][0], p2["click"][1])
            time.sleep(0.35)
            
        self.root.after(0, lambda: self.lbl_status.configure(text="เสร็จสิ้น!", text_color="#81B29A"))

    def display_result_image(self):
        if os.path.exists(self.output_image_path):
            img = Image.open(self.output_image_path)
            # Adjust to label size (roughly)
            # winfo_width() might be 1 if not drawn yet, use fallback
            w_size = self.lbl_image.winfo_width()
            if w_size < 100: w_size = 300
            
            w_percent = (w_size / float(img.size[0]))
            h_size = int((float(img.size[1]) * float(w_percent)))
            
            img = img.resize((w_size, h_size), Image.Resampling.LANCZOS)
            img_tk = ctk.CTkImage(light_image=img, dark_image=img, size=(w_size, h_size))
            self.lbl_image.configure(image=img_tk, text="")
            self.lbl_image.image = img_tk

if __name__ == "__main__":
    # CustomTkinter base initialization
    root = ctk.CTk()
    app = GridRevealApp(root)
    root.mainloop()