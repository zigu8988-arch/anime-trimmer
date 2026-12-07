import os, re, subprocess, threading, tkinter as tk
from tkinter import messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import requests, pysubs2

def parse_filename(filename):
    name_no_ext, _ = os.path.splitext(filename)
    cleaned = re.sub(r'\[.*?\]|\(.*?\)', '', name_no_ext).strip()
    ep_match = re.search(r'(?:[Ee]p(?:isod[Ee])?[\.\s]*)?(\d+)(?:\D|$)', cleaned)
    if ep_match:
        return cleaned[:ep_match.start()].strip(" -_._") or cleaned, int(ep_match.group(1))
    return cleaned, 1

def fetch_skip_times(anime_title, episode):
    try:
        res = requests.get(f"https://api.jikan.moe/v4/anime?q={requests.utils.quote(anime_title)}&limit=1", timeout=5)
        if res.status_code != 200 or not res.json().get("data"): return None, None
        mal_id = res.json()["data"][0]["mal_id"]
        skip_res = requests.get(f"https://api.aniskip.com/v2/skip-times/{mal_id}/{episode}?types[]=op&types[]=ed", timeout=5)
        if skip_res.status_code != 200 or not skip_res.json().get("found"): return None, None
        op_times, ed_start = None, None
        for item in skip_res.json().get("results", []):
            if item.get("skip_type") == "op": op_times = (item["interval"]["start_time"], item["interval"]["end_time"])
            elif item.get("skip_type") == "ed": ed_start = item["interval"]["start_time"]
        return op_times, ed_start
    except: return None, None

class AutoAnimeTrimmerApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("AI 자동 애니메이션 OP/ED 컷 & 자막 싱크 조절기")
        self.geometry("480x320")
        self.resizable(False, False)
        tk.Label(self, text="애니메이션 동영상 파일을 아래에 드래그하세요.\nDB에서 OP/ED 구간을 자동 인식하여 즉시 편집합니다.", font=("맑은 고딕", 10), fg="#555555").pack(pady=15)
        self.drop_label = tk.Label(self, text="📂 파일 드래그 존\n\n(마우스로 동영상 파일을 올려놓으세요)", bg="#f0f4f8", fg="#1a73e8", font=("맑은 고딕", 12, "bold"), relief="ridge", bd=2)
        self.drop_label.pack(expand=True, fill="both", padx=20, pady=10)
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.on_drop)
        self.status_var = tk.StringVar(value="대기 중...")
        tk.Label(self, textvariable=self.status_var, fg="#333333", anchor="w").pack(fill="x", padx=20, pady=(0, 15))

    def on_drop(self, event):
        file_path = event.data.strip()
        if file_path.startswith('{') and file_path.endswith('}'): file_path = file_path[1:-1]
        if not os.path.isfile(file_path):
            messagebox.showerror("오류", "유효한 파일이 아닙니다.")
            return
        threading.Thread(target=self.process_auto_media, args=(file_path,), daemon=True).start()

    def process_auto_media(self, video_path):
        try:
            filename = os.path.basename(video_path)
            folder = os.path.dirname(video_path)
            name, ext = os.path.splitext(filename)
            self.status_var.set("파일명 분석 및 애니메이션 DB 검색 중...")
            anime_title, episode = parse_filename(filename)
            self.status_var.set(f"검색어: [{anime_title}] {episode}화 - OP/ED 정보 조회 중...")
            op_times, ed_start = fetch_skip_times(anime_title, episode)
            if not op_times:
                self.status_var.set("⚠️ DB 정보 없음. 기본 표준값(1분30초/22분) 적용")
                op_start, op_end = 0.0, 90.0
            else:
                op_start, op_end = op_times
            if not ed_start: ed_start = 1320.0
            self.status_var.set(f"인식 완료! OP: {op_start}~{op_end}초 / ED시작: {ed_start}초. 편집 시작...")
            out_video_path = os.path.join(folder, f"{name}_autocut{ext}")
            if op_start == 0:
                cmd = ["ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start), "-i", video_path, "-c", "copy", "-avoid_negative_ts", "make_zero", out_video_path]
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                part1 = os.path.join(folder, f"temp_p1_{name}{ext}")
                part2 = os.path.join(folder, f"temp_p2_{name}{ext}")
                concat_list = os.path.join(folder, f"temp_list_{name}.txt")
                subprocess.run(["ffmpeg", "-y", "-ss", "0", "-to", str(op_start), "-i", video_path, "-c", "copy", part1], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["ffmpeg", "-y", "-ss", str(op_end), "-to", str(ed_start), "-i", video_path, "-c", "copy", part2], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                with open(concat_list, "w", encoding="utf-8") as f:
                    f.write(f"file '{part1}'\nfile '{part2}'\n")
                subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", out_video_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for temp_f in (part1, part2, concat_list):
                    if os.path.exists(temp_f): os.remove(temp_f)
            sub_msg = "자막 파일 없음"
            for sub_ext in ('.srt', '.ass', '.ssa'):
                sub_path = os.path.join(folder, name + sub_ext)
                if os.path.exists(sub_path):
                    self.status_var.set("자막 싱크 자동 조절 중...")
                    out_sub_path = os.path.join(folder, f"{name}_autocut{sub_ext}")
                    self.sync_subtitle(sub_path, out_sub_path, op_start, op_end, ed_start)
                    sub_msg = f"자막 싱크 조절 완료: {name}_autocut{sub_ext}"
                    break
            self.status_var.set("모든 작업 완료!")
            messagebox.showinfo("자동 편집 완료", f"애니메이션: {anime_title} {episode}화\n저장 경로:\n{out_video_path}\n\n{sub_msg}")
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
    app = AutoAnimeTrimmerApp()
    app.mainloop()
