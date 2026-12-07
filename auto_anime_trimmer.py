import os
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import pysubs2

class SplitAnimeTrimmerApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("애니메이션 OP/ED 컷 & 자막 조절기 (시·분·초 분리 입력)")
        self.geometry("540x480")
        self.resizable(False, False)

        # 시간 입력 프레임
        frame_inputs = tk.LabelFrame(self, text=" 잘라낼 구간 설정 (시 : 분 : 초 형식 입력) ", padx=15, pady=15)
        frame_inputs.pack(fill="x", padx=15, pady=15)

        # 안내 레이블
        tk.Label(frame_inputs, text="구분자(:)는 자동 입력되며, 숫자만 입력하시면 됩니다.", fg="gray", font=("맑은 고딕", 9)).grid(row=0, column=0, columnspan=10, sticky="w", pady=(0, 10))

        # --- 오프닝 시작 시간 ---
        tk.Label(frame_inputs, text="오프닝 시작:").grid(row=1, column=0, sticky="w", pady=5)
        self.op_start_h = self.create_time_entry(frame_inputs, 1, 1, "00")
        tk.Label(frame_inputs, text=":").grid(row=1, column=2)
        self.op_start_m = self.create_time_entry(frame_inputs, 1, 3, "00")
        tk.Label(frame_inputs, text=":").grid(row=1, column=4)
        self.op_start_s = self.create_time_entry(frame_inputs, 1, 5, "00")

        # --- 오프닝 종료 시간 ---
        tk.Label(frame_inputs, text="오프닝 종료:").grid(row=2, column=0, sticky="w", pady=5)
        self.op_end_h = self.create_time_entry(frame_inputs, 2, 1, "00")
        tk.Label(frame_inputs, text=":").grid(row=2, column=2)
        self.op_end_m = self.create_time_entry(frame_inputs, 2, 3, "01")
        tk.Label(frame_inputs, text=":").grid(row=2, column=5) # 기본 예시: 1분 30초
        self.op_end_s = self.create_time_entry(frame_inputs, 2, 5, "30")

        # --- 엔딩 시작 시간 ---
        tk.Label(frame_inputs, text="엔딩 시작:").grid(row=3, column=0, sticky="w", pady=5)
        self.ed_start_h = self.create_time_entry(frame_inputs, 3, 1, "00")
        tk.Label(frame_inputs, text=":").grid(row=3, column=2)
        self.ed_start_m = self.create_time_entry(frame_inputs, 3, 3, "22") # 기본 예시: 22분 00초
        tk.Label(frame_inputs, text=":").grid(row=3, column=4)
        self.ed_start_s = self.create_time_entry(frame_inputs, 3, 5, "00")

        tk.Label(frame_inputs, text="(이 시간 이후부터 끝까지 모두 삭제)", fg="gray", font=("맑은 고딕", 9)).grid(row=3, column=6, columnspan=4, padx=10, sticky="w")

        # 드래그 앤 드롭 영역
        self.drop_label = tk.Label(
            self,
            text="📂 여기에 애니메이션 동영상 파일을 드래그하세요\n\n(키프레임 무손실 컷 & 자막 싱크 자동 조절)",
            bg="#f0f4f8",
            fg="#1a73e8",
            font=("맑은 고딕", 11, "bold"),
            relief="ridge",
            bd=2
        )
        self.drop_label.pack(expand=True, fill="both", padx=15, pady=10)
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.on_drop)

        # 상태 표시줄
        self.status_var = tk.StringVar(value="대기 중... 시간을 확인한 후 파일을 드롭하세요.")
        self.status_label = tk.Label(self, textvariable=self.status_var, fg="#333333", anchor="w")
        self.status_label.pack(fill="x", padx=15, pady=(0, 15))

    def create_time_entry(self, parent, row, col, default_val):
        """시, 분, 초 입력을 위한 2자리 제한 엔트리 생성 헬퍼"""
        entry = tk.Entry(parent, width=4, justify="center", font=("맑은 고딕", 10))
        entry.insert(0, default_val)
        entry.grid(row=row, column=col, padx=2)
        return entry

    def get_seconds(self, h_entry, m_entry, s_entry):
        """입력된 시, 분, 초를 총 초(float)로 변환"""
        try:
            h = int(h_entry.get().strip() or 0)
            m = int(m_entry.get().strip() or 0)
            s = float(s_entry.get().strip() or 0)
            return h * 3600 + m * 60 + s
        except ValueError:
            return None

    def on_drop(self, event):
        file_path = event.data.strip()
        if file_path.startswith('{') and file_path.endswith('}'):
            file_path = file_path[1:-1]

        if not os.path.isfile(file_path):
            messagebox.showerror("오류", "유효한 파일이 아닙니다.")
            return

        op_start = self.get_seconds(self.op_start_h, self.op_start_m, self.op_start_s)
        op_end = self.get_seconds(self.op_end_h, self.op_end_m, self.op_end_s)
        ed_start = self.get_seconds(self.ed_start_h, self.ed_start_m, self.ed_start_s)

        if op_start is None or op_end is None or ed_start is None:
            messagebox.showerror("입력 오류", "시간 칸에는 숫자만 정확히 입력해주세요.")
            return

        if not (0 <= op_start < op_end < ed_start):
            messagebox.showerror("구간 오류", "시간 순서가 올바르지 않습니다.\n(0 <= 오프닝 시작 < 오프닝 종료 < 엔딩 시작)")
            return

        threading.Thread(
            target=self.process_media,
            args=(file_path, op_start, op_end, ed_start),
            daemon=True
        ).start()

    def process_media(self, video_path, op_start, op_end, ed_start):
        try:
            self.status_var.set("키프레임 무손실 컷 편집 중... 잠시만 기다려주세요.")
            folder = os.path.dirname(video_path)
            filename = os.path.basename(video_path)
            name, ext = os.path.splitext(filename)

            out_video_path = os.path.join(folder, f"{name}_cut{ext}")

            # 키프레임 기반 무손실 스트림 복사 (-c copy)
            if op_start == 0:
                cmd = [
                    "ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start),
                    "-i", video_path, "-c", "copy", "-avoid_negative_ts", "make_zero",
                    out_video_path
                ]
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                part1 = os.path.join(folder, f"temp_p1_{name}{ext}")
                part2 = os.path.join(folder, f"temp_p2_{name}{ext}")
                concat_list = os.path.join(folder, f"temp_list_{name}.txt")

                subprocess.run([
                    "ffmpeg", "-y", "-ss", "0", "-to", str(op_start),
                    "-i", video_path, "-c", "copy", part1
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                subprocess.run([
                    "ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start),
                    "-i", video_path, "-c", "copy", part2
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                with open(concat_list, "w", encoding="utf-8") as f:
                    f.write(f"file '{part1}'\n")
                    f.write(f"file '{part2}'\n")

                subprocess.run([
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", concat_list, "-c", "copy", out_video_path
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                for temp_f in (part1, part2, concat_list):
                    if os.path.exists(temp_f):
                        os.remove(temp_f)

            # 자막 싱크 자동 조절
            sub_msg = "자막 파일 없음"
            for sub_ext in ('.srt', '.ass', '.ssa'):
                sub_path = os.path.join(folder, name + sub_ext)
                if os.path.exists(sub_path):
                    self.status_var.set("자막 싱크 조절 중...")
                    out_sub_path = os.path.join(folder, f"{name}_cut{sub_ext}")
                    self.sync_subtitle(sub_path, out_sub_path, op_start, op_end, ed_start)
                    sub_msg = f"자막 싱크 조절 완료: {name}_cut{sub_ext}"
                    break

            self.status_var.set("모든 작업 완료!")
            messagebox.showinfo("편집 완료", f"저장 완료:\n{name}_cut{ext}\n\n{sub_msg}")

        except Exception as e:
            self.status_var.set("오류 발생")
            messagebox.showerror("오류", f"작업 중 문제가 발생했습니다:\n{str(e)}")

    def sync_subtitle(self, sub_path, out_sub_path, op_start, op_end, ed_start):
        subs = pysubs2.load(sub_path)
        op_start_ms = int(op_start * 1000)
        op_end_ms = int(op_end * 1000)
        ed_start_ms = int(ed_start * 1000)
        shift_ms = op_end_ms - op_start_ms

        new_events = []
        for line in subs:
            if line.start >= ed_start_ms:
                continue
            if line.start >= op_start_ms and line.end <= op_end_ms:
                continue
            if line.end <= op_start_ms:
                new_events.append(line)
            elif line.start >= op_end_ms:
                line.start -= shift_ms
                line.end = min(line.end, ed_start_ms) - shift_ms
                new_events.append(line)

        subs.events = new_events
        subs.save(out_sub_path)

if __name__ == "__main__":
    app = SplitAnimeTrimmerApp()
    app.mainloop()
