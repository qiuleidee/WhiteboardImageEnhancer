import sys
from PySide6.QtWidgets import QApplication
from loguru import logger
from ui.main_window import MainWindow

def setup_logger():
    # 配置 Loguru 日志，同时输出到控制台和文件
    logger.add("logs/app_{time:YYYY-MM-DD}.log", rotation="10 MB", retention="7 days", level="INFO")

def main():
    setup_logger()
    logger.info("启动白板图片批量增强工具...")
    
    # 适配高分屏
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough if hasattr(Qt, 'HighDpiScaleFactorRoundingPolicy') else None
    )
    
    app = QApplication(sys.argv)
    
    # 可选：设置整体样式表
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    from PySide6.QtCore import Qt
    # Windows 下多进程必须在这里加 freeze_support 才能被打包
    import multiprocessing
    multiprocessing.freeze_support()
    main()
