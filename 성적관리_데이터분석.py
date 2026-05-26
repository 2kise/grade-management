"""
성적부: 학사 데이터 플랫폼
================================
학기별 학생 성적을 등록·조회·수정하고 그래프 및 HTML 보고서로 출력하는
Tkinter 기반 데스크탑 애플리케이션.

기능:
    - 성적 CRUD (등록 / 조회 / 수정)
    - CSV 내보내기 / 가져오기
    - 전체·개인별 HTML 성적표 출력 (기본 브라우저)
    - Matplotlib 성적 분포 및 전학기 추이 그래프
    - Windows / macOS / Linux 한글 폰트 자동 설정

Requirements:
    - Python 3.8+
    - matplotlib >= 3.5.0
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
from datetime import datetime
import re 
import webbrowser 
import os 
import platform 

# --- Matplotlib 라이브러리 임포트 ---
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib
import matplotlib.font_manager as fm # 폰트 매니저 추가

# Tkinter 내에 그래프를 그리기 위한 백엔드 설정
matplotlib.use("TkAgg") 

# ==========================================
# [핵심] 한글 폰트 설정 함수 (언제든 재호출 가능하도록 함수화)
# ==========================================
def set_korean_font():
    system_name = platform.system()
    if system_name == 'Windows':
        # 윈도우
        plt.rc('font', family='Malgun Gothic')
    elif system_name == 'Darwin':
        # 맥(Mac)
        plt.rc('font', family='AppleGothic')
    else:
        # 리눅스 (NanumGothic이 설치되어 있어야 함)
        plt.rc('font', family='NanumGothic')

    # 마이너스 기호(-) 깨짐 방지
    plt.rcParams['axes.unicode_minus'] = False

# 프로그램 시작 시 1차 설정
set_korean_font()
# ==========================================

# HTML/CSV 파일 저장을 위한 기본 경로 설정
OUTPUT_DIR = "성적_보고서"
os.makedirs(OUTPUT_DIR, exist_ok=True)

root = tk.Tk()
root.title(" 성적부: 학사 데이터 플랫폼")
root.geometry("1200x780") 
root.resizable(True, True) 

# --- Apple 스타일 ttk 테마 및 설정 ---
style = ttk.Style()
style.theme_use('clam') 

# UI 폰트 설정 (그래프 폰트와 별개)
if platform.system() == 'Windows':
    UI_FONT = 'Malgun Gothic'
else:
    UI_FONT = 'AppleGothic'

DEFAULT_FONT = (UI_FONT, 10)
HEADER_FONT = (UI_FONT, 18, 'normal') 
SECTION_TITLE_FONT = (UI_FONT, 12, 'bold')
BUTTON_FONT = (UI_FONT, 11) 

# 컬러 팔레트
COLOR_PRIMARY = "#1C1C1E" 
COLOR_BACKGROUND = "#F5F5F7"
COLOR_ACCENT = "#007AFF"
COLOR_WHITE = "white"

root.configure(bg=COLOR_BACKGROUND)

# Treeview 스타일
style.configure("Treeview.Heading", font=(UI_FONT, 11, 'bold'), 
                background="#E5E5E5", foreground=COLOR_PRIMARY, padding=[10, 8])
style.configure("Treeview", font=(UI_FONT, 10), rowheight=28, background="white", fieldbackground="white", 
                bordercolor="#DDDDDD", borderwidth=1)
style.map("Treeview", background=[('selected', '#C7E2FF')]) 

# 버튼 스타일
style.configure("TButton", font=BUTTON_FONT, padding=8, background="#E5E5E5", foreground=COLOR_PRIMARY, borderwidth=0, relief="flat")
style.map("TButton", background=[('active', '#DEDEDE')], foreground=[('active', COLOR_PRIMARY)])

# 강조 버튼 스타일
style.configure("Accent.TButton", background=COLOR_ACCENT, foreground="white", borderwidth=0)
style.map("Accent.TButton", background=[('active', '#0066CC')])

# 프레임 스타일
style.configure("TFrame", background=COLOR_BACKGROUND)
style.configure("TLabelframe", background="white", bordercolor="#DDDDDD", relief="flat")
style.configure("TLabelframe.Label", font=SECTION_TITLE_FONT, foreground=COLOR_PRIMARY, background=COLOR_WHITE)
style.configure("TLabel", background=COLOR_WHITE, foreground=COLOR_PRIMARY, font=DEFAULT_FONT)

# Entry 스타일
style.configure("TEntry", fieldbackground="white", borderwidth=1, bordercolor="#DDDDDD")


# --- 전역 데이터 및 기능 ---
student_data = []
columns = ("학번", "이름", "학기", "평균성적") 
semester_records = {}
SEMESTERS = ("1학년 1학기", "1학년 2학기", "2학년 1학기", "2학년 2학기", "3학년 1학기", "3학년 2학기")

def clear_inputs():
    entry_id.delete(0, tk.END)
    entry_name.delete(0, tk.END)
    semester_combo.set(SEMESTERS[0])
    entry_semester_average.delete(0, tk.END)
    messagebox.showinfo("초기화", "입력 필드가 초기화되었습니다.")

def get_all_data_list():
    data_list = []
    for iid in tree.get_children():
        values = tree.item(iid, 'values')
        if len(values) >= 4:
            try:
                data = {
                   "id": values[0], "name": values[1], "semester": values[2],
                   "average": float(values[3]), "iid": iid 
                }
                data_list.append(data)
            except ValueError:
                pass
    return data_list

def rebuild_semester_records():
    semester_records.clear()
    for data in get_all_data_list():
        if data["id"] not in semester_records:
            semester_records[data["id"]] = {"name": data["name"], "grades": {}}
        semester_records[data["id"]]["name"] = data["name"]
        semester_records[data["id"]]["grades"][data["semester"]] = data["average"]

def update_data_list():
    global student_data
    student_data = get_all_data_list()
    rebuild_semester_records()
        
def validate_inputs(mode="register"):
    std_id = entry_id.get().strip()
    name = entry_name.get().strip()
    semester = semester_combo.get().strip()
    average_text = entry_semester_average.get().strip()

    if not all([std_id, name, semester, average_text]):
        messagebox.showwarning("입력 오류", "모든 필드를 입력해주세요.")
        return None
    if not re.fullmatch(r'\d{5,}', std_id):
        messagebox.showwarning("입력 오류", "학번은 5자리 이상의 숫자로 입력해야 합니다.")
        return None
    if not re.fullmatch(r'[가-힣a-zA-Z]+', name):
        messagebox.showwarning("입력 오류", "이름은 한글 또는 영문으로 입력해야 합니다.")
        return None
    if semester not in SEMESTERS:
        messagebox.showwarning("입력 오류", "학기를 올바르게 선택해주세요.")
        return None
    try:
        average = float(average_text)
    except ValueError:
        messagebox.showwarning("입력 오류", "평균성적은 숫자로 입력해야 합니다.")
        return None
    if not (0 <= average <= 4.5):
        messagebox.showwarning("입력 오류", "평균성적은 0에서 4.5 사이여야 합니다.")
        return None
    if mode == "register":
        for data in get_all_data_list():
            if data['id'] == std_id and data['semester'] == semester:
                messagebox.showwarning("등록 오류", f"학번 {std_id}의 {semester} 성적은 이미 등록되어 있습니다.")
                return None
    return (std_id, name, semester, average)
    
def register():
    validated_data = validate_inputs(mode="register")
    if not validated_data: return
    std_id, name, semester, average = validated_data
    new_data = (std_id, name, semester, f"{average:.2f}") 
    tree.insert('', tk.END, values=new_data)
    update_data_list()
    clear_inputs()
    messagebox.showinfo("등록 완료", f"{name} ({std_id}) 학생의 {semester} 성적이 등록되었습니다.")

def search_by_id():
    search_id = entry_id.get().strip()
    if not search_id:
        messagebox.showwarning("조회 오류", "검색할 학번을 입력해주세요.")
        return
    found_item = None
    for iid in tree.get_children():
        values = tree.item(iid, 'values')
        if values and values[0] == search_id:
            found_item = iid
            break
    if found_item:
        values = tree.item(found_item, 'values')
        clear_inputs()
        entry_id.insert(0, values[0]); entry_name.insert(0, values[1]); semester_combo.set(values[2]); entry_semester_average.insert(0, values[3])
        tree.selection_set(found_item); tree.focus(found_item); tree.see(found_item) 
        messagebox.showinfo("조회 성공", f"학번 {search_id}의 성적 데이터를 찾았습니다.")
    else:
        messagebox.showinfo("조회 결과", f"학번 {search_id}를 찾을 수 없습니다. 입력 필드가 초기화되었습니다.")
        clear_inputs() 

def edit_by_id():
    std_id = entry_id.get().strip()
    if not std_id:
        messagebox.showwarning("수정 오류", "수정할 학번을 입력하고 데이터를 채워주세요.")
        return
    validated_data = validate_inputs(mode="edit")
    if not validated_data: return
    std_id, name, semester, average = validated_data
    selected = tree.selection()
    found_item = selected[0] if selected else None
    if not found_item:
        for iid in tree.get_children():
            values = tree.item(iid, 'values')
            if values and values[0] == std_id and values[2] == semester:
                found_item = iid
                break
    if found_item:
        new_values = (std_id, name, semester, f"{average:.2f}")
        tree.item(found_item, values=new_values)
        update_data_list()
        clear_inputs()
        messagebox.showinfo("수정 완료", f"학번 {std_id}의 {semester} 성적이 수정되었습니다.")
    else:
        messagebox.showwarning("수정 오류", f"학번 {std_id}의 {semester} 성적을 찾을 수 없어 수정할 수 없습니다.")

def save_to_csv():
    if not tree.get_children():
         messagebox.showwarning("저장 오류", "저장할 데이터가 없습니다.")
         return
    file_path = filedialog.asksaveasfilename(
        defaultextension=".csv", filetypes=[("CSV 파일", "*.csv"), ("모든 파일", "*.*")], title="CSV 파일 저장"
    )
    if not file_path: return 
    try:
        with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(columns)
            for iid in tree.get_children():
                row = tree.item(iid, 'values')
                writer.writerow(row)
        messagebox.showinfo("저장 완료", f"데이터가 다음 위치에 저장되었습니다:\n{file_path}")
    except Exception as e:
        messagebox.showerror("저장 오류", f"파일 저장 중 오류가 발생했습니다: {e}")

def load_from_csv():
    file_path = filedialog.askopenfilename(
        defaultextension=".csv", filetypes=[("CSV 파일", "*.csv"), ("모든 파일", "*.*")], title="CSV 파일 불러오기"
    )
    if not file_path: return 
    try:
        with open(file_path, 'r', newline='', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            header = next(reader) 
            for iid in tree.get_children(): tree.delete(iid)
            valid_count = 0
            for row in reader:
                if len(row) == len(columns):
                    tree.insert('', tk.END, values=row)
                    valid_count += 1
        update_data_list()
        clear_inputs()
        messagebox.showinfo("불러오기 완료", f"CSV 파일에서 {valid_count}개의 데이터 항목을 성공적으로 불러왔습니다.")
    except FileNotFoundError:
        messagebox.showerror("불러오기 오류", "파일을 찾을 수 없습니다.")
    except Exception as e:
        messagebox.showerror("불러오기 오류", f"파일을 불러오는 중 오류가 발생했습니다: {e}")

def get_student_average_summary():
    summary = []
    grouped_data = {}

    for data in student_data:
        grouped_data.setdefault(data["id"], {"name": data["name"], "scores": []})
        grouped_data[data["id"]]["name"] = data["name"]
        grouped_data[data["id"]]["scores"].append(data["average"])

    for std_id, data in grouped_data.items():
        scores = data["scores"]
        total_average = sum(scores) / len(scores) if scores else 0
        summary.append({
            "id": std_id,
            "name": data["name"],
            "total_average": total_average,
            "rank": "",
        })

    ranked_summary = sorted(summary, key=lambda x: x["total_average"], reverse=True)
    for index, item in enumerate(ranked_summary):
        if index > 0 and ranked_summary[index - 1]["total_average"] == item["total_average"]:
            item["rank"] = ranked_summary[index - 1]["rank"]
        else:
            item["rank"] = index + 1

    return summary

def create_html_table(data_list, title, sort_key_name=None):
    summary_data = get_student_average_summary()
    if sort_key_name == "name":
        sorted_data = sorted(summary_data, key=lambda x: x["name"])
    elif sort_key_name == "average":
        sorted_data = sorted(summary_data, key=lambda x: x["total_average"], reverse=True)
    else:
        sorted_data = summary_data
        
    html = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <title>{title}</title>
        <style>
            body {{ font-family: '{UI_FONT}', 'Arial', sans-serif; padding: 30px; background-color: #FAFAFA; }}
            h2 {{ text-align: center; color: #1C1C1E; font-weight: 300; border-bottom: 1px solid #DDDDDD; padding-bottom: 10px; margin-bottom: 40px; }}
            table {{ width: 95%; margin: 20px auto; border-collapse: collapse; background-color: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
            th, td {{ border: none; padding: 15px; text-align: right; }}
            th {{ background-color: #F5F5F7; color: #1C1C1E; font-weight: 400; text-align: center; border-bottom: 1px solid #DDDDDD; }}
            tr:nth-child(even) {{ background-color: #F9F9F9; }}
            .center {{ text-align: center; }}
            .score {{ font-weight: 600; color: #E74C3C; }}
        </style>
    </head>
    <body>
        <h2>{title}</h2>
        <table>
            <thead>
                <tr>
                    <th class="center">학번</th>
                    <th class="center">이름</th>
                    <th class="center">등수</th>
                    <th class="center">전학기 평균 성적</th>
                </tr>
            </thead>
            <tbody>
    """
    for item in sorted_data:
        html += f"""
                <tr>
                    <td class="center">{item['id']}</td>
                    <td class="center">{item['name']}</td>
                    <td>{item['rank']}</td>
                    <td class="score">{item['total_average']:.2f}</td>
                </tr>
        """
    html += """
            </tbody>
        </table>
        <p style="text-align: right; margin-top: 40px; font-size: 0.9em; color: #999999;">보고서 생성 시간: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
    </body>
    </html>
    """
    return html

def create_single_report_html(data, title):
    html = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <title>{title}</title>
        <style>
            body {{ font-family: '{UI_FONT}', 'Arial', sans-serif; padding: 50px; line-height: 1.6; background-color: #FAFAFA; }}
            h2 {{ text-align: center; color: #1C1C1E; font-weight: 400; border-bottom: 1px solid #DDDDDD; padding-bottom: 15px; margin-bottom: 50px; }}
            .info-box {{ border: 1px solid #DDDDDD; padding: 30px; margin-top: 20px; background-color: white; border-radius: 12px; box-shadow: 0 4px 8px rgba(0,0,0,0.05); width: 60%; margin: 20px auto; }}
            .info-box p {{ margin: 12px 0; font-size: 1.1em; color: #333333; }}
            .score-detail {{ margin-top: 50px; border-collapse: collapse; width: 60%; margin-left: auto; margin-right: auto; }}
            .score-detail th, .score-detail td {{ padding: 18px; border: 1px solid #EEEEEE; text-align: center; }}
            .score-detail th {{ background-color: #E5E5E5; color: #1C1C1E; font-weight: 400; }}
            .highlight {{ font-weight: 600; color: #E74C3C; font-size: 1.2em; }}
        </style>
    </head>
    <body>
        <h2>{title}</h2>
        <div class="info-box">
            <p><strong>ID / 학번:</strong> {data['id']}</p>
            <p><strong>이름:</strong> {data['name']}</p>
            <p><strong>학기:</strong> {data['semester']}</p>
        </div>
        <table class="score-detail">
            <tr>
                <th>구분</th>
                <th>평균성적</th>
            </tr>
            <tr>
                <td>성적</td>
                <td class="highlight">{data['average']:.2f}</td>
            </tr>
        </table>
        <p style="text-align: right; margin-top: 50px; font-size: 0.9em; color: #999999;">보고서 생성 시간: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
    </body>
    </html>
    """
    return html

def output_to_web(data_type, sort_key=None):
    if not student_data:
        messagebox.showwarning("출력 오류", "등록된 학생 데이터가 없습니다.")
        return
        
    html_content = ""
    filename = ""

    if data_type == "single":
        search_id = entry_id.get().strip()
        if not search_id:
            messagebox.showwarning("입력 오류", "개인 성적표를 출력하려면 학번을 입력하고 조회해야 합니다.")
            return

        target_student = next((d for d in student_data if d['id'] == search_id), None)
        if not target_student:
             messagebox.showwarning("조회 오류", f"학번 {search_id}의 학생을 찾을 수 없습니다.")
             return
             
        title = f"{target_student['name']} 학생의 개인 성적 보고서"
        html_content = create_single_report_html(target_student, title)
        filename = f"성적부_{target_student['id']}_개인.html"

    elif data_type == "all":
        if sort_key == 'name':
            title = "전체 성적 보고서 (이름순 정렬)"
        elif sort_key == 'average':
            title = "전체 성적 보고서 (성적순 정렬)"
        else:
            title = "전체 성적 보고서"

        html_content = create_html_table(student_data, title, sort_key_name=sort_key)
        filename = f"성적부_전체_{sort_key}_{datetime.now().strftime('%Y%m%d')}.html"

    if html_content:
        file_path = os.path.join(OUTPUT_DIR, filename)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            webbrowser.open(f'file:///{os.path.abspath(file_path)}')
            messagebox.showinfo("보고서 출력 완료", f"웹 브라우저로 보고서를 출력했습니다.\n파일 위치: {file_path}")
        except Exception as e:
            messagebox.showerror("출력 오류", f"파일 저장 또는 웹 브라우저 실행 중 오류가 발생했습니다: {e}")

# ------------------- 그래프 생성 기능 (수정됨) -------------------

def show_average_graph_popup():
    if not student_data:
        messagebox.showwarning("그래프 오류", "표시할 학생 데이터가 없습니다.")
        return

    names = [data['name'] for data in student_data]
    averages = [data['average'] for data in student_data]

    graph_window = tk.Toplevel(root)
    graph_window.title("학생별 평균 점수 그래프")
    graph_window.geometry("900x650")
    graph_window.configure(bg='white')

    # [수정] 스타일 설정 후 폰트 재설정
    try:
        plt.style.use('seaborn-v0_8-whitegrid')
    except:
        pass
    
    # ★★★ 중요: 스타일 적용 후 한글 폰트를 다시 설정해야 함 ★★★
    set_korean_font() 

    fig, ax = plt.subplots(figsize=(9, 6), dpi=100)
    fig.patch.set_facecolor('white')

    bars = ax.bar(names, averages, color=COLOR_ACCENT, width=0.6, edgecolor='none')

    ax.set_title('학생별 평균 점수 현황', fontsize=16, pad=20, fontweight='bold', color=COLOR_PRIMARY)
    ax.set_xlabel('이름', fontsize=12, labelpad=10, color=COLOR_PRIMARY)
    ax.set_ylabel('평균 점수', fontsize=12, labelpad=10, color=COLOR_PRIMARY)
    
    plt.xticks(rotation=45, ha='right', fontsize=10)
    plt.yticks(fontsize=10)
    ax.set_ylim(0, 105)

    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'{height:.1f}',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3), 
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=10, fontweight='bold', color=COLOR_PRIMARY)

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(False)
    ax.spines['bottom'].set_color('#DDDDDD')
    ax.grid(axis='y', linestyle='--', alpha=0.7, color='#DDDDDD')
    ax.grid(axis='x', visible=False)

    plt.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=graph_window)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.pack(fill="both", expand=True, padx=20, pady=20)
    canvas.draw()

def get_grade(average):
    if average >= 4.0:
        return "A"
    if average >= 3.0:
        return "B"
    if average >= 2.0:
        return "C"
    return "D"

def show_data_analysis_popup():
    update_data_list()
    if not student_data:
        messagebox.showwarning("분석 오류", "분석할 학생 데이터가 없습니다.")
        return

    total_students = len(student_data)
    score_average = sum(data['average'] for data in student_data) / total_students

    highest_student = max(student_data, key=lambda data: data['average'])
    lowest_student = min(student_data, key=lambda data: data['average'])

    grade_count = {"A": 0, "B": 0, "C": 0, "D": 0}
    for data in student_data:
        grade_count[get_grade(data['average'])] += 1

    analysis_text = (
        f"전체 학생 수: {total_students}명\n\n"
        f"[평균 분석]\n"
        f"학기별 평균성적 평균: {score_average:.2f} / 4.5\n\n"
        f"[최고점 / 최저점]\n"
        f"최고점: {highest_student['name']} ({highest_student['average']:.2f})\n"
        f"최저점: {lowest_student['name']} ({lowest_student['average']:.2f})\n\n"
        f"[등급별 인원]\n"
        f"A등급(4.0 이상): {grade_count['A']}명\n"
        f"B등급(3.0 이상): {grade_count['B']}명\n"
        f"C등급(2.0 이상): {grade_count['C']}명\n"
        f"D등급(2.0 미만): {grade_count['D']}명"
    )

    analysis_window = tk.Toplevel(root)
    analysis_window.title("성적 데이터 분석")
    analysis_window.geometry("420x430")
    analysis_window.configure(bg="white")

    tk.Label(
        analysis_window,
        text="성적 데이터 분석 결과",
        font=(UI_FONT, 16, "bold"),
        bg="white",
        fg=COLOR_PRIMARY
    ).pack(pady=(25, 15))

    tk.Label(
        analysis_window,
        text=analysis_text,
        font=(UI_FONT, 11),
        bg="white",
        fg=COLOR_PRIMARY,
        justify="left",
        anchor="w"
    ).pack(fill="both", expand=True, padx=35, pady=(0, 25))

def load_semester_csv():
    file_path = filedialog.askopenfilename(
        defaultextension=".csv",
        filetypes=[("CSV 파일", "*.csv"), ("모든 파일", "*.*")],
        title="6학기 성적 CSV 불러오기"
    )
    if not file_path:
        return

    try:
        with open(file_path, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            required_columns = {"학번", "이름", "학기", "평균성적"}
            if not required_columns.issubset(set(reader.fieldnames or [])):
                messagebox.showwarning("불러오기 오류", "CSV 파일에는 학번, 이름, 학기, 평균성적 컬럼이 있어야 합니다.")
                return

            semester_records.clear()
            for iid in tree.get_children():
                tree.delete(iid)

            row_count = 0
            for row in reader:
                std_id = row["학번"].strip()
                name = row["이름"].strip()
                semester = row["학기"].strip()

                try:
                    average = float(row["평균성적"])
                except ValueError:
                    continue

                if semester not in SEMESTERS:
                    continue

                if std_id not in semester_records:
                    semester_records[std_id] = {"name": name, "grades": {}}
                semester_records[std_id]["grades"][semester] = average
                tree.insert("", tk.END, values=(std_id, name, semester, f"{average:.2f}"))
                row_count += 1

        update_data_list()
        messagebox.showinfo("불러오기 완료", f"{len(semester_records)}명의 6학기 성적 데이터({row_count}행)를 불러왔습니다.")
    except Exception as e:
        messagebox.showerror("불러오기 오류", f"6학기 성적 CSV를 불러오는 중 오류가 발생했습니다: {e}")

def get_selected_student_id():
    selected = tree.selection()
    if selected:
        values = tree.item(selected[0], "values")
        if values:
            return values[0]
    return entry_id.get().strip()

def get_semester_overall_averages():
    semester_scores = {semester: [] for semester in SEMESTERS}
    for record in semester_records.values():
        for semester, average in record["grades"].items():
            if semester in semester_scores:
                semester_scores[semester].append(average)

    return {
        semester: sum(scores) / len(scores) if scores else 0
        for semester, scores in semester_scores.items()
    }

def get_total_overall_average():
    student_averages = []
    for record in semester_records.values():
        scores = [record["grades"][semester] for semester in SEMESTERS if semester in record["grades"]]
        if scores:
            student_averages.append(sum(scores) / len(scores))

    if not student_averages:
        return 0
    return sum(student_averages) / len(student_averages)

def get_current_semester_record():
    if not semester_records:
        messagebox.showwarning("6학기 성적 오류", "먼저 6학기 성적 CSV를 불러와주세요.")
        return None, None

    std_id = get_selected_student_id()
    if not std_id:
        messagebox.showwarning("조회 오류", "학번을 입력하거나 학생 기록에서 학생을 선택해주세요.")
        return None, None

    record = semester_records.get(std_id)
    if not record:
        messagebox.showwarning("조회 오류", f"학번 {std_id}의 6학기 성적 데이터를 찾을 수 없습니다.")
        return None, None

    return std_id, record

def show_personal_semester_graph():
    std_id, record = get_current_semester_record()
    if not record:
        return

    grades = record["grades"]
    averages = [grades.get(semester) for semester in SEMESTERS]
    if not any(average is not None for average in averages):
        messagebox.showwarning("그래프 오류", "그래프로 표시할 성적 데이터가 없습니다.")
        return

    try:
        plt.style.use('seaborn-v0_8-whitegrid')
    except:
        pass
    set_korean_font()

    graph_window = tk.Toplevel(root)
    graph_window.title(f"{record['name']} 학생 전학기 성적 그래프")
    graph_window.geometry("900x620")
    graph_window.configure(bg="#FAFAFA")

    fig, ax = plt.subplots(figsize=(9, 5.8), dpi=100)
    fig.patch.set_facecolor("#FAFAFA")
    ax.set_facecolor("#FFFFFF")

    x_labels = list(SEMESTERS)
    y_values = [average if average is not None else float("nan") for average in averages]
    overall_averages = get_semester_overall_averages()
    overall_values = [overall_averages[semester] for semester in SEMESTERS]

    bar_colors = []
    for average, overall in zip(averages, overall_values):
        if average is not None and average >= overall:
            bar_colors.append("#2F80ED")
        else:
            bar_colors.append("#8FB8E8")

    bars = ax.bar(x_labels, y_values, color=bar_colors, width=0.58, label="개인 평균", edgecolor="#1B5FB8", linewidth=0.8)
    ax.plot(
        x_labels,
        overall_values,
        marker="o",
        markersize=7,
        linewidth=2.4,
        linestyle="--",
        color="#F2994A",
        markerfacecolor="white",
        markeredgewidth=2,
        label="학기 평균"
    )

    for bar, average in zip(bars, averages):
        if average is not None:
            ax.annotate(f"{average:.2f}",
                        xy=(bar.get_x() + bar.get_width() / 2, average),
                        xytext=(0, 8),
                        textcoords="offset points",
                        ha="center",
                        fontsize=9,
                        fontweight="bold",
                        color="#1C1C1E",
                        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#D6E4F5", linewidth=0.8))

    ax.set_title(f"{record['name']} ({std_id}) 전학기 성적", fontsize=17, pad=22, fontweight="bold", color=COLOR_PRIMARY)
    ax.set_xlabel("학기", fontsize=11, labelpad=12, color="#555555")
    ax.set_ylabel("평균 성적", fontsize=11, labelpad=10, color="#555555")
    ax.set_ylim(0, 4.5)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#DDDDDD")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#D9DEE7")
    ax.spines["bottom"].set_color("#D9DEE7")
    ax.grid(axis="y", linestyle="-", linewidth=0.8, alpha=0.28, color="#7A869A")
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", labelrotation=28, labelsize=10, colors="#444444")
    ax.tick_params(axis="y", labelsize=10, colors="#444444")
    plt.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=graph_window)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.pack(fill="both", expand=True, padx=20, pady=20)
    canvas.draw()

def show_score_distribution_graph():
    update_data_list()
    summary_data = get_student_average_summary()
    if not summary_data:
        messagebox.showwarning("그래프 오류", "그래프로 표시할 성적 데이터가 없습니다.")
        return

    ranges = {}
    for index in range(45):
        start = index / 10
        end = start + 0.09
        ranges[f"{start:.1f}-{end:.2f}"] = 0
    ranges["4.5"] = 0

    for data in summary_data:
        average = data["total_average"]
        if average >= 4.5:
            ranges["4.5"] += 1
        else:
            bucket_start = int(average * 10) / 10
            bucket_end = bucket_start + 0.09
            ranges[f"{bucket_start:.1f}-{bucket_end:.2f}"] += 1

    try:
        plt.style.use('seaborn-v0_8-whitegrid')
    except:
        pass
    set_korean_font()

    graph_window = tk.Toplevel(root)
    graph_window.title("성적 구간별 학생 수 분포")
    graph_window.geometry("1250x650")
    graph_window.configure(bg="#FAFAFA")

    fig, ax = plt.subplots(figsize=(12.5, 6), dpi=100)
    fig.patch.set_facecolor("#FAFAFA")
    ax.set_facecolor("#FFFFFF")

    all_labels = list(ranges.keys())
    all_counts = list(ranges.values())
    non_empty_indexes = [index for index, count in enumerate(all_counts) if count > 0]
    if non_empty_indexes:
        first_index = non_empty_indexes[0]
        last_index = non_empty_indexes[-1]
        labels = all_labels[first_index:last_index + 1]
        counts = all_counts[first_index:last_index + 1]
    else:
        labels = all_labels
        counts = all_counts

    max_count = max(counts) if counts else 0
    bar_colors = []
    for count in counts:
        if count == max_count and count > 0:
            bar_colors.append("#2F80ED")
        elif count > 0:
            bar_colors.append("#76A9E6")
        else:
            bar_colors.append("#E3EAF3")

    bars = ax.bar(labels, counts, color=bar_colors, width=0.7, edgecolor="white", linewidth=0.9)

    ax.set_title("성적 구간별 학생 수 분포", fontsize=17, pad=22, fontweight="bold", color=COLOR_PRIMARY)
    ax.set_xlabel("전학기 평균 성적 구간", fontsize=11, labelpad=12, color="#555555")
    ax.set_ylabel("학생 수", fontsize=11, labelpad=10, color="#555555")
    ax.set_ylim(0, max(counts) + 2 if counts else 5)

    for bar in bars:
        height = bar.get_height()
        if height > 0:
            ax.annotate(f"{int(height)}",
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 5),
                        textcoords="offset points",
                        ha="center",
                        va="bottom",
                        fontsize=9,
                        fontweight="bold",
                        color="#1C1C1E")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#D9DEE7")
    ax.spines["bottom"].set_color("#D9DEE7")
    ax.grid(axis="y", linestyle="-", linewidth=0.8, alpha=0.28, color="#7A869A")
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", labelrotation=60, labelsize=8, colors="#444444")
    ax.tick_params(axis="y", labelsize=10, colors="#444444")
    plt.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=graph_window)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.pack(fill="both", expand=True, padx=20, pady=20)
    canvas.draw()

def create_semester_report_html(std_id, record):
    grades = record["grades"]
    scores = [grades[semester] for semester in SEMESTERS if semester in grades]
    personal_average = sum(scores) / len(scores) if scores else 0

    rows_html = ""
    for semester in SEMESTERS:
        personal_score = grades.get(semester)
        if personal_score is None:
            personal_text = "미입력"
        else:
            personal_text = f"{personal_score:.2f}"

        rows_html += f"""
            <tr>
                <td>{semester}</td>
                <td>{personal_text}</td>
            </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <title>{record['name']} 전학기 성적표</title>
        <style>
            body {{ font-family: '{UI_FONT}', Arial, sans-serif; padding: 36px; background: #FAFAFA; color: #1C1C1E; }}
            h2 {{ text-align: center; margin-bottom: 28px; }}
            .summary {{ width: 760px; margin: 0 auto 24px; padding: 20px; background: white; border: 1px solid #DDDDDD; border-radius: 8px; }}
            table {{ width: 760px; margin: 0 auto; border-collapse: collapse; background: white; }}
            th, td {{ padding: 14px; border-bottom: 1px solid #EEEEEE; text-align: center; }}
            th {{ background: #F5F5F7; }}
            .highlight {{ color: #007AFF; font-weight: 700; }}
        </style>
    </head>
    <body>
        <h2>{record['name']} ({std_id}) 전학기 성적표</h2>
        <div class="summary">
            <p>개인 6학기 평균: <span class="highlight">{personal_average:.2f} / 4.5</span></p>
        </div>
        <table>
            <thead>
                <tr>
                    <th>학기</th>
                    <th>개인 평균</th>
                </tr>
            </thead>
            <tbody>{rows_html}</tbody>
        </table>
        <p style="width:760px; margin:24px auto; text-align:right; color:#888;">생성 시간: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
    </body>
    </html>
    """

def output_personal_semester_report():
    std_id, record = get_current_semester_record()
    if not record:
        return

    html_content = create_semester_report_html(std_id, record)
    file_name = f"전학기성적표_{std_id}_{datetime.now().strftime('%Y%m%d')}.html"
    file_path = os.path.join(OUTPUT_DIR, file_name)

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        webbrowser.open(f"file:///{os.path.abspath(file_path)}")
        messagebox.showinfo("웹 출력 완료", f"개인별 전학기 성적표를 웹으로 출력했습니다.\n파일 위치: {file_path}")
    except Exception as e:
        messagebox.showerror("출력 오류", f"전학기 성적표 출력 중 오류가 발생했습니다: {e}")

# ------------------- UI 구성 -------------------

# Main Frame 
main_frame = ttk.Frame(root, padding="20 20 20 20")
main_frame.pack(fill="both", expand=True)

# Top Header
tk.Label(main_frame, text="성적부: 학사 데이터 플랫폼", font=HEADER_FONT, fg=COLOR_PRIMARY, bg=COLOR_BACKGROUND).grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky='ew')
ttk.Separator(main_frame, orient='horizontal').grid(row=1, column=0, columnspan=2, sticky='ew', pady=(0, 20))

# Left Pane (Input & Actions)
left_pane = ttk.Frame(main_frame, width=350, style='TFrame')
left_pane.grid(row=2, column=0, padx=(0, 20), sticky='ns')
left_pane.grid_propagate(False)

# 1. Data Entry Section
input_label_frame = ttk.LabelFrame(left_pane, text=" 데이터 입력 ", padding="15", style='TLabelframe')
input_label_frame.pack(fill='x', pady=(0, 20))

ttk.Label(input_label_frame, text="학번").grid(row=0, column=0, padx=5, pady=8, sticky='w')
entry_id = ttk.Entry(input_label_frame, width=20)
entry_id.grid(row=0, column=1, padx=5, pady=8, sticky='ew')

ttk.Label(input_label_frame, text="이름").grid(row=1, column=0, padx=5, pady=8, sticky='w')
entry_name = ttk.Entry(input_label_frame, width=20)
entry_name.grid(row=1, column=1, padx=5, pady=8, sticky='ew')

ttk.Label(input_label_frame, text="학기").grid(row=2, column=0, padx=5, pady=8, sticky='w')
semester_combo = ttk.Combobox(input_label_frame, values=SEMESTERS, state="readonly", width=18)
semester_combo.grid(row=2, column=1, padx=5, pady=8, sticky='ew')

ttk.Label(input_label_frame, text="평균성적", foreground="#E74C3C").grid(row=3, column=0, padx=5, pady=8, sticky='w')
entry_semester_average = ttk.Entry(input_label_frame, width=10)
entry_semester_average.grid(row=3, column=1, padx=5, pady=8, sticky='ew')
semester_combo.set(SEMESTERS[0])

input_label_frame.grid_columnconfigure(1, weight=1)

# 2. Action Buttons Section
action_label_frame = ttk.LabelFrame(left_pane, text=" 기능 ", padding="15", style='TLabelframe')
action_label_frame.pack(fill='x', pady=(0, 20))

ttk.Button(action_label_frame, text="초기화", command=clear_inputs, style="TButton").pack(fill='x', pady=5)
ttk.Button(action_label_frame, text="학기 성적 등록", command=register, style="Accent.TButton").pack(fill='x', pady=5)
ttk.Button(action_label_frame, text="학번 조회", command=search_by_id, style="TButton").pack(fill='x', pady=5)
ttk.Button(action_label_frame, text="학기 성적 수정", command=edit_by_id, style="TButton").pack(fill='x', pady=5)


# 3. Data Management Section
data_manage_label_frame = ttk.LabelFrame(left_pane, text=" 데이터 관리 ", padding="15", style='TLabelframe')
data_manage_label_frame.pack(fill='x', pady=(0, 20))

ttk.Button(data_manage_label_frame, text="CSV 내보내기", command=save_to_csv, style="TButton").pack(fill='x', pady=5)
ttk.Button(data_manage_label_frame, text="CSV 가져오기", command=load_from_csv, style="TButton").pack(fill='x', pady=5)


# Right Pane (Treeview & Reports)
right_pane = ttk.Frame(main_frame, style='TFrame')
right_pane.grid(row=2, column=1, sticky='nsew')
main_frame.grid_columnconfigure(1, weight=1)

# 4. Treeview (Main Data View)
tree_label_frame = ttk.LabelFrame(right_pane, text=" 학기별 성적 기록 ", padding="15", style='TLabelframe')
tree_label_frame.pack(fill="both", expand=True, pady=(0, 20))

tree = ttk.Treeview(tree_label_frame, columns=columns, show="headings")

for col in columns:
    width = 130 if col == "학기" else 100
    anchor = "center"
    tree.heading(col, text=col)
    tree.column(col, width=width, anchor=anchor)

scrollbar = ttk.Scrollbar(tree_label_frame, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")
tree.pack(side="left", fill="both", expand=True)

# 5. Report & Visualization Section
report_label_frame = ttk.LabelFrame(right_pane, text=" 전체 성적표 ", padding="15", style='TLabelframe')
report_label_frame.pack(fill='x')

ttk.Button(report_label_frame, text="전체 성적표(이름순)", command=lambda: output_to_web("all", "name"),
          style="TButton").pack(side="left", padx=5, pady=5, expand=True, fill='x')
ttk.Button(report_label_frame, text="전체 성적표(전학기 평균순)", command=lambda: output_to_web("all", "average"),
          style="TButton").pack(side="left", padx=5, pady=5, expand=True, fill='x')
ttk.Button(report_label_frame, text="성적 분포 그래프", command=show_score_distribution_graph,
          style="TButton").pack(side="left", padx=5, pady=5, expand=True, fill='x')

semester_report_frame = ttk.LabelFrame(right_pane, text=" 개인별 전학기 성적 분석 ", padding="15", style='TLabelframe')
semester_report_frame.pack(fill='x', pady=(10, 0))

ttk.Button(semester_report_frame, text="전학기 그래프", command=show_personal_semester_graph,
          style="TButton").pack(side="left", padx=5, pady=5, expand=True, fill='x')
ttk.Button(semester_report_frame, text="전학기 성적표(웹)", command=output_personal_semester_report,
          style="Accent.TButton").pack(side="left", padx=5, pady=5, expand=True, fill='x')

# 6. Status Bar
status_frame = ttk.Frame(root)
status_frame.pack(side="bottom", fill="x")

status_label = tk.Label(status_frame, text="", anchor="w", font=(UI_FONT, 9), bg="#E5E5E5", fg="#666666", padx=20, pady=5)
status_label.pack(fill="x", ipady=2)

def update_time():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status_label.config(text=f"상태: 온라인 | 최종 업데이트: {now}")
    root.after(1000, update_time)

update_time()

root.mainloop()
