from pydantic import BaseModel, Field

class EnhanceSettings(BaseModel):
    """
    白板图片增强算法的参数配置模型 (V6.0 终极编辑版)
    """
    # 1. 预处理与曝光维度
    gamma: float = Field(default=1.0, ge=0.1, le=3.0, description="Gamma 校正，调节中灰度")
    
    # 2. 光照与背景提取维度
    bg_dilate_size: int = Field(default=15, ge=3, le=51, description="擦除笔迹的膨胀核大小（控制如何消除黑字）")
    bg_blur_size: int = Field(default=31, ge=11, le=151, description="背景平滑模糊度（数值越大光照估算越均匀）")
    
    # 3. 对比度与二值化维度
    adaptive_block_size: int = Field(default=55, ge=11, le=151, description="自适应二值化区块大小，必须奇数")
    adaptive_C: int = Field(default=15, ge=0, le=50, description="去背景噪点强度(C值)")
    
    # 4. 黑白极值切割 (增加对比度上限)
    black_clip: int = Field(default=0, ge=0, le=128, description="黑场切割，低于该值的灰度直接全黑")
    
    # 5. 形态学与笔画微调维度
    stroke_weight: int = Field(default=0, ge=-3, le=3, description="笔画粗细微调 (正数加粗，负数变细)")
    denoise_strength: int = Field(default=3, ge=1, le=9, description="去噪点强度(中值滤波，必须奇数)")
    usm_amount: float = Field(default=1.0, ge=0.0, le=3.0, description="锐化强度")
    
    # 输出配置
    output_suffix: str = Field(default="_scan", description="输出图片后缀名")
    output_format: str = Field(default="png", description="输出图片格式 (png, jpg)")
    export_pdf: bool = Field(default=False, description="是否在处理完成后合并导出为一个 PDF 文件")
    
    class Config:
        validate_assignment = True

# 全局默认配置实例
default_settings = EnhanceSettings()
