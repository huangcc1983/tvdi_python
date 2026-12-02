# calc.py
# 一個簡單的計算模組，示範「工具函式」的設計方式


def add(a, b):
    """回傳兩數相加的結果"""
    return a + b


def subtract(a, b):
    """回傳兩數相減的結果"""
    return a - b


def divide(a, b):
    """
    回傳 a 除以 b 的結果

    參數：
        a (int | float): 被除數
        b (int | float): 除數

    回傳：
        float: 商

    例外：
        ValueError: 當 b 為 0 時主動拋出
    """
    if b == 0:
        raise ValueError("除數不可為零")
    return a / b


# 模組被「直接執行」時才會跑下面這段；
# 被其他程式 import 時不會執行
if __name__ == "__main__":
    print("calc 模組自我測試：")
    print("add(3, 5) =", add(3, 5))
    print("subtract(10, 4) =", subtract(10, 4))
    print("divide(10, 2) =", divide(10, 2))
