#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import turtle as T
import sys

def parse_args():
    p = argparse.ArgumentParser(
        description="Малює фрактал «сніжинка Коха» з вказаним рівнем рекурсії."
    )
    p.add_argument("level", type=int, help="Рівень рекурсії (ціле число ≥ 0)")
    p.add_argument("-l", "--length", type=float, default=300,
                   help="Довжина сторони базового трикутника (за замовчуванням 300)")
    p.add_argument("--speed", type=int, default=0,
                   help="Швидкість turtle 0..10 (0 = миттєво)")
    p.add_argument("--pen", default="black", help="Колір пера (наприклад 'black', '#1f77b4')")
    p.add_argument("--bg", default="white", help="Колір фону вікна")
    return p.parse_args()

def koch(t: T.Turtle, length: float, level: int):
    """Одна ламана Коха довжиною length на заданому рівні."""
    if level == 0:
        t.forward(length)
    else:
        length /= 3.0
        koch(t, length, level - 1)
        t.left(60)
        koch(t, length, level - 1)
        t.right(120)
        koch(t, length, level - 1)
        t.left(60)
        koch(t, length, level - 1)

def snowflake(t: T.Turtle, length: float, level: int):
    """Повна сніжинка: три ребра ламаної Коха."""
    for _ in range(3):
        koch(t, length, level)
        t.right(120)

def main():
    args = parse_args()
    if args.level < 0:
        print("[ПОМИЛКА] Рівень рекурсії має бути ≥ 0.", file=sys.stderr)
        sys.exit(1)

    # Налаштування вікна
    screen = T.Screen()
    screen.bgcolor(args.bg)
    screen.title(f"Сніжинка Коха — рівень {args.level}")

    t = T.Turtle(visible=False)
    t.color(args.pen)
    t.speed(args.speed)
    t.pensize(2)

    # Центруємо малюнок: зсунемося вліво/вниз на половину довжини
    t.up()
    t.setheading(0)
    t.goto(-args.length/2, args.length/3)  # трішки підняти, щоб вміщалось
    t.down()

    snowflake(t, args.length, args.level)

    t.hideturtle()
    print("Готово! Закрийте вікно, щоб завершити програму.")
    screen.mainloop()

if __name__ == "__main__":
    main()