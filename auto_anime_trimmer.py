import os
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox, filedialog
from tkinterdnd2 import DND_FILES, TkinterDnD
import pysubs2

class ModernAnimeTrimmerApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Anime Trimmer Studio")
        self.geometry("640x520")
        self.configure(bg="#1e1e1e") # 다크 모드 배경색
        self.resizable(False, False)

        self.selected_file_path = None

        # 1. 상단 파일 첨부 영역 (다크 테마 카드 스타일)
        file_frame = tk.LabelFrame(self, text=" 동영상 파일 관리 ", bg="#1e1e1e", fg="#00d2ff", font=("맑은 고딕", 10, "bold"), padx=15, pady=15)
        file_frame.pack(fill="x", padx=20, pady=15)

        self.file_label = tk.Label(
            file_frame, 
            text="📂 동영상 파일을 여기에 마우스로 드래그하거나\n[파일 찾기] 버튼을 눌러 선택하세요.",
            bg="#2d2d2d", 
            fg="#aaaaaa", 
            font=("맑은 고딕", 10),
            relief="flat",
            padx=10, pady=15
        )
        self.file_label.pack(fill="x", pady=(0, 10))

        # 드래그 앤 드롭 바인딩
        self.file_label.drop_target_register(DND_FILES)
        self.file_label.dnd_bind('<<Drop>>', self.on_drop_file)

        btn_select = tk.Button(
            file_frame, text="📁 파일 찾기", bg="#333333", fg="#ffffff",
            font=("맑은 고딕", 9, "bold"), relief="flat", padx=15, pady=5,
            command=self.browse_file
        )
        btn_select.pack(anchor="e")

        # 2. 구간 설정 프레임
        frame_inputs = tk.LabelFrame(self, text=" 편집 구간 설정 (시 : 분 : 초) ", bg="#1e1e1e", fg="#00d2ff", font=("맑은 고딕", 10, "bold"), padx=15, pady=10)
        frame_inputs.pack(fill="x", padx=20, pady=5)

        # 오프닝 시작/종료
        tk.Label(frame_inputs, text="오프닝 시작:", bg="#1e1e1e", fg="#ffffff", font=("맑은 고딕", 9)).grid(row=0, column=0, sticky="w", pady=4)
        self.op_start_h, self.op_start_m, self.op_start_s = self.create_time_row(frame_inputs, 0, "00", "00", "00")

        tk.Label(frame_inputs, text="오프닝 종료:", bg="#1e1e1e", fg="#ffffff", font=("맑은 고딕", 9)).grid(row=1, column=0, sticky="w", pady=4)
        self.op_end_h, self.op_end_m, self.op_end_s = self.create_time_row(frame_inputs, 1, "00", "01", "30")

        # 엔딩 시작 (체크박스)
        self.use_ed_start_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame_inputs, text="엔딩 시작:", variable=self.use_ed_start_var,
            command=self.toggle_ed_start, bg="#1e1e1e", fg="#ffffff", selectcolor="#2d2d2d",
            activebackground="#1e1e1e", activeforeground="#ffffff", font=("맑은 고딕", 9)
        ).grid(row=2, column=0, sticky="w", pady=4)
        self.ed_start_h, self.ed_start_m, self.ed_start_s = self.create_time_row(frame_inputs, 2, "00", "22", "00")

        # 엔딩 종료 (체크박스)
        self.use_ed_end_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            frame_inputs, text="엔딩 종료:", variable=self.use_ed_end_var,
            command=self.toggle_ed_end, bg="#1e1e1e", fg="#ffffff", selectcolor="#2d2d2d",
            activebackground="#1e1e1e", activeforeground="#ffffff", font=("맑은 고딕", 9)
        ).grid(row=3, column=0, sticky="w", pady=4)
        self.ed_end_h, self.ed_end_m, self.ed_end_s = self.create_time_row(frame_inputs, 3, "00", "23", "40")

        self.toggle_ed_start()
        self.toggle_ed_end()

        # 3. 하단 실행 버튼 및 상태 바
        bottom_frame = tk.Frame(self, bg="#1e1e1e")
        bottom_frame.pack(fill="x", padx=20, pady=15)

        self.status_var = tk.StringVar(value="대기 중... 동영상을 추가한 뒤 [작업 시작]을 누르세요.")
        status_label = tk.Label(bottom_frame, textvariable=self.status_var, bg="#1e1e1e", fg="#00e676", font=("맑은 고딕", 9), anchor="w")
        status_label.pack(side="left", fill="x", expand=True)

        btn_run = tk.Button(
            bottom_frame, text="▶ 작업 시작", bg="#00d2ff", fg="#1e1e1e",
            font=("맑은 고딕", 11, "bold"), relief="flat", padx=20, pady=8,
            command=self.start_processing
        )
        btn_run.pack(side="right")

    def create_time_row(self, parent, row, d_h, d_m, d_s):
        """시, 분, 초 입력 칸 생성 헬퍼"""
        f = tk.Frame(parent, bg="#1e1e1e")
        f.grid(row=row, column=1, sticky="w", padx=5)

        h_e = tk.Entry(f, width=3, justify="center", bg="#2d2d2d", fg="#ffffff", insertbackground="white", font=("맑은 고딕", 10))
        h_e.insert(0, d_h); h_e.pack(side="left")
        tk.Label(f, text=":", bg="#1e1e1e", fg="#ffffff").pack(side="left", padx=2)

        m_e = tk.Entry(f, width=3, justify="center", bg="#2d2d2d", fg="#ffffff", insertbackground="white", font=("맑은 고딕", 10))
        m_e.insert(0, d_m); m_e.pack(side="left")
        tk.Label(f, text=":", bg="#1e1e1e", fg="#ffffff").pack(side="left", padx=2)

        s_e = tk.Entry(f, width=3, justify="center", bg="#2d2d2d", fg="#ffffff", insertbackground="white", font=("맑은 고딕", 10))
        s_e.insert(0, d_s); s_e.pack(side="left")
        return h_e, m_e, s_e

    def toggle_ed_start(self):
        state = "normal" if self.use_ed_start_var.get() else "disabled"
        for e in (self.ed_start_h, self.ed_start_m, self.ed_start_s): e.config(state=state)

    def toggle_ed_end(self):
        state = "normal" if self.use_ed_end_var.get() else "disabled"
        for e in (self.ed_end_h, self.ed_end_m, self.ed_end_s): e.config(state=state)

    def browse_file(self):
        file_path = filedialog.askopenfilename(title="동영상 파일 선택", filetypes=[("Video Files", "*.mp4 *.mkv *.avi *.mov"), ("All Files", "*.*")])
        if file_path:
            self.set_file(file_path)

    def on_drop_file(self, event):
        file_path = event.data.strip()
        if file_path.startswith('{') and file_path.endswith('}'): file_path = file_path[1:-1]
        if os.path.isfile(file_path):
            self.set_file(file_path)

    def set_file(self, path):
        self.selected_file_path = path
        filename = os.path.basename(path)
        self.file_label.config(text=f"✅ 선택된 파일:\n{filename}", fg="#00e676")

    def get_seconds(self, h_e, m_e, s_e):
        try:
            return int(h_e.get() or 0) * 3600 + int(m_e.get() or 0) * 60 + float(s_e.get() or 0)
        except ValueError:
            return None

    def start_processing(self):
        if not self.selected_file_path or not os.path.isfile(self.selected_file_path):
            messagebox.showerror("오류", "먼저 편집할 동영상 파일을 드래그하거나 선택해주세요.")
            return

        op_start = self.get_seconds(self.op_start_h, self.op_start_m, self.op_start_s)
        op_end = self.get_seconds(self.op_end_h, self.op_end_m, self.op_end_s)
        ed_start = self.get_seconds(self.ed_start_h, self.ed_start_m, self.ed_start_s) if self.use_ed_start_var.get() else None
        ed_end = self.get_seconds(self.ed_end_h, self.ed_end_m, self.ed_end_s) if self.use_ed_end_var.get() else None

        if op_start is None or op_end is None:
            messagebox.showerror("입력 오류", "시간 칸에 올바른 숫자를 입력해주세요.")
            return

        threading.Thread(
            target=self.process_media,
            args=(self.selected_file_path, op_start, op_end, ed_start, ed_end),
            daemon=True
        ).start()

    def process_media(self, video_path, op_start, op_end, ed_start, ed_end):
        try:
            self.status_var.set("⏳ 키프레임 무손실 컷 편집 진행 중...")
            folder = os.path.dirname(video_path)
            filename = os.path.basename(video_path)
            name, ext = os.path.splitext(filename)
            out_video_path = os.path.join(folder, f"{name}_cut{ext}")

            part1 = os.path.join(folder, f"temp_p1_{name}{ext}") if op_start > 0 else None
            part2 = os.path.join(folder, f"temp_p2_{name}{ext}")
            part3 = os.path.join(folder, f"temp_p3_{name}{ext}") if ed_end is not None else None
            concat_list = os.path.join(folder, f"temp_list_{name}.txt")

            if op_start > 0:
                subprocess.run(["ffmpeg", "-y", "-ss", "0", "-to", str(op_start), "-i", video_path, "-c", "copy", part1], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            if ed_start is not None:
                subprocess.run(["ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start), "-i", video_path, "-c", "copy", part2], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["ffmpeg", "-y", "-ss", str(op_end), "-i", video_path, "-c", "copy", part2], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            if ed_end is not None:
                subprocess.run(["ffmpeg", "-y", "-ss", str(ed_end), "-i", video_path, "-c", "copy", part3], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            with open(concat_list, "w", encoding="utf-8") as f:
                if part1 and os.path.exists(part1): f.write(f"file '{part1}'\n")
                if part2 and os.path.exists(part2): f.write(f"file '{part2}'\n")
                if part3 and os.path.exists(part3): f.write(f"file '{part3}'\n")

            subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", out_video_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            for temp_f in (part1, part2, part3, concat_list):
                if temp_f and os.path.exists(temp_f): os.remove(temp_f)

            # 자막 동기화
            sub_msg = "자막 파일 없음"
            for sub_ext in ('.srt', '.ass', '.ssa'):
                sub_path = os.path.join(folder, name + sub_ext)
                if os.path.exists(sub_path):
                    self.status_var.set("⏳ 자막 싱크 조절 중...")
                    out_sub_path = os.path.join(folder, f"{name}_cut{sub_ext}")
                    self.sync_subtitle(sub_path, out_sub_path, op_start, op_end, ed_start, ed_end)
                    sub_msg = f"자막 싱크 완료: {name}_cut{sub_ext}"
                    break

            self.status_var.set("✨ 작업 완료!")
            messagebox.showinfo("성공", f"편집된 동영상이 저장되었습니다:\n{name}_cut{ext}\n\n{sub_msg}")

        except Exception as e:
            self.status_var.set("❌ 오류 발생")
            messagebox.showerror("오류", f"작업 중 문제가 발생했습니다:\n{str(e)}")

    def sync_subtitle(self, sub_path, out_sub_path, op_start, op_end, ed_start, ed_end):
        subs = pysubs2.load(sub_path)
        op_start_ms = int(op_start * 1000)
        op_end_ms = int(op_end * 1000)
        ed_start_ms = int(ed_start * 1000) if ed_start is not None else None
        ed_end_ms = int(ed_end * 1000) if ed_end is not None else None
        
        op_duration_ms = op_end_ms - op_start_ms
        ed_cut_duration_ms = (ed_end_ms - ed_start_ms) if (ed_start_ms is not None and ed_end_ms is not None) else 0

        new_events = []
        for line in subs:
            if op_start_ms <= line.start and line.end <= op_end_ms: continue
            if ed_start_ms is not None:
                if ed_end_ms is not None:
                    if ed_start_ms <= line.start and line.end <= ed_end_ms: continue
                else:
                    if line.start >= ed_start_ms: continue

            if line.end <= op_start_ms:
                new_events.append(line)
            elif line.start >= op_end_ms and (ed_start_ms is None or line.end <= ed_start_ms):
                line.start -= op_duration_ms; line.end -= op_duration_ms
                new_events.append(line)
            elif ed_end_ms is not None and line.start >= ed_end_ms:
                total_shift = op_duration_ms + ed_cut_duration_ms
                line.start -= total_shift; line.end -= total_shift
                new_events.append(line)

        subs.events = new_events
        subs.save(out_sub_path)

if __name__ == "__main__":
    app = ModernAnimeTrimmerApp()
    app.mainloop()
