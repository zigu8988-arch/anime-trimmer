import os
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import pysubs2

def time_str_to_sec(time_str):
    time_str = time_str.strip()
    if not time_str:
        return None
    parts = time_str.split(':')
    try:
        if len(parts) == 1:
            return float(parts[0])
        elif len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        elif len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except ValueError:
        return None
    return None

class ManualAnimeTrimmerApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("정밀 프레임 애니메이션 OP/ED 컷 & 자막 조절기")
        self.geometry("520x440")
        self.resizable(False, False)

        frame_inputs = tk.LabelFrame(self, text=" 잘라낼 구간 설정 (형식: 분:초 또는 초 / 예: 1:30 또는 90) ", padx=15, pady=15)
        frame_inputs.pack(fill="x", padx=15, pady=15)

        tk.Label(frame_inputs, text="오프닝 시작 시간:").grid(row=0, column=0, sticky="w", pady=5)
        self.op_start_entry = tk.Entry(frame_inputs, width=12)
        self.op_start_entry.insert(0, "0:00")
        self.op_start_entry.grid(row=0, column=1, padx=5)

        tk.Label(frame_inputs, text="오프닝 종료 시간:").grid(row=0, column=2, sticky="w", pady=5)
        self.op_end_entry = tk.Entry(frame_inputs, width=12)
        self.op_end_entry.insert(0, "1:30")
        self.op_end_entry.grid(row=0, column=3, padx=5)

        tk.Label(frame_inputs, text="엔딩 시작 시간:").grid(row=1, column=0, sticky="w", pady=10)
        self.ed_start_entry = tk.Entry(frame_inputs, width=12)
        self.ed_start_entry.insert(0, "22:00")
        self.ed_start_entry.grid(row=1, column=1, padx=5)

        tk.Label(frame_inputs, text="(이 시간 이후부터 끝까지 모두 삭제됩니다)", fg="gray").grid(row=1, column=2, columnspan=2, sticky="w")

        self.drop_label = tk.Label(
            self,
            text="📂 여기에 애니메이션 동영상 파일을 드래그하세요\n\n(정확한 시간 맞춤 재인코딩 편집 & 자막 싱크 자동 조절)",
            bg="#f0f4f8",
            fg="#1a73e8",
            font=("맑은 고딕", 11, "bold"),
            relief="ridge",
            bd=2
        )
        self.drop_label.pack(expand=True, fill="both", padx=15, pady=10)
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.on_drop)

        self.status_var = tk.StringVar(value="대기 중... 시간을 확인한 후 파일을 드롭하세요.")
        self.status_label = tk.Label(self, textvariable=self.status_var, fg="#333333", anchor="w")
        self.status_label.pack(fill="x", padx=15, pady=(0, 15))

    def on_drop(self, event):
        file_path = event.data.strip()
        if file_path.startswith('{') and file_path.endswith('}'):
            file_path = file_path[1:-1]
        if not os.path.isfile(file_path):
            messagebox.showerror("오류", "유효한 파일이 아닙니다.")
            return

        op_start = time_str_to_sec(self.op_start_entry.get())
        op_end = time_str_to_sec(self.op_end_entry.get())
        ed_start = time_str_to_sec(self.ed_start_entry.get())

        if op_start is None or op_end is None or ed_start is None:
            messagebox.showerror("입력 오류", "시간 형식을 올바르게 입력해주세요. (예: 1:30 또는 90)")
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
            self.status_var.set("정밀 편집 및 인코딩 중... 잠시만 기다려주세요.")
            folder = os.path.dirname(video_path)
            filename = os.path.basename(video_path)
            name, ext = os.path.splitext(filename)
            out_video_path = os.path.join(folder, f"{name}_cut{ext}")

            if op_start == 0:
                cmd = ["ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start), "-i", video_path, "-c:v", "libx264", "-c:a", "aac", out_video_path]
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                part1 = os.path.join(folder, f"temp_p1_{name}.mp4")
                part2 = os.path.join(folder, f"temp_p2_{name}.mp4")
                concat_list = os.path.join(folder, f"temp_list_{name}.txt")

                subprocess.run(["ffmpeg", "-y", "-ss", "0", "-to", str(op_start), "-i", video_path, "-c:v", "libx264", "-c:a", "aac", part1], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start), "-i", video_path, "-c:v", "libx264", "-c:a", "aac", part2], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                with open(concat_list, "w", encoding="utf-8") as f:
                    f.write(f"file '{part1}'\n")
                    f.write(f"file '{part2}'\n")

                subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", out_video_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                for temp_f in (part1, part2, concat_list):
                    if os.path.exists(temp_f):
                        os.remove(temp_f)

            sub_msg = "자막 파일 없음"
            for sub_ext in ('.srt', '.ass', '.ssa'):
                sub_path = os.path.join(folder, name + sub_ext)
                if os.path.exists(sub_path):
                    self.status_var.set("자막 싱크 정밀 조절 중...")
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
            if line.start >= ed_start_ms: continue
            if line.start >= op_start_ms and line.end <= op_end_ms: continue
            if line.end <= op_start_ms: new_events.append(line)
            elif line.start >= op_end_ms:
                line.start -= shift_ms
                line.end = min(line.end, ed_start_ms) - shift_ms
                new_events.append(line)
        subs.events = new_events
        subs.save(out_sub_path)

if __name__ == "__main__":
    app = ManualAnimeTrimmerApp()
    app.mainloop()
