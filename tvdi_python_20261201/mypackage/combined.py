# mypackage/combined.py
# 示範在套件內部使用相對匯入


from .math_tools import add, multiply
from .string_tools import shout


def add_and_shout(a, b):
    result = add(a, b)
    return shout(str(result))


def multiply_and_whisper(a, b):
    from .string_tools import whisper
    result = multiply(a, b)
    return whisper(str(result))
