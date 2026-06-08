import sys
import json
import re
import os
from datetime import timedelta
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox
from PyQt5.QtCore import Qt

# --- دوال التحويل الأساسية ---

def format_time(microseconds):
    milliseconds = microseconds // 1000
    td = timedelta(milliseconds=milliseconds)
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    ms = milliseconds % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}"

def clean_text(text):
    text = re.sub(r'<[^>]+>', '', text).strip()
    
    # التعديل الجديد: دعم التنسيق الحديث لـ CapCut الذي يبدأ بـ { أو [
    if (text.startswith('{') or text.startswith('[')) and '"text"' in text:
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                text = parsed.get('text', '')
            elif isinstance(parsed, list):
                text = ''.join([item.get('text', '') for item in parsed])
        except:
            pass
            
    return text.strip()

def capcut_to_srt(json_path):
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        return False, "تعذر قراءة ملف الـ JSON."

    texts = {}
    if 'materials' in data and 'texts' in data['materials']:
        for item in data['materials']['texts']:
            content = item.get('content', '') or item.get('text', '')
            texts[item['id']] = clean_text(content)

    subtitles = []
    if 'tracks' in data:
        for track in data['tracks']:
            for segment in track.get('segments', []):
                material_id = segment.get('material_id')
                if material_id in texts:
                    timerange = segment.get('target_timerange')
                    if timerange:
                        start_time = timerange.get('start', 0)
                        duration = timerange.get('duration', 0)
                        end_time = start_time + duration
                        
                        subtitles.append({
                            'start': start_time,
                            'end': end_time,
                            'text': texts[material_id]
                        })

    if not subtitles:
        return False, "لم يتم العثور على ترجمات في الملف."

    subtitles.sort(key=lambda x: x['start'])

    output_path = os.path.splitext(json_path)[0] + ".srt"
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, sub in enumerate(subtitles, 1):
                start = format_time(sub['start'])
                end = format_time(sub['end'])
                f.write(f"{i}\n{start} --> {end}\n{sub['text']}\n\n")
        return True, output_path
    except Exception as e:
        return False, str(e)


# --- واجهة المستخدم (GUI) ---

class DragDropWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("محول ترجمة CapCut")
        self.resize(450, 250)
        self.setAcceptDrops(True)

        self.setStyleSheet("background-color: #1e1e1e;")
        
        self.label = QLabel("اسحب ملف\ndraft_content.json\nوأفلته هنا", self)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("""
            QLabel {
                font-size: 22px;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                color: #cccccc;
                background-color: #252526;
                border: 3px dashed #555555;
                border-radius: 10px;
                margin: 20px;
            }
        """)
        self.setCentralWidget(self.label)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self.label.setStyleSheet("""
                QLabel {
                    font-size: 22px;
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    color: #ffffff;
                    background-color: #2d2d30;
                    border: 3px dashed #007acc;
                    border-radius: 10px;
                    margin: 20px;
                }
            """)
            event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.label.setStyleSheet("""
            QLabel {
                font-size: 22px;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                color: #cccccc;
                background-color: #252526;
                border: 3px dashed #555555;
                border-radius: 10px;
                margin: 20px;
            }
        """)

    def dropEvent(self, event):
        self.label.setStyleSheet("""
            QLabel {
                font-size: 22px;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                color: #cccccc;
                background-color: #252526;
                border: 3px dashed #555555;
                border-radius: 10px;
                margin: 20px;
            }
        """)
        
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        for file_path in files:
            if file_path.lower().endswith('.json'):
                success, result = capcut_to_srt(file_path)
                if success:
                    QMessageBox.information(self, "تم بنجاح", f"تم إنشاء ملف الترجمة (SRT) بنجاح في نفس المجلد:\n\n{result}")
                else:
                    QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء التحويل:\n{result}")
            else:
                QMessageBox.warning(self, "صيغة غير مدعومة", "الرجاء إسقاط ملف بصيغة JSON فقط.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DragDropWindow()
    window.show()
    sys.exit(app.exec_())