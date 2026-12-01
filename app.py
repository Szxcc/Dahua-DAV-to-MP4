import sys
import os
import re
import json
import subprocess
import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QPushButton, QFileDialog, QVBoxLayout,
    QHBoxLayout, QComboBox, QLineEdit,
    QProgressBar, QMessageBox, QCheckBox,
    QFrame, QGridLayout, QSpinBox
)


def resolve_tool(name):
    """Find bundled FFmpeg tools in source and PyInstaller builds."""
    executable = f"{name}.exe" if os.name == "nt" else name
    roots = []

    # PyInstaller extraction directory (works for onedir and onefile).
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        roots.append(Path(bundle_dir))

    # Directory containing the executable or this Python file.
    if getattr(sys, "frozen", False):
        roots.append(Path(sys.executable).resolve().parent)
    roots.append(Path(__file__).resolve().parent)

    checked = set()
    for root in roots:
        for candidate in (root / "ffmpeg" / executable, root / executable):
            key = str(candidate).lower()
            if key not in checked:
                checked.add(key)
                if candidate.is_file():
                    return str(candidate)

    # Allow use of a system-installed FFmpeg as a fallback.
    system_tool = shutil.which(executable) or shutil.which(name)
    if system_tool:
        return system_tool

    raise FileNotFoundError(
        f"Could not find {executable}. Keep the ffmpeg folder "
        "beside the application and make sure it contains the FFmpeg tools."
    )



def probe_video(path):
    result = subprocess.run(
        [
            resolve_tool("ffprobe"), "-v", "error",
            "-show_entries",
            "format=duration,size:stream=codec_name,width,height,r_frame_rate",
            "-of", "json", path
        ],
        capture_output=True,
        text=True,
        timeout=30,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr or "Unable to analyze video.")

    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next(
        (s for s in streams if s.get("width") and s.get("height")),
        None
    )

    if not video:
        raise RuntimeError("No video stream found.")

    duration = float(data.get("format", {}).get("duration", 0))

    return {
        "duration": duration,
        "size": int(data.get("format", {}).get("size", 0)),
        "codec": video.get("codec_name", "Unknown"),
        "resolution": f'{video["width"]}x{video["height"]}',
        "fps": video.get("r_frame_rate", "Unknown")
    }


def time_to_seconds(value):
    parts = value.strip().split(":")

    if len(parts) != 3:
        raise ValueError("Time must use HH:MM:SS format.")

    h, m, s = map(float, parts)

    if h < 0 or not 0 <= m < 60 or not 0 <= s < 60:
        raise ValueError("Invalid time value.")

    return h * 3600 + m * 60 + s


class ConversionWorker(QThread):

    progress = Signal(int)
    completed = Signal(bool, str)
    status = Signal(str)

    def __init__(self, command, duration):
        super().__init__()

        self.command = command
        self.duration = duration
        self.process = None
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

        if self.process and self.process.poll() is None:
            self.process.terminate()

    def run(self):

        try:
            self.process = subprocess.Popen(
                self.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )

            error_lines = []

            for line in self.process.stdout:

                if self.cancelled:
                    break

                line = line.strip()

                if line.startswith("out_time="):
                    value = line.split("=", 1)[1]

                    try:
                        seconds = time_to_seconds(value)

                        if self.duration > 0:
                            percent = int(
                                seconds / self.duration * 100
                            )

                            self.progress.emit(
                                max(0, min(99, percent))
                            )
                    except ValueError:
                        pass

                elif line.startswith("progress="):
                    if line.endswith("end"):
                        self.progress.emit(100)

                elif line:
                    error_lines.append(line)
                    error_lines = error_lines[-15:]

            if self.cancelled:
                self.process.wait(timeout=5)
                self.completed.emit(False, "Conversion cancelled.")
                return

            code = self.process.wait()

            if code == 0:
                self.progress.emit(100)
                self.completed.emit(True, "Conversion completed successfully.")
            else:
                message = "\n".join(error_lines)
                self.completed.emit(
                    False,
                    message or "FFmpeg conversion failed."
                )

        except Exception as e:

            if self.process and self.process.poll() is None:
                self.process.kill()
                self.process.wait()

            self.completed.emit(False, str(e))

        finally:
            self.process = None


class DahuaApp(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Dahua DAV TO MP4")
        self.setMinimumSize(850, 650)
        self.resize(1050, 800)

        self.input_file = ""
        self.output_file = ""
        self.video_info = None
        self.worker = None

        self.setAcceptDrops(True)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #171a21;
                color: #e7eaf0;
                font-size: 13px;
            }

            QFrame#panel {
                background: #202630;
                border: 1px solid #303a49;
                border-radius: 10px;
            }

            QLabel#title {
                color: #55aaff;
                font-size: 25px;
                font-weight: bold;
            }

            QLabel#subtitle {
                color: #929eaf;
                font-size: 12px;
            }

            QPushButton {
                background: #287bd0;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #3994ee;
            }

            QPushButton:disabled {
                background: #414956;
                color: #999;
            }

            QPushButton#convert {
                background: #16834f;
                font-size: 15px;
                padding: 13px;
            }

            QPushButton#convert:hover {
                background: #20a566;
            }

            QPushButton#cancel {
                background: #a63e45;
            }

            QLineEdit, QComboBox, QSpinBox {
                background: #171d26;
                color: white;
                border: 1px solid #394658;
                border-radius: 5px;
                padding: 8px;
            }

            QProgressBar {
                background: #171d26;
                border: 1px solid #394658;
                border-radius: 5px;
                text-align: center;
                height: 20px;
            }

            QProgressBar::chunk {
                background: #2585dc;
                border-radius: 4px;
            }

            QCheckBox {
                spacing: 8px;
            }
        """)

        self.setup_ui()

    def setup_ui(self):

        root = QVBoxLayout()
        root.setSpacing(14)
        root.setContentsMargins(25, 20, 25, 20)

        title = QLabel("DAHUA DAV TO MP4")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Professional DAV Video Converter")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        developer = QLabel("Developed by NM.Alpha")
        developer.setAlignment(Qt.AlignCenter)
        developer.setStyleSheet(
            "color: #55aaff; font-size: 11px; font-weight: 600;"
        )

        root.addWidget(title)
        root.addWidget(subtitle)
        root.addWidget(developer)

        # FILE PANEL

        file_panel = QFrame()
        file_panel.setObjectName("panel")

        file_layout = QVBoxLayout(file_panel)

        self.file_label = QLabel("Drop DAV file here or browse")
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setMinimumHeight(55)

        self.info_label = QLabel("No video selected")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setStyleSheet("color:#9ba9bb;")

        browse = QPushButton("SELECT DAV FILE")
        browse.clicked.connect(self.select_file)

        file_layout.addWidget(self.file_label)
        file_layout.addWidget(self.info_label)
        file_layout.addWidget(browse)

        root.addWidget(file_panel)

        # CONVERSION PANEL

        conversion_panel = QFrame()
        conversion_panel.setObjectName("panel")

        conversion_layout = QVBoxLayout(conversion_panel)

        conversion_layout.addWidget(
            QLabel("CONVERSION MODE")
        )

        self.mode = QComboBox()

        self.mode.addItems([
            "Original Quality - No Video Re-encoding",
            "Mobile Compatible - H.264",
            "Fast Mobile - H.264 Ultrafast"
        ])

        conversion_layout.addWidget(self.mode)

        conversion_layout.addWidget(
            QLabel("CPU Threads (Mobile Modes)")
        )

        self.threads = QSpinBox()
        self.threads.setRange(1, 4)
        self.threads.setValue(2)

        conversion_layout.addWidget(self.threads)

        root.addWidget(conversion_panel)

        # TRIMMING PANEL

        trim_panel = QFrame()
        trim_panel.setObjectName("panel")

        trim_layout = QVBoxLayout(trim_panel)

        self.trim_check = QCheckBox("Enable Video Trimming")
        trim_layout.addWidget(self.trim_check)

        grid = QGridLayout()

        self.start_time = QLineEdit("00:00:00")
        self.end_time = QLineEdit("00:00:00")

        grid.addWidget(QLabel("Start Time"), 0, 0)
        grid.addWidget(QLabel("End Time"), 0, 1)

        grid.addWidget(self.start_time, 1, 0)
        grid.addWidget(self.end_time, 1, 1)

        trim_layout.addLayout(grid)

        root.addWidget(trim_panel)

        # OUTPUT PANEL

        output_panel = QFrame()
        output_panel.setObjectName("panel")

        output_layout = QVBoxLayout(output_panel)

        output_button = QPushButton("SELECT OUTPUT LOCATION")
        output_button.clicked.connect(self.select_output)

        self.output_label = QLabel("Output: Not selected")
        self.output_label.setWordWrap(True)

        output_layout.addWidget(output_button)
        output_layout.addWidget(self.output_label)

        root.addWidget(output_panel)

        # PROGRESS

        self.progress = QProgressBar()
        self.progress.setValue(0)

        self.status = QLabel("Ready")
        self.status.setAlignment(Qt.AlignCenter)

        root.addWidget(self.progress)
        root.addWidget(self.status)

        # ACTION BUTTONS

        actions = QHBoxLayout()

        self.convert_button = QPushButton("CONVERT TO MP4")
        self.convert_button.setObjectName("convert")
        self.convert_button.clicked.connect(self.convert)

        self.cancel_button = QPushButton("CANCEL")
        self.cancel_button.setObjectName("cancel")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_conversion)

        actions.addWidget(self.convert_button, 3)
        actions.addWidget(self.cancel_button, 1)

        root.addLayout(actions)

        footer = QLabel("DAHUA DAV TO MP4 | FFmpeg Engine")
        footer.setAlignment(Qt.AlignCenter)
        footer.setObjectName("subtitle")

        root.addWidget(footer)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

    # FILE SELECTION

    def select_file(self):

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select DAV File",
            "",
            "Dahua Video (*.dav);;All Files (*)"
        )

        if path:
            self.load_file(path)

    def load_file(self, path):

        if not os.path.isfile(path):
            return

        self.input_file = path
        self.output_file = str(
            Path(path).with_suffix(".mp4")
        )

        self.file_label.setText(Path(path).name)
        self.output_label.setText(self.output_file)
        self.info_label.setText("Analyzing video...")

        QApplication.processEvents()

        try:
            self.video_info = probe_video(path)

            size_mb = self.video_info["size"] / (1024 * 1024)
            duration = self.video_info["duration"]

            hours = int(duration // 3600)
            minutes = int((duration % 3600) // 60)
            seconds = int(duration % 60)

            self.info_label.setText(
                f'{self.video_info["resolution"]} | '
                f'{self.video_info["codec"]} | '
                f'{hours:02}:{minutes:02}:{seconds:02} | '
                f'{size_mb:.1f} MB'
            )

            self.end_time.setText(
                f"{hours:02}:{minutes:02}:{seconds:02}"
            )

        except Exception as e:
            self.video_info = None
            self.info_label.setText("Video analysis failed.")
            QMessageBox.critical(self, "Video Error", str(e))

    def select_output(self):

        if not self.input_file:
            QMessageBox.warning(
                self, "Warning", "Select a DAV file first."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save MP4",
            self.output_file,
            "MP4 Video (*.mp4)"
        )

        if path:

            if not path.lower().endswith(".mp4"):
                path += ".mp4"

            self.output_file = path
            self.output_label.setText(path)

    # CONVERSION

    def convert(self):

        if not self.input_file or not self.video_info:
            QMessageBox.warning(
                self, "Warning", "Select a valid DAV file."
            )
            return

        if not self.output_file:
            QMessageBox.warning(
                self, "Warning", "Select output location."
            )
            return

        if os.path.abspath(self.input_file) == os.path.abspath(self.output_file):
            QMessageBox.warning(
                self, "Error", "Input and output cannot be the same."
            )
            return

        if os.path.exists(self.output_file):

            answer = QMessageBox.question(
                self,
                "Overwrite File",
                "Output file already exists. Replace it?"
            )

            if answer != QMessageBox.Yes:
                return

        duration = self.video_info["duration"]

        start = 0
        end = duration

        if self.trim_check.isChecked():

            try:
                start = time_to_seconds(self.start_time.text())
                end = time_to_seconds(self.end_time.text())

                if end <= start or end > duration + 0.5:
                    raise ValueError(
                        "Invalid trimming range."
                    )

            except ValueError as e:
                QMessageBox.warning(
                    self, "Invalid Time", str(e)
                )
                return

        trim_duration = end - start

        mode = self.mode.currentIndex()
        threads = self.threads.value()

        command = [
            resolve_tool("ffmpeg"),
            "-hide_banner",
            "-loglevel", "error",
            "-nostats",
            "-y"
        ]

        # FAST STREAM COPY

        if mode == 0:

            if self.trim_check.isChecked():
                command += [
                    "-ss", str(start)
                ]

            command += [
                "-i", self.input_file
            ]

            if self.trim_check.isChecked():
                command += [
                    "-t", str(trim_duration)
                ]

            command += [
                "-map", "0:v:0",
                "-map", "0:a?",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "128k",
                "-avoid_negative_ts", "make_zero"
            ]

        # MOBILE H264

        else:

            command += [
                "-i", self.input_file
            ]

            if self.trim_check.isChecked():
                command += [
                    "-ss", str(start),
                    "-t", str(trim_duration)
                ]

            preset = (
                "ultrafast" if mode == 2
                else "veryfast"
            )

            command += [
                "-map", "0:v:0",
                "-map", "0:a?",
                "-c:v", "libx264",
                "-preset", preset,
                "-crf", "20",
                "-threads", str(threads),
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "128k",
                "-threads:a", "1"
            ]

        command += [
            "-movflags", "+faststart",
            "-progress", "pipe:1",
            "-stats_period", "0.5",
            self.output_file
        ]

        self.progress.setValue(0)
        self.status.setText("Starting conversion...")

        self.convert_button.setEnabled(False)
        self.cancel_button.setEnabled(True)

        self.worker = ConversionWorker(
            command,
            trim_duration
        )

        self.worker.progress.connect(
            self.progress.setValue
        )

        self.worker.completed.connect(
            self.conversion_finished
        )

        self.worker.start()

    def cancel_conversion(self):

        if self.worker and self.worker.isRunning():

            self.status.setText("Cancelling...")
            self.cancel_button.setEnabled(False)
            self.worker.cancel()

    def conversion_finished(self, success, message):

        self.convert_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

        if success:

            self.progress.setValue(100)
            self.status.setText("Conversion completed.")

            QMessageBox.information(
                self,
                "Success",
                f"MP4 created successfully:\n{self.output_file}"
            )

        elif "cancelled" in message.lower():

            self.status.setText("Conversion cancelled.")
            self.progress.setValue(0)

            QMessageBox.information(
                self, "Cancelled", message
            )

        else:

            self.status.setText("Conversion failed.")

            QMessageBox.critical(
                self, "Conversion Error", message
            )

        self.worker = None

    # DRAG AND DROP

    def dragEnterEvent(self, event: QDragEnterEvent):

        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):

        urls = event.mimeData().urls()

        if urls:
            path = urls[0].toLocalFile()

            if path.lower().endswith(".dav"):
                self.load_file(path)

    # SAFE EXIT

    def closeEvent(self, event):

        if self.worker and self.worker.isRunning():

            answer = QMessageBox.question(
                self,
                "Exit",
                "A conversion is running. Cancel and exit?"
            )

            if answer != QMessageBox.Yes:
                event.ignore()
                return

            self.worker.cancel()
            self.worker.wait(7000)

        event.accept()


if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setFont(QFont("DejaVu Sans", 10))

    window = DahuaApp()
    window.showMaximized()

    sys.exit(app.exec())