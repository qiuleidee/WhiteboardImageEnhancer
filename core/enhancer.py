import cv2
import numpy as np
import os
from loguru import logger
from config.settings import EnhanceSettings

class BoardEnhancer:
    """
    白板图片增强核心算法类 (V4.0 多维调参极致优化版)
    """

    @staticmethod
    def adjust_gamma(image: np.ndarray, gamma: float = 1.0) -> np.ndarray:
        if gamma == 1.0:
            return image
        invGamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** invGamma) * 255
                          for i in np.arange(0, 256)]).astype("uint8")
        return cv2.LUT(image, table)

    @staticmethod
    def process_image(img: np.ndarray, settings: EnhanceSettings) -> np.ndarray:
        # ===================================================
        # 核心修复：绝不能对所有参数进行无脑缩放！
        # 只有提取背景的核（dilate_size 和 blur_size）需要缩放，以防止高像素下宽大的文字被当成背景。
        # 如果缩放了 adaptive_block_size，会导致其失去对纸张局部噪点的追踪能力，造成大面积黑斑。
        # 如果缩放了 stroke_weight，会导致轻微的加粗变成巨大的黑香肠！
        scale = max(1.0, img.shape[1] / 1000.0)
        
        def get_scaled_bg_size(base_size):
            size = int(base_size * scale)
            if size < 3: size = 3
            if size % 2 == 0: size += 1
            return size
        # ===================================================

        # 1. 预处理与曝光维度 (Gamma)
        if settings.gamma != 1.0:
            img = BoardEnhancer.adjust_gamma(img, settings.gamma)
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 2. 光照与背景提取维度 (Illumination Normalization)
        # 这里必须缩放，否则高像素图片中的粗文字会融入背景从而完全消失（全白）
        dilate_size = get_scaled_bg_size(settings.bg_dilate_size)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (dilate_size, dilate_size))
        dilated = cv2.dilate(gray, kernel)
        
        blur_size = get_scaled_bg_size(settings.bg_blur_size)
        bg_illumination = cv2.GaussianBlur(dilated, (blur_size, blur_size), 0)
        
        # 光照归一化去阴影
        normalized = cv2.divide(gray, bg_illumination, scale=255)
        
        # 3. 对比度增强 (黑白切割)
        if settings.black_clip > 0:
            black_point = settings.black_clip
            normalized = np.clip((normalized.astype(np.int16) - black_point) * 255 / (255 - black_point), 0, 255).astype(np.uint8)

        # 4. 笔画粗细连续灰度域调节 (防止硬二值化产生锯齿和断线)
        # 注意：这里绝对不能使用 scale 缩放，否则会导致粗细失控（变成黑香肠）！
        weight = settings.stroke_weight
        if weight > 0:
            # 变粗：侵蚀让黑色扩张，可以很好地弥补断线
            morph_size = int(weight) * 2 + 1
            morph_kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (morph_size, morph_size))
            normalized = cv2.erode(normalized, morph_kernel, iterations=1)
        elif weight < 0:
            # 变细：膨胀让白色扩张
            morph_size = int(abs(weight)) * 2 + 1
            morph_kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (morph_size, morph_size))
            normalized = cv2.dilate(normalized, morph_kernel, iterations=1)

        # 5. 高反差保留锐化 (提升文字边缘的对比度)
        if settings.usm_amount > 0:
            # 这里的模糊核固定即可，不用跟分辨率成比例膨胀过大
            blur_for_usm = cv2.GaussianBlur(normalized, (0, 0), 3.0)
            sharpened = cv2.addWeighted(normalized, 1.0 + settings.usm_amount, blur_for_usm, -settings.usm_amount, 0)
            normalized = np.clip(sharpened, 0, 255).astype(np.uint8)

        # 6. 开源标准：自适应高斯二值化 (Adaptive Gaussian Thresholding)
        # 恢复使用自适应阈值！绝不能缩放 block_size，这样它才能紧紧咬住纸张的局部噪点，使其不被黑化。
        block_size = settings.adaptive_block_size
        if block_size < 3: block_size = 3
        if block_size % 2 == 0: block_size += 1
        
        binary = cv2.adaptiveThreshold(
            normalized,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            block_size,
            settings.adaptive_C
        )

        # 7. 去除离散噪点 (Denoise)
        denoise_s = settings.denoise_strength
        if denoise_s > 1:
            if denoise_s % 2 == 0: denoise_s += 1
            binary = cv2.medianBlur(binary, denoise_s)

        # 8. 边缘抗锯齿平滑 (Anti-aliasing)
        # 给硬朗的二值化边缘加上一层轻微的高斯平滑，看起来像优质扫描件
        final_gray = cv2.GaussianBlur(binary, (3, 3), 0)

        # 转回 BGR
        final_bgr = cv2.cvtColor(final_gray, cv2.COLOR_GRAY2BGR)
        return final_bgr

    @staticmethod
    def process_file(input_path: str, output_path: str, settings: EnhanceSettings) -> bool:
        try:
            img_data = np.fromfile(input_path, dtype=np.uint8)
            img = cv2.imdecode(img_data, cv2.IMREAD_COLOR)
            
            if img is None:
                logger.error(f"无法读取图片: {input_path}")
                return False
                
            enhanced_img = BoardEnhancer.process_image(img, settings)
            
            _, enc_img = cv2.imencode(os.path.splitext(output_path)[1], enhanced_img)
            enc_img.tofile(output_path)
            
            return True
        except Exception as e:
            logger.error(f"处理图片 {input_path} 失败: {str(e)}")
            return False
