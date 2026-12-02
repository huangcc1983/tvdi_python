# mypackage/__init__.py
# 讓 mypackage 資料夾成為一個「套件（Package）」
# 也可以在這裡匯出常用 API，讓使用者寫 from mypackage import add 即可

from .math_tools import add, subtract, multiply
from .string_tools import shout, whisper

# 控制 from mypackage import * 時匯出的名稱
__all__ = ["add", "subtract", "multiply", "shout", "whisper"]

# 套件版本資訊（慣例）
__version__ = "1.0.0"
