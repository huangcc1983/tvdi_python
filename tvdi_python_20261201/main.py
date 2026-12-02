# main.py
# 示範匯入自訂模組與套件的各種寫法

# 1. 匯入整個模組，使用時要加模組名稱前綴
import calc

# 2. 從模組中直接匯入特定名稱
from calc import divide

# 3. 匯入模組並取別名
import calc as calculator

# 4. 匯入整個套件
import mypackage

# 5. 從套件中匯入子模組
from mypackage import math_tools

# 6. 從子模組中匯入特定名稱
from mypackage.string_tools import shout


def main():
    print("=== 示範各種 import 寫法 ===")
    print("calc.add(3, 5) =", calc.add(3, 5))
    print("divide(10, 2) =", divide(10, 2))
    print("calculator.subtract(10, 4) =", calculator.subtract(10, 4))
    print("mypackage.__version__ =", mypackage.__version__)
    print("math_tools.multiply(3, 4) =", math_tools.multiply(3, 4))
    print("shout('hello') =", shout("hello"))


if __name__ == "__main__":
    main()
