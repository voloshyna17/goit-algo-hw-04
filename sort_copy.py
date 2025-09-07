#!/usr/bin/env python3
import argparse
import shutil
from pathlib import Path
import sys

def parse_args():
    parser = argparse.ArgumentParser(
        description="Рекурсивно копіює файли з вихідної директорії до директорії призначення, "
                    "сортуючи їх у піддиректорії за розширеннями."
    )
    parser.add_argument("src", type=Path, help="Шлях до вихідної директорії")
    parser.add_argument("dst", nargs="?", type=Path, default=Path("dist"),
                        help="Шлях до директорії призначення (за замовчуванням: ./dist)")
    return parser.parse_args()

def safe_iterdir(directory: Path):
    """Безпечно перераховує елементи директорії, обробляючи помилки доступу."""
    try:
        yield from directory.iterdir()
    except PermissionError as e:
        print(f"[УВАГА] Немає прав доступу: {directory} ({e})", file=sys.stderr)
    except FileNotFoundError as e:
        print(f"[УВАГА] Директорію не знайдено: {directory} ({e})", file=sys.stderr)
    except OSError as e:
        print(f"[УВАГА] Помилка читання {directory}: {e}", file=sys.stderr)

def ext_bucket(path: Path) -> str:
    """Повертає ім’я піддиректорії за розширенням файлу."""
    if not path.suffix:
        return "_no_ext"
    # .tar.gz -> tar.gz
    if len(path.suffixes) > 1:
        return ".".join(s.strip(".").lower() for s in path.suffixes)
    return path.suffix.strip(".").lower()

def unique_target_path(dst_dir: Path, filename: str) -> Path:
    """Уникає колізій імен: додає суфікс (1), (2), ... якщо потрібно."""
    base = Path(filename).stem
    suffix = Path(filename).suffix
    candidate = dst_dir / filename
    i = 1
    while candidate.exists():
        candidate = dst_dir / f"{base}({i}){suffix}"
        i += 1
    return candidate

def copy_file_to_bucket(file_path: Path, dst_root: Path):
    bucket = ext_bucket(file_path)
    target_dir = dst_root / bucket
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"[УВАГА] Не вдалося створити директорію {target_dir}: {e}", file=sys.stderr)
        return

    target_path = unique_target_path(target_dir, file_path.name)
    try:
        shutil.copy2(file_path, target_path)
        print(f"[OK] {file_path}  →  {target_path}")
    except PermissionError as e:
        print(f"[УВАГА] Немає прав для копіювання {file_path}: {e}", file=sys.stderr)
    except FileNotFoundError as e:
        print(f"[УВАГА] Файл зник під час копіювання {file_path}: {e}", file=sys.stderr)
    except OSError as e:
        print(f"[УВАГА] Помилка копіювання {file_path} → {target_path}: {e}", file=sys.stderr)

def recurse_dir(src_dir: Path, dst_root: Path, skip_inside_dst: bool):
    """Рекурсивно обходить директорії. Для файлів викликає копіювання."""
    for entry in safe_iterdir(src_dir):
        # Пропустити директорію призначення, якщо вона всередині джерела
        if skip_inside_dst and dst_root in entry.parents:
            continue

        try:
            if entry.is_symlink():
                # опційно: пропускаємо симлінки, щоб уникнути циклів
                print(f"[INFO] Пропущено симлінк: {entry}", file=sys.stderr)
                continue
            if entry.is_dir():
                recurse_dir(entry, dst_root, skip_inside_dst)
            elif entry.is_file():
                copy_file_to_bucket(entry, dst_root)
            else:
                # інші типи (FIFO, сокети тощо)
                print(f"[INFO] Пропущено нестандартний елемент: {entry}", file=sys.stderr)
        except PermissionError as e:
            print(f"[УВАГА] Немає прав доступу до {entry}: {e}", file=sys.stderr)
        except OSError as e:
            print(f"[УВАГА] Помилка обробки {entry}: {e}", file=sys.stderr)

def main():
    args = parse_args()
    src: Path = args.src
    dst: Path = args.dst

    # Перевірки валідності шляхів
    if not src.exists():
        print(f"[ПОМИЛКА] Вихідна директорія не існує: {src}", file=sys.stderr)
        sys.exit(1)
    if not src.is_dir():
        print(f"[ПОМИЛКА] Вихідний шлях не є директорією: {src}", file=sys.stderr)
        sys.exit(1)

    try:
        dst.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"[ПОМИЛКА] Не вдалося створити директорію призначення {dst}: {e}", file=sys.stderr)
        sys.exit(1)

    # Якщо dst лежить всередині src — уникнемо зациклення (пропускаємо цю гілку під час обходу)
    skip_inside_dst = dst.resolve().is_relative_to(src.resolve()) if hasattr(Path, "is_relative_to") \
                      else str(dst.resolve()).startswith(str(src.resolve()) + str(Path.sep))

    try:
        recurse_dir(src.resolve(), dst.resolve(), skip_inside_dst)
    except KeyboardInterrupt:
        print("\n[УВАГА] Перервано користувачем.", file=sys.stderr)
        sys.exit(130)

if __name__ == "__main__":
    main()