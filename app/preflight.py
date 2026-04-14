import importlib.util
import re
import platform
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from importlib import metadata


REQUIRED_PACKAGES = ("aiogram", "dotenv", "openai")
MIN_PYTHON = (3, 11)


def preflight_checks(project_root: Path) -> List[str]:
    warnings: List[str] = []
    _check_python_version()
    _check_dependencies()
    warnings.extend(_check_requirements(project_root))
    warnings.extend(_load_env_files(project_root))
    return warnings


def _check_python_version() -> None:
    current = tuple(int(x) for x in platform.python_version_tuple()[:2])
    if current < MIN_PYTHON:
        raise RuntimeError(
            "Требуется Python 3.11+.\n"
            f"Текущая версия: {platform.python_version()}.\n"
            "Установите новую версию Python и перезапустите бота."
        )


def _check_dependencies() -> None:
    missing = [pkg for pkg in REQUIRED_PACKAGES if importlib.util.find_spec(pkg) is None]
    if missing:
        missing_str = ", ".join(missing)
        raise RuntimeError(
            "Не установлены необходимые зависимости: "
            f"{missing_str}\n"
            "Запустите команду: pip install -r requirements.txt"
        )


def _check_requirements(project_root: Path) -> List[str]:
    warnings: List[str] = []
    req_file = project_root / "requirements.txt"
    if not req_file.exists():
        warnings.append("requirements.txt не найден. Проверка версий зависимостей пропущена.")
        return warnings

    for line in req_file.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)\s*(==|>=)?\s*([A-Za-z0-9_.-]+)?$", raw)
        if not m:
            continue
        pkg, op, ver = m.group(1), m.group(2), m.group(3)
        try:
            installed = metadata.version(pkg)
        except metadata.PackageNotFoundError as exc:
            raise RuntimeError(
                f"Зависимость {pkg} не установлена.\n"
                "Запустите: pip install -r requirements.txt"
            ) from exc

        if op == "==" and ver and installed != ver:
            warnings.append(f"{pkg}: установлена версия {installed}, ожидается {ver}.")
        if op == ">=" and ver and installed < ver:
            warnings.append(f"{pkg}: установлена версия {installed}, требуется минимум {ver}.")
    return warnings


def _load_env_files(project_root: Path) -> List[str]:
    warnings: List[str] = []
    root_env = project_root / ".env"
    if root_env.exists():
        load_dotenv(dotenv_path=root_env)
        return warnings

    env_candidates = sorted(project_root.glob("*.env"))
    if len(env_candidates) == 1:
        load_dotenv(dotenv_path=env_candidates[0])
        warnings.append(
            f"Файл .env не найден. Использован {env_candidates[0].name}. "
            "Рекомендуется переименовать его в .env."
        )
        return warnings

    raise RuntimeError(
        "Не найден файл .env с переменными окружения.\n"
        "Создайте .env в корне проекта и добавьте BOT_TOKEN и API-ключ."
    )

