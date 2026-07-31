import os
import cv2
import glob
import numpy as np
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QSlider, QFileDialog, 
                             QProgressBar, QGraphicsView, QGraphicsScene, 
                             QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsPathItem, 
                             QMessageBox, QGroupBox, QListWidget, QListWidgetItem, 
                             QAbstractItemView, QScrollArea, QComboBox, QCheckBox, QColorDialog)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QUrl, QRectF, QPointF
from PySide6.QtGui import QImage, QPixmap, QPainter, QColor, QWheelEvent, QIcon, QPen, QPainterPath
from loguru import logger

from config.settings import EnhanceSettings
from core.enhancer import BoardEnhancer
from core.processor import BatchProcessor

LIGHT_MODERN_STYLE = """
QMainWindow {
    background-color: #f3f4f6;
    color: #1f2937;
}
QWidget {
    font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    color: #1f2937;
}
QGroupBox {
    background-color: #ffffff;
    border: 1px solid #d1d5db;
    border-radius: 8px;
    margin-top: 15px;
    padding-top: 15px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    left: 10px;
    color: #005a9e;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #9ca3af;
    border-radius: 6px;
    padding: 6px 12px;
    color: #111827;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #e5e7eb;
    border: 1px solid #6b7280;
}
QPushButton:pressed {
    background-color: #d1d5db;
}
QPushButton:disabled {
    background-color: #f3f4f6;
    color: #9ca3af;
    border: 1px solid #e5e7eb;
}
QPushButton#PrimaryButton {
    background-color: #0078d4;
    color: #000000;
    font-size: 14px;
    font-weight: bold;
    border: 2px solid #005a9e;
    padding: 10px;
}
QPushButton#PrimaryButton:hover {
    background-color: #106ebe;
}
QPushButton#PrimaryButton:pressed {
    background-color: #005a9e;
}
QPushButton#PrimaryButton:disabled {
    background-color: #e5e7eb;
    color: #6b7280;
    border: 2px solid #d1d5db;
}
QPushButton:checked {
    background-color: #0078d4;
    color: #ffffff;
    border: 1px solid #005a9e;
}
QSlider::groove:horizontal {
    border: none;
    height: 6px;
    background: #d1d5db;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: #0078d4;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #ffffff;
    border: 2px solid #0078d4;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 8px;
}
QSlider::handle:horizontal:hover {
    background: #e1f0fa;
}
QProgressBar {
    border: 1px solid #d1d5db;
    border-radius: 4px;
    text-align: center;
    background-color: #ffffff;
    color: #1f2937;
    font-weight: bold;
}
QProgressBar::chunk {
    background-color: #0078d4;
    border-radius: 3px;
}
QComboBox {
    border: 2px solid #6b7280;
    border-radius: 6px;
    padding: 6px 12px;
    background-color: #ffffff;
    color: #111827;
    font-weight: bold;
}
QComboBox:hover {
    border: 2px solid #0078d4;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left-width: 0px;
}
QListWidget {
    background-color: #ffffff;
    border: 1px solid #d1d5db;
    border-radius: 8px;
    outline: none;
}
QListWidget::item {
    padding: 10px;
    border-bottom: 1px solid #f3f4f6;
    color: #1f2937;
}
QListWidget::item:selected {
    background-color: #e1f0fa;
    color: #0078d4;
    font-weight: bold;
    border-left: 4px solid #0078d4;
}
QListWidget::item:hover {
    background-color: #f9fafb;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollArea > QWidget > QWidget {
    background-color: transparent;
}
QCheckBox {
    font-weight: bold;
    color: #1f2937;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #6b7280;
    border-radius: 4px;
    background-color: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #0078d4;
    border: 2px solid #005a9e;
}
"""

class ProcessingThread(QThread):
    progress_update = Signal(int, int)
    process_finished = Signal()

    def __init__(self, input_dir, output_dir, settings, file_transforms):
        super().__init__()
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.settings = settings
        self.file_transforms = file_transforms
        self.processor = BatchProcessor()

    def run(self):
        self.processor.process_batch(
            self.input_dir, 
            self.output_dir, 
            self.settings, 
            progress_callback=self._on_progress,
            file_transforms=self.file_transforms
        )
        self.process_finished.emit()
        
    def _on_progress(self, current, total):
        self.progress_update.emit(current, total)

class ImageListWidget(QListWidget):
    file_selected = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.itemClicked.connect(self._on_item_clicked)
        self.supported_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
        
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            
    def dragMoveEvent(self, event):
        event.acceptProposedAction()
        
    def dropEvent(self, event):
        urls = event.mimeData().urls()
        for url in urls:
            path = url.toLocalFile()
            if os.path.isfile(path):
                self._add_file_if_supported(path)
            elif os.path.isdir(path):
                self._scan_and_add_folder(path)
                
    def _scan_and_add_folder(self, folder_path):
        for root, _, files in os.walk(folder_path):
            for file in files:
                self._add_file_if_supported(os.path.join(root, file))
                
    def _add_file_if_supported(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in self.supported_exts:
            for i in range(self.count()):
                if self.item(i).data(Qt.ItemDataRole.UserRole) == path:
                    return
            
            filename = os.path.basename(path)
            item = QListWidgetItem(filename)
            item.setToolTip(path)
            item.setData(Qt.ItemDataRole.UserRole, path)
            self.addItem(item)
            
    def _on_item_clicked(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        self.file_selected.emit(path)
        
    def get_all_files(self):
        return [self.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.count())]
        
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete or event.key() == Qt.Key.Key_Backspace:
            items = self.selectedItems()
            for item in items:
                self.takeItem(self.row(item))
        else:
            super().keyPressEvent(event)

class PreviewGraphicsView(QGraphicsView):
    crop_completed = Signal(tuple)
    eraser_completed = Signal(dict) 
    
    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene.addItem(self.pixmap_item)
        
        self.setBackgroundBrush(QColor("#e5e7eb"))
        self.setStyleSheet("border: 1px solid #d1d5db; border-radius: 8px; background-color: #e5e7eb;")
        
        self.processed_pixmap = QPixmap()
        self.original_pixmap = QPixmap()
        
        self.zoom_factor = 1.15
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        
        self.is_crop_mode = False
        self.is_holding_original = False
        self.is_drawing_crop = False
        self.crop_start_point = None
        self.crop_rect_item = None
        
        self.is_eraser_mode = False
        self.is_drawing_eraser = False
        self.eraser_color = (255, 255, 255)
        self.eraser_size = 20
        self.current_eraser_points = []
        self.eraser_path_item = None

    def set_images(self, bgr_processed: np.ndarray, bgr_original: np.ndarray):
        if bgr_processed is None or bgr_original is None:
            self.pixmap_item.setPixmap(QPixmap())
            return
            
        self.processed_pixmap = self._cv2_to_qpixmap(bgr_processed)
        self.original_pixmap = self._cv2_to_qpixmap(bgr_original)
        
        if not self.is_holding_original:
            self.pixmap_item.setPixmap(self.processed_pixmap)
            self.scene.setSceneRect(self.pixmap_item.boundingRect())
            
    def _cv2_to_qpixmap(self, img: np.ndarray) -> QPixmap:
        h, w, c = img.shape
        bytes_per_line = 3 * w
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        qimg = QImage(rgb_img.data, w, h, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qimg)

    def set_crop_mode(self, enabled):
        self.is_crop_mode = enabled
        self.is_eraser_mode = False
        if enabled:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.setCursor(Qt.CursorShape.ArrowCursor)
            if self.crop_rect_item:
                self.scene.removeItem(self.crop_rect_item)
                self.crop_rect_item = None
                
    def set_eraser_mode(self, enabled, color=None, size=None):
        self.is_eraser_mode = enabled
        self.is_crop_mode = False
        if color is not None:
            self.eraser_color = color
        if size is not None:
            self.eraser_size = size
            
        if enabled:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_crop_mode:
                self.is_drawing_crop = True
                self.crop_start_point = self.mapToScene(event.pos())
                if self.crop_rect_item:
                    self.scene.removeItem(self.crop_rect_item)
                self.crop_rect_item = QGraphicsRectItem()
                self.crop_rect_item.setPen(QPen(QColor(255, 0, 0), 2, Qt.PenStyle.DashLine))
                self.scene.addItem(self.crop_rect_item)
                
            elif self.is_eraser_mode:
                self.is_drawing_eraser = True
                img_pos = self.pixmap_item.mapFromScene(self.mapToScene(event.pos()))
                self.current_eraser_points = [(int(img_pos.x()), int(img_pos.y()))]
                
                self.eraser_path_item = QGraphicsPathItem()
                b, g, r = self.eraser_color
                pen = QPen(QColor(r, g, b), self.eraser_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                self.eraser_path_item.setPen(pen)
                
                path = QPainterPath(img_pos)
                self.eraser_path_item.setPath(path)
                self.scene.addItem(self.eraser_path_item)
                
            else:
                self.is_holding_original = True
                if not self.original_pixmap.isNull():
                    self.pixmap_item.setPixmap(self.original_pixmap)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_drawing_crop and self.crop_rect_item:
            current_point = self.mapToScene(event.pos())
            rect = QRectF(self.crop_start_point, current_point).normalized()
            self.crop_rect_item.setRect(rect)
            
        elif self.is_drawing_eraser and self.eraser_path_item:
            img_pos = self.pixmap_item.mapFromScene(self.mapToScene(event.pos()))
            self.current_eraser_points.append((int(img_pos.x()), int(img_pos.y())))
            
            path = self.eraser_path_item.path()
            path.lineTo(img_pos)
            self.eraser_path_item.setPath(path)
            
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_crop_mode and self.is_drawing_crop:
                self.is_drawing_crop = False
                if self.crop_rect_item:
                    rect = self.crop_rect_item.rect()
                    if rect.width() > 10 and rect.height() > 10:
                        top_left = self.pixmap_item.mapFromScene(rect.topLeft())
                        bottom_right = self.pixmap_item.mapFromScene(rect.bottomRight())
                        self.crop_completed.emit((int(top_left.x()), int(top_left.y()), 
                                                  int(bottom_right.x() - top_left.x()), 
                                                  int(bottom_right.y() - top_left.y())))
                    else:
                        self.scene.removeItem(self.crop_rect_item)
                    self.crop_rect_item = None
                    self.set_crop_mode(False)
                    
            elif self.is_eraser_mode and self.is_drawing_eraser:
                self.is_drawing_eraser = False
                if self.eraser_path_item:
                    self.scene.removeItem(self.eraser_path_item)
                    self.eraser_path_item = None
                
                if self.current_eraser_points:
                    stroke_data = {
                        'color': self.eraser_color,
                        'thickness': self.eraser_size,
                        'points': self.current_eraser_points
                    }
                    self.eraser_completed.emit(stroke_data)
                    self.current_eraser_points = []
                    
            else:
                self.is_holding_original = False
                if not self.processed_pixmap.isNull():
                    self.pixmap_item.setPixmap(self.processed_pixmap)
        super().mouseReleaseEvent(event)
        
    def wheelEvent(self, event: QWheelEvent):
        if event.angleDelta().y() > 0:
            self.scale(self.zoom_factor, self.zoom_factor)
        else:
            self.scale(1.0 / self.zoom_factor, 1.0 / self.zoom_factor)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("白板图片增强大师 V7.0 - By.邱磊")
        # 修改默认大小，使其启动时更合理，适配笔记本小屏幕
        self.resize(1200, 750)
        self.setStyleSheet(LIGHT_MODERN_STYLE)
        
        icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        
        self.settings = EnhanceSettings()
        self.raw_original_bgr_img = None
        self.current_transformed_bgr_img = None 
        self.preview_bgr_img = None 
        self.current_file_path = None
        self.output_dir = None
        
        self.eraser_bgr_color = (255, 255, 255) # BGR
        
        self.file_transforms = {}
        
        self.preview_timer = QTimer()
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self._update_preview_process)
        
        self.presets = {
            "0": {"name": "⚖️ 默认均衡 (白板反光适用)", "gamma": 1.0, "black_clip": 0, "bg_blur_size": 31, "adaptive_C": 15, "stroke_weight": 0, "usm_amount": 1.0},
            "1": {"name": "📄 手机拍摄转黑白扫描件 (纸质文档专用)", "gamma": 1.2, "black_clip": 25, "bg_blur_size": 51, "adaptive_C": 25, "stroke_weight": 1, "usm_amount": 1.5}
        }
        
        self.is_updating_preset = False
        self._init_ui()
        
    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)
        
        # ================= 左侧栏：文件列表 =================
        left_layout = QVBoxLayout()
        left_layout.setSpacing(8)
        
        lbl_list = QLabel("📁 文件列表")
        lbl_list.setStyleSheet("font-weight: bold; color: #1f2937; font-size: 14px;")
        
        self.file_list = ImageListWidget()
        self.file_list.file_selected.connect(self.load_image_from_list)
        
        btn_layout_list = QHBoxLayout()
        btn_layout_list.setSpacing(5)
        btn_import = QPushButton("➕ 导入")
        btn_import.clicked.connect(self.import_folder)
        btn_clear_list = QPushButton("🗑️ 清空")
        btn_clear_list.clicked.connect(lambda: self.file_list.clear())
        
        btn_layout_list.addWidget(btn_import)
        btn_layout_list.addWidget(btn_clear_list)
        
        left_layout.addWidget(lbl_list)
        left_layout.addWidget(self.file_list)
        left_layout.addLayout(btn_layout_list)
        
        main_layout.addLayout(left_layout, stretch=2)
        
        # ================= 中间栏：可缩放预览 =================
        mid_layout = QVBoxLayout()
        mid_layout.setSpacing(8)
        
        self.preview_view = PreviewGraphicsView()
        self.preview_view.crop_completed.connect(self._on_crop_completed)
        self.preview_view.eraser_completed.connect(self._on_eraser_completed)
        
        # 优化顶部工具栏，使其更加紧凑，防止缩小时被遮挡
        top_bar_widget = QWidget()
        top_bar = QHBoxLayout(top_bar_widget)
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(4)
        
        self.btn_rotate_l = QPushButton("↺")
        self.btn_rotate_l.setToolTip("向左旋转 90 度")
        self.btn_rotate_l.setStyleSheet("padding: 6px;")
        
        self.btn_rotate_r = QPushButton("↻")
        self.btn_rotate_r.setToolTip("向右旋转 90 度")
        self.btn_rotate_r.setStyleSheet("padding: 6px;")
        
        self.btn_crop = QPushButton("✂️ 裁剪")
        self.btn_crop.setCheckable(True)
        self.btn_crop.toggled.connect(self._on_crop_toggled)
        
        self.btn_eraser = QPushButton("🧹 橡皮")
        self.btn_eraser.setCheckable(True)
        self.btn_eraser.toggled.connect(self._on_eraser_toggled)
        
        self.btn_eraser_color = QPushButton("🎨")
        self.btn_eraser_color.setToolTip("更改橡皮擦颜色 (当前: 白)")
        self.btn_eraser_color.setStyleSheet("background-color: #FFFFFF; border: 1px solid #9ca3af; padding: 6px;")
        self.btn_eraser_color.clicked.connect(self._select_eraser_color)
        
        self.slider_eraser_size = QSlider(Qt.Orientation.Horizontal)
        self.slider_eraser_size.setRange(5, 100)
        self.slider_eraser_size.setValue(20)
        self.slider_eraser_size.setFixedWidth(50)
        self.slider_eraser_size.setToolTip("橡皮擦粗细")
        self.slider_eraser_size.valueChanged.connect(self._on_eraser_size_changed)
        
        self.btn_reset_edits = QPushButton("🔄 重置")
        self.btn_reset_edits.setToolTip("撤销该图片的所有裁剪、旋转、擦除")
        self.btn_reset_edits.clicked.connect(self._reset_file_edits)
        
        self.btn_rotate_l.clicked.connect(lambda: self._apply_rotation(-90))
        self.btn_rotate_r.clicked.connect(lambda: self._apply_rotation(90))
        
        top_bar.addWidget(self.btn_rotate_l)
        top_bar.addWidget(self.btn_rotate_r)
        top_bar.addWidget(self.btn_crop)
        top_bar.addWidget(self.btn_eraser)
        top_bar.addWidget(self.btn_eraser_color)
        top_bar.addWidget(QLabel("粗细:"))
        top_bar.addWidget(self.slider_eraser_size)
        top_bar.addStretch()
        top_bar.addWidget(self.btn_reset_edits)
        
        btn_fit = QPushButton("🔍 适应")
        btn_fit.clicked.connect(lambda: self.preview_view.fitInView(self.preview_view.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio))
        top_bar.addWidget(btn_fit)
        
        # 使用 ScrollArea 包裹工具栏，防止极端缩小时按钮消失
        scroll_toolbar = QScrollArea()
        scroll_toolbar.setWidgetResizable(True)
        scroll_toolbar.setFixedHeight(45)
        scroll_toolbar.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll_toolbar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_toolbar.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_toolbar.setWidget(top_bar_widget)
        
        mid_layout.addWidget(scroll_toolbar)
        mid_layout.addWidget(self.preview_view)
        
        lbl_hint = QLabel("💡 提示: 画面中按住左键看原图 | 滚轮缩放 | 拖拽平移")
        lbl_hint.setStyleSheet("color: #6b7280; font-weight: bold; font-size: 11px;")
        mid_layout.addWidget(lbl_hint)
        
        main_layout.addLayout(mid_layout, stretch=6)
        
        # ================= 右侧栏：参数与导出 =================
        right_container = QWidget()
        right_container.setStyleSheet("background: transparent;")
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(right_container)
        
        preset_group = QGroupBox("🌟 智能参数预设")
        preset_layout = QVBoxLayout()
        preset_layout.setSpacing(8)
        
        self.combo_presets = QComboBox()
        for key, pre in self.presets.items():
            self.combo_presets.addItem(pre["name"], key)
        self.combo_presets.currentIndexChanged.connect(self.apply_preset)
        
        preset_layout.addWidget(self.combo_presets)
        preset_group.setLayout(preset_layout)
        right_layout.addWidget(preset_group)
        
        param_group = QGroupBox("🎛️ 手动微调 (高级)")
        param_layout = QVBoxLayout()
        param_layout.setSpacing(12)
        
        self.slider_gamma, lbl_g = self._create_param_item(param_layout, "Gamma (拉亮暗部):", 1, 30, int(self.settings.gamma * 10), divider=10.0)
        self.slider_clip, lbl_clip = self._create_param_item(param_layout, "黑场切割 (加深文字):", 0, 128, self.settings.black_clip)
        self.slider_blur, lbl_b = self._create_param_item(param_layout, "光照估算 (背景平滑):", 11, 151, self.settings.bg_blur_size)
        self.slider_c, lbl_c = self._create_param_item(param_layout, "去背景颗粒 (C值):", 0, 50, self.settings.adaptive_C)
        self.slider_stroke, lbl_s = self._create_param_item(param_layout, "笔画粗细微调:", -3, 3, self.settings.stroke_weight)
        self.slider_usm, lbl_u = self._create_param_item(param_layout, "高反差保留锐化:", 0, 30, int(self.settings.usm_amount * 10), divider=10.0)
        
        param_group.setLayout(param_layout)
        right_layout.addWidget(param_group)
        
        batch_group = QGroupBox("🚀 批量导出")
        batch_layout = QVBoxLayout()
        batch_layout.setSpacing(10)
        
        self.btn_select_output = QPushButton("📂 选择保存文件夹")
        self.lbl_output = QLabel("未选择")
        self.lbl_output.setWordWrap(True)
        self.lbl_output.setStyleSheet("color: #6b7280; font-size: 11px; margin-top: -2px;")
        self.btn_select_output.clicked.connect(self.select_output_dir)
        
        self.check_pdf = QCheckBox("处理完成后合并为一份 PDF")
        self.check_pdf.setChecked(self.settings.export_pdf)
        self.check_pdf.toggled.connect(self._on_pdf_toggled)
        
        batch_layout.addWidget(self.btn_select_output)
        batch_layout.addWidget(self.lbl_output)
        batch_layout.addWidget(self.check_pdf)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        batch_layout.addWidget(QLabel("处理进度:"))
        batch_layout.addWidget(self.progress_bar)
        
        self.btn_start = QPushButton("一键处理列表中所有文件")
        self.btn_start.setObjectName("PrimaryButton")
        self.btn_start.clicked.connect(self.start_batch)
        batch_layout.addWidget(self.btn_start)
        
        batch_group.setLayout(batch_layout)
        right_layout.addWidget(batch_group)
        right_layout.addStretch(1)
        
        main_layout.addWidget(scroll_area, stretch=3)

    def _create_param_item(self, parent_layout, label_text, min_val, max_val, default_val, divider=1.0):
        container = QVBoxLayout()
        container.setSpacing(2)
        
        top_row = QHBoxLayout()
        lbl_title = QLabel(label_text)
        
        lbl_val = QLabel(f"{default_val / divider:.1f}" if divider > 1 else f"{default_val:+d}" if min_val < 0 else str(default_val))
        lbl_val.setStyleSheet("color: #0078d4; font-weight: bold; font-family: Consolas, monospace;")
        lbl_val.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        top_row.addWidget(lbl_title)
        top_row.addStretch()
        top_row.addWidget(lbl_val)
        
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(min_val)
        slider.setMaximum(max_val)
        slider.setValue(default_val)
        
        if max_val in (151, 51):
            slider.setSingleStep(2)
            
        def on_change(val):
            if slider in (self.slider_blur,) and val % 2 == 0:
                val += 1
                slider.blockSignals(True)
                slider.setValue(val)
                slider.blockSignals(False)
                
            text_val = f"{val / divider:.1f}" if divider > 1 else f"{val:+d}" if min_val < 0 else str(val)
            lbl_val.setText(text_val)
            
            if not self.is_updating_preset:
                self._on_param_changed()
            
        slider.valueChanged.connect(on_change)
        
        container.addLayout(top_row)
        container.addWidget(slider)
        parent_layout.addLayout(container)
        
        return slider, lbl_val
        
    def apply_preset(self, index):
        preset_key = self.combo_presets.itemData(index)
        preset = self.presets[preset_key]
        
        self.is_updating_preset = True
        self.slider_gamma.setValue(int(preset["gamma"] * 10))
        self.slider_clip.setValue(preset["black_clip"])
        self.slider_blur.setValue(preset["bg_blur_size"])
        self.slider_c.setValue(preset["adaptive_C"])
        self.slider_stroke.setValue(preset["stroke_weight"])
        self.slider_usm.setValue(int(preset["usm_amount"] * 10))
        
        self.is_updating_preset = False
        self._on_param_changed()
        
    def _on_param_changed(self):
        self.settings.gamma = self.slider_gamma.value() / 10.0
        self.settings.black_clip = self.slider_clip.value()
        self.settings.bg_blur_size = self.slider_blur.value()
        self.settings.adaptive_C = self.slider_c.value()
        self.settings.stroke_weight = self.slider_stroke.value()
        self.settings.usm_amount = self.slider_usm.value() / 10.0
        self.preview_timer.start(250)
        
    def _on_pdf_toggled(self, checked):
        self.settings.export_pdf = checked

    def import_folder(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择要导入的图片文件夹")
        if dir_path:
            self.file_list._scan_and_add_folder(dir_path)
            
    def _reset_file_edits(self):
        if self.current_file_path and self.current_file_path in self.file_transforms:
            del self.file_transforms[self.current_file_path]
            self.btn_crop.setChecked(False)
            self.btn_eraser.setChecked(False)
            self._reload_transformed_image()

    def _apply_rotation(self, angle):
        if not self.current_file_path: return
        trans = self.file_transforms.setdefault(self.current_file_path, {})
        trans['rotate'] = (trans.get('rotate', 0) + angle) % 360
        self._reload_transformed_image()

    def _on_crop_toggled(self, checked):
        self.btn_eraser.setChecked(False)
        self.preview_view.set_crop_mode(checked)
        if checked:
            self.btn_crop.setText("✖ 取消")
        else:
            self.btn_crop.setText("✂️ 裁剪")

    def _on_crop_completed(self, rect):
        self.btn_crop.setChecked(False)
        if not self.current_file_path or self.current_transformed_bgr_img is None:
            return
            
        x, y, w, h = rect
        trans = self.file_transforms.setdefault(self.current_file_path, {})
        h_img, w_img = self.preview_bgr_img.shape[:2]
        x, y = max(0, x), max(0, y)
        w = min(w, w_img - x)
        h = min(h, h_img - y)
        
        orig_h, orig_w = self.current_transformed_bgr_img.shape[:2]
        scale_x = orig_w / w_img
        scale_y = orig_h / h_img
        
        orig_x = int(x * scale_x)
        orig_y = int(y * scale_y)
        orig_w_rect = int(w * scale_x)
        orig_h_rect = int(h * scale_y)
        
        trans['crop'] = (orig_x, orig_y, orig_w_rect, orig_h_rect)
        self._reload_transformed_image()

    def _select_eraser_color(self):
        color = QColorDialog.getColor(QColor(self.eraser_bgr_color[2], self.eraser_bgr_color[1], self.eraser_bgr_color[0]), self, "选择橡皮擦颜色")
        if color.isValid():
            self.eraser_bgr_color = (color.blue(), color.green(), color.red())
            self.btn_eraser_color.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #9ca3af;")
            self.preview_view.set_eraser_mode(self.btn_eraser.isChecked(), self.eraser_bgr_color, self.slider_eraser_size.value())

    def _on_eraser_size_changed(self, val):
        if self.btn_eraser.isChecked():
            self.preview_view.set_eraser_mode(True, self.eraser_bgr_color, val)

    def _on_eraser_toggled(self, checked):
        self.btn_crop.setChecked(False)
        self.preview_view.set_eraser_mode(checked, self.eraser_bgr_color, self.slider_eraser_size.value())
        if checked:
            self.btn_eraser.setText("✖ 取消")
        else:
            self.btn_eraser.setText("🧹 橡皮")
            
    def _on_eraser_completed(self, stroke_data):
        if not self.current_file_path or self.current_transformed_bgr_img is None:
            return
            
        points = stroke_data['points']
        # 将点映射到原图级别保存下来，橡皮擦现在将在图像增强后执行
        h_img, w_img = self.preview_bgr_img.shape[:2]
        orig_h, orig_w = self.current_transformed_bgr_img.shape[:2]
        scale_x = orig_w / w_img
        scale_y = orig_h / h_img
        
        mapped_points = [(int(p[0] * scale_x), int(p[1] * scale_y)) for p in points]
        mapped_thickness = int(stroke_data['thickness'] * ((scale_x + scale_y) / 2))
        
        trans = self.file_transforms.setdefault(self.current_file_path, {})
        strokes = trans.setdefault('eraser_strokes', [])
        strokes.append({
            'color': stroke_data['color'],
            'thickness': mapped_thickness,
            'points': mapped_points
        })
        
        # 只刷新预览，不要修改 current_transformed_bgr_img 本身，因为擦除要在处理后进行
        self._update_preview_process()

    def load_image_from_list(self, file_path):
        if file_path:
            self.current_file_path = file_path
            img_data = np.fromfile(file_path, dtype=np.uint8)
            self.raw_original_bgr_img = cv2.imdecode(img_data, cv2.IMREAD_COLOR)
            self._reload_transformed_image()
            
    def _reload_transformed_image(self):
        if self.raw_original_bgr_img is None:
            return
            
        img = self.raw_original_bgr_img.copy()
        trans = self.file_transforms.get(self.current_file_path, {})
        
        rot = trans.get('rotate', 0)
        if rot == 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif rot == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        elif rot == 270 or rot == -90:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
            
        crop = trans.get('crop', None)
        if crop:
            x, y, w, h = crop
            img = img[y:y+h, x:x+w]
            
        self.current_transformed_bgr_img = img
        
        h, w = self.current_transformed_bgr_img.shape[:2]
        max_size = 2000
        if max(h, w) > max_size:
            scale = max_size / max(h, w)
            self.preview_bgr_img = cv2.resize(self.current_transformed_bgr_img, (0,0), fx=scale, fy=scale)
        else:
            self.preview_bgr_img = self.current_transformed_bgr_img.copy()
            
        self._update_preview_process()
        self.preview_view.fitInView(self.preview_view.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
            
    def _update_preview_process(self):
        if self.preview_bgr_img is not None:
            try:
                result_img = BoardEnhancer.process_image(self.preview_bgr_img, self.settings)
                
                # 在增强后应用橡皮擦（缩放适配预览尺寸）
                trans = self.file_transforms.get(self.current_file_path, {})
                strokes = trans.get('eraser_strokes', [])
                if strokes:
                    # 我们需要将原图级别的坐标重新缩放回 preview_bgr_img 的级别
                    h_img, w_img = self.preview_bgr_img.shape[:2]
                    orig_h, orig_w = self.current_transformed_bgr_img.shape[:2]
                    scale_x = w_img / orig_w
                    scale_y = h_img / orig_h
                    
                    for stroke in strokes:
                        color = stroke['color']
                        # 厚度也要按比例缩小
                        thickness = max(1, int(stroke['thickness'] * ((scale_x + scale_y) / 2)))
                        points = stroke['points']
                        
                        mapped_points = [(int(p[0] * scale_x), int(p[1] * scale_y)) for p in points]
                        if len(mapped_points) > 1:
                            pts = np.array(mapped_points, np.int32).reshape((-1, 1, 2))
                            cv2.polylines(result_img, [pts], isClosed=False, color=color, thickness=thickness, lineType=cv2.LINE_AA)
                        elif len(mapped_points) == 1:
                            cv2.circle(result_img, tuple(mapped_points[0]), thickness // 2, color, -1, lineType=cv2.LINE_AA)

                self.preview_view.set_images(result_img, self.preview_bgr_img)
            except Exception as e:
                logger.error(f"预览处理失败: {e}")
            
    def select_output_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择输出保存文件夹")
        if dir_path:
            self.output_dir = dir_path
            self.lbl_output.setText(dir_path)
            
    def start_batch(self):
        files_to_process = self.file_list.get_all_files()
        if not files_to_process:
            QMessageBox.warning(self, "警告", "文件列表为空，请先导入图片！")
            return
            
        # 确定共同的基础目录
        if len(files_to_process) > 1:
            common_dir = os.path.dirname(os.path.commonprefix(files_to_process))
            if not common_dir or not os.path.exists(common_dir):
                common_dir = os.path.dirname(files_to_process[0])
        else:
            common_dir = os.path.dirname(files_to_process[0])
            
        target_output_dir = self.output_dir
        if not target_output_dir:
            target_output_dir = os.path.join(common_dir, "已处理")
            reply = QMessageBox.information(self, "未选择导出文件夹", 
                                            f"您没有选择导出文件夹，将默认导出到源目录下的：\n\n{target_output_dir}\n\n保留原始文件名和结构，如有同名会自动加后缀不覆盖。\n\n是否继续？", 
                                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.No:
                return
            
        self.btn_start.setEnabled(False)
        self.progress_bar.setValue(0)
        
        self.thread = ProcessingThread(common_dir, target_output_dir, self.settings, self.file_transforms)
        self.thread.processor.scan_directory = lambda *args, **kwargs: files_to_process
        
        self.thread.progress_update.connect(self._update_progress)
        self.thread.process_finished.connect(self._batch_finished)
        self.thread.start()
        
    def _update_progress(self, current, total):
        if total > 0:
            val = int((current / total) * 100)
            self.progress_bar.setValue(val)
            
    def _batch_finished(self):
        self.btn_start.setEnabled(True)
        QMessageBox.information(self, "转换完毕", f"完美！您列表中的 {self.file_list.count()} 张图片已全部高质量转换完成。\n请前往输出目录查收。")
