import os
import glob
from multiprocessing import Pool, cpu_count
from loguru import logger
from typing import List, Callable, Dict, Any
from config.settings import EnhanceSettings
from core.enhancer import BoardEnhancer
import cv2
import numpy as np
from PIL import Image

def _process_single_file_worker(args):
    input_path, output_path, settings, transform = args
    try:
        img_data = np.fromfile(input_path, dtype=np.uint8)
        img = cv2.imdecode(img_data, cv2.IMREAD_COLOR)
        
        if img is None:
            return (input_path, False, None)
            
        # 1. 预处理变换：旋转
        rotate_angle = transform.get('rotate', 0) if transform else 0
        if rotate_angle != 0:
            if rotate_angle == 90:
                img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
            elif rotate_angle == 180:
                img = cv2.rotate(img, cv2.ROTATE_180)
            elif rotate_angle == 270 or rotate_angle == -90:
                img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
                
        # 2. 预处理变换：裁剪
        crop_rect = transform.get('crop', None) if transform else None
        if crop_rect:
            x, y, w, h = crop_rect
            # 边界保护
            h_img, w_img = img.shape[:2]
            x, y = max(0, x), max(0, y)
            w = min(w, w_img - x)
            h = min(h, h_img - y)
            img = img[y:y+h, x:x+w]
            
        # 3. 增强处理
        enhanced_img = BoardEnhancer.process_image(img, settings)
        
        # 4. 后处理变换：橡皮擦涂抹 (必须在增强之后，否则光照算法会在涂鸦边缘产生黑线)
        eraser_strokes = transform.get('eraser_strokes', []) if transform else []
        for stroke in eraser_strokes:
            color = stroke['color']
            thickness = stroke['thickness']
            points = stroke['points']
            if len(points) > 1:
                pts = np.array(points, np.int32)
                pts = pts.reshape((-1, 1, 2))
                cv2.polylines(enhanced_img, [pts], isClosed=False, color=color, thickness=thickness, lineType=cv2.LINE_AA)
            elif len(points) == 1:
                # 单独的一个点
                cv2.circle(enhanced_img, tuple(points[0]), thickness // 2, color, -1, lineType=cv2.LINE_AA)
                
        # 5. 保存图片
        _, enc_img = cv2.imencode(os.path.splitext(output_path)[1], enhanced_img)
        enc_img.tofile(output_path)
        
        return (input_path, True, output_path)
    except Exception as e:
        logger.error(f"处理文件失败 {input_path}: {e}")
        return (input_path, False, None)

class BatchProcessor:
    """
    批量图片处理调度器 (支持裁剪/旋转/橡皮擦与 PDF 导出)
    """
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}

    def __init__(self):
        self.workers = max(1, cpu_count() - 1)

    def scan_directory(self, input_dir: str, recursive: bool = False) -> List[str]:
        file_list = []
        if recursive:
            pattern = os.path.join(input_dir, "**", "*")
            files = glob.glob(pattern, recursive=True)
        else:
            pattern = os.path.join(input_dir, "*")
            files = glob.glob(pattern)

        for f in files:
            if os.path.isfile(f):
                ext = os.path.splitext(f)[1].lower()
                if ext in self.SUPPORTED_FORMATS:
                    file_list.append(f)
        return file_list

    def _generate_output_path(self, input_path: str, input_dir: str, output_dir: str, settings: EnhanceSettings) -> str:
        rel_path = os.path.relpath(input_path, input_dir)
        if ".." in rel_path or os.path.isabs(rel_path):
            rel_path = os.path.basename(input_path)
            
        out_path = os.path.join(output_dir, rel_path)
        out_dir_path = os.path.dirname(out_path)
        os.makedirs(out_dir_path, exist_ok=True)
        
        base, ext = os.path.splitext(out_path)
        if settings.output_format.lower() in ['png', 'jpg', 'jpeg']:
            ext = '.' + settings.output_format.lower()
            
        final_out_path = f"{base}{settings.output_suffix}{ext}"
        
        counter = 1
        while os.path.exists(final_out_path):
            final_out_path = f"{base}{settings.output_suffix}_{counter}{ext}"
            counter += 1
            
        return final_out_path

    def process_batch(self, input_dir: str, output_dir: str, settings: EnhanceSettings, 
                      recursive: bool = False, progress_callback: Callable[[int, int], None] = None,
                      file_transforms: Dict[str, Dict[str, Any]] = None):
        """
        执行批量处理
        """
        if file_transforms is None:
            file_transforms = {}
            
        input_files = self.scan_directory(input_dir, recursive)
        total_files = len(input_files)
        
        if total_files == 0:
            if progress_callback:
                progress_callback(0, 0)
            return

        tasks = []
        for f in input_files:
            out_path = self._generate_output_path(f, input_dir, output_dir, settings)
            transform = file_transforms.get(f, {})
            tasks.append((f, out_path, settings, transform))

        processed_count = 0
        success_count = 0
        
        successful_outputs = []
        
        with Pool(processes=self.workers) as pool:
            for input_path, success, output_path in pool.imap(func=_process_single_file_worker, iterable=tasks):
                processed_count += 1
                if success:
                    success_count += 1
                    successful_outputs.append(output_path)
                    
                if progress_callback:
                    progress_callback(processed_count, total_files)
                    
        # 处理 PDF 导出
        if settings.export_pdf and successful_outputs:
            try:
                pdf_path = os.path.join(output_dir, "合并导出文档.pdf")
                logger.info(f"开始生成 PDF: {pdf_path}")
                images = []
                for p in successful_outputs:
                    img = Image.open(p)
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    images.append(img)
                    
                if images:
                    images[0].save(pdf_path, save_all=True, append_images=images[1:])
            except Exception as e:
                logger.error(f"导出 PDF 失败: {e}")
                
        logger.info(f"批量处理完成！成功: {success_count}/{total_files}")
