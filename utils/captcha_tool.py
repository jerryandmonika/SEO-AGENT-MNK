"""
验证码工具 - 生成图片验证码
"""
from captcha.image import ImageCaptcha
from io import BytesIO
import random
import string


class CaptchaTool:
    """验证码生成器"""

    def __init__(self, width=160, height=60):
        """初始化验证码生成器"""
        self.image_captcha = ImageCaptcha(width=width, height=height)

    def generate_code(self, length=4):
        """生成随机验证码字符串"""
        # 使用数字和大写字母
        characters = string.digits + string.ascii_uppercase
        # 排除容易混淆的字符
        # 加上了 , ''
        characters = characters.replace('0', '').replace('O', '').replace('I', '').replace('1', '')
        return ''.join(random.choices(characters, k=length))

    def generate_image(self, code):
        """生成验证码图片"""
        # 生成图片数据
        data = self.image_captcha.generate(code)

        # 转换为 BytesIO 对象
        image_io = BytesIO()
        image_io.write(data.getvalue())
        image_io.seek(0)

        return image_io

    def create_captcha(self):
        """创建验证码（返回代码和图片）"""
        code = self.generate_code()
        image = self.generate_image(code)
        return code, image


# 全局验证码工具实例
captcha_tool = CaptchaTool()

def get_captcha():
    """获取验证码"""
    return captcha_tool.create_captcha()
