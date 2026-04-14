from dataclasses import dataclass
import logging

from aiogram import F, Router, types
from aiogram.filters import CommandStart
from aiogram.types import (
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.services.ai_usecase_service import AIUseCaseService
from app.services.export_service import ExportService
from app.services.session_context_service import SessionContextService
from app.services.smm_service import SMMService
from app.storage.sqlite_repo import SQLiteSessionRepository

router = Router()


@dataclass
class UserFlowState:
    state: str = ""
    mode: str = ""
    topic: str = ""
    setup_data: dict[str, str] | None = None


_FLOW_STATE: dict[int, UserFlowState] = {}


def _main_reply_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Новая задача"), KeyboardButton(text="Продолжить сессию")],
            [KeyboardButton(text="Контент-план (7 дней)"), KeyboardButton(text="Хэштеги")],
            [KeyboardButton(text="Рубрики"), KeyboardButton(text="Настройки")],
            [KeyboardButton(text="О работе ИИ"), KeyboardButton(text="Перезапуск /start")],
        ],
        resize_keyboard=True,
    )


def _task_choice_inline_menu(prefix: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Идеи", callback_data=f"{prefix}:ideas")],
            [InlineKeyboardButton(text="Рубрики", callback_data=f"{prefix}:rubrics")],
            [InlineKeyboardButton(text="Хэштеги", callback_data=f"{prefix}:hashtags")],
            [InlineKeyboardButton(text="Контент-план 7 дней", callback_data=f"{prefix}:week_plan")],
            [InlineKeyboardButton(text="Улучшить текст", callback_data=f"{prefix}:rewrite")],
            [InlineKeyboardButton(text="Свой запрос", callback_data=f"{prefix}:general")],
            [InlineKeyboardButton(text="Назад", callback_data="nav:menu")],
        ]
    )


def _settings_inline_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Setup профиль", callback_data="settings:setup:start")],
            [InlineKeyboardButton(text="Tone", callback_data="settings:tone")],
            [InlineKeyboardButton(text="Язык", callback_data="settings:lang")],
            [InlineKeyboardButton(text="В меню", callback_data="nav:menu")],
        ]
    )


def _tone_inline_menu(prefix: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="экспертный", callback_data=f"{prefix}:экспертный")],
            [InlineKeyboardButton(text="дружелюбный", callback_data=f"{prefix}:дружелюбный")],
            [InlineKeyboardButton(text="продающий", callback_data=f"{prefix}:продающий")],
            [InlineKeyboardButton(text="Назад", callback_data="settings:back")],
        ]
    )


def _lang_inline_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="RU", callback_data="settings:lang:ru")],
            [InlineKeyboardButton(text="EN", callback_data="settings:lang:en")],
            [InlineKeyboardButton(text="Назад", callback_data="settings:back")],
        ]
    )


def _setup_lang_inline_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="RU", callback_data="setup:lang:ru")],
            [InlineKeyboardButton(text="EN", callback_data="setup:lang:en")],
        ]
    )


def _platform_inline_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Telegram", callback_data="setup:platform:telegram")],
            [InlineKeyboardButton(text="Instagram", callback_data="setup:platform:instagram")],
            [InlineKeyboardButton(text="VK", callback_data="setup:platform:vk")],
            [InlineKeyboardButton(text="YouTube Shorts", callback_data="setup:platform:youtube_shorts")],
            [InlineKeyboardButton(text="MAX", callback_data="setup:platform:max")],
        ]
    )


def _frequency_inline_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="ежедневно", callback_data="setup:frequency:ежедневно")],
            [InlineKeyboardButton(text="3 раза в неделю", callback_data="setup:frequency:3 раза в неделю")],
            [InlineKeyboardButton(text="1 раз в неделю", callback_data="setup:frequency:1 раз в неделю")],
            [InlineKeyboardButton(text="custom", callback_data="setup:frequency:custom")],
        ]
    )


@router.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    await message.answer(
        "Привет. Я AI Copilot для SMM.\n"
        "Начните с настройки профиля бренда: нажмите «Настройки» -> «Setup профиль».",
        reply_markup=_main_reply_menu(),
    )


@router.message(F.text == "Перезапуск /start")
async def restart_start(message: types.Message) -> None:
    await cmd_start(message)


async def _save_profile(
    user_id: int,
    chat_id: int,
    smm_service: SMMService,
    repo: SQLiteSessionRepository,
    profile: dict[str, str],
) -> None:
    await repo.set_user_profile(user_id, chat_id, profile)
    await repo.set_profile_prompt(user_id, chat_id, smm_service.build_profile_prompt(profile["tone"]))


@router.message(F.text == "Настройки")
async def open_settings(message: types.Message) -> None:
    await message.answer("Настройки профиля:", reply_markup=_settings_inline_menu())


@router.message(F.text == "Новая задача")
async def new_task(message: types.Message) -> None:
    if message.from_user is None:
        return
    _FLOW_STATE[message.from_user.id] = UserFlowState(state="", mode="", setup_data={})
    await message.answer(
        "Выберите тип новой задачи:",
        reply_markup=_task_choice_inline_menu("task:new"),
    )


@router.message(F.text == "Продолжить сессию")
async def continue_session(message: types.Message) -> None:
    if message.from_user is None:
        return
    _FLOW_STATE[message.from_user.id] = UserFlowState(state="", mode="", setup_data={})
    await message.answer(
        "Выберите, что продолжить:",
        reply_markup=_task_choice_inline_menu("task:continue"),
    )


@router.message(F.text == "Хэштеги")
async def hashtags_flow(message: types.Message) -> None:
    if message.from_user is None:
        return
    _FLOW_STATE[message.from_user.id] = UserFlowState(state="await_topic", mode="hashtags", setup_data={})
    await message.answer(
        "Введи тему для хэштегов (или отправь '-' чтобы взять тему из setup).",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="Назад", callback_data="nav:menu")]]
        ),
    )


@router.message(F.text == "Рубрики")
async def rubrics_flow(message: types.Message) -> None:
    if message.from_user is None:
        return
    _FLOW_STATE[message.from_user.id] = UserFlowState(state="await_topic", mode="rubrics", setup_data={})
    await message.answer(
        "Введи тему для рубрик (или отправь '-' чтобы взять тему из setup).",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="Назад", callback_data="nav:menu")]]
        ),
    )


@router.message(F.text == "Контент-план (7 дней)")
async def content_plan_flow(message: types.Message) -> None:
    if message.from_user is None:
        return
    _FLOW_STATE[message.from_user.id] = UserFlowState(state="await_topic", mode="week_plan", setup_data={})
    await message.answer(
        "Введи тему для недельного контент-плана (или '-' для темы из setup).",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="Назад", callback_data="nav:menu")]]
        ),
    )


@router.message(F.text == "О работе ИИ")
async def ai_about(
    message: types.Message,
    context_service: SessionContextService,
) -> None:
    if message.from_user is None:
        return
    text = await context_service.build_ai_transparency(message.from_user.id, message.chat.id)
    await message.answer(text, reply_markup=_main_reply_menu())


@router.callback_query(F.data.startswith("settings:"))
async def settings_callbacks(
    call: types.CallbackQuery,
    smm_service: SMMService,
    session_repo: SQLiteSessionRepository,
) -> None:
    if call.message is None or call.data is None or call.from_user is None:
        await call.answer()
        return
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    parts = call.data.split(":")
    action = parts[1] if len(parts) > 1 else ""

    if action == "back":
        await call.message.answer("Настройки:", reply_markup=_settings_inline_menu())
    elif action == "setup" and len(parts) > 2 and parts[2] == "start":
        _FLOW_STATE[user_id] = UserFlowState(state="setup_niche", setup_data={})
        await call.message.answer("Setup шаг 1/8. Введите нишу.")
    elif action == "tone" and len(parts) == 2:
        await call.message.answer("Выберите tone:", reply_markup=_tone_inline_menu("settings:tone"))
    elif action == "tone" and len(parts) == 3:
        tone = parts[2]
        profile = await session_repo.get_user_profile(user_id, chat_id)
        profile["tone"] = tone
        await _save_profile(user_id, chat_id, smm_service, session_repo, profile)
        await call.message.answer(f"Tone сохранен: {tone}", reply_markup=_settings_inline_menu())
    elif action == "lang" and len(parts) == 2:
        await call.message.answer("Выберите язык:", reply_markup=_lang_inline_menu())
    elif action == "lang" and len(parts) == 3:
        lang = parts[2]
        profile = await session_repo.get_user_profile(user_id, chat_id)
        profile["language"] = lang
        await session_repo.set_user_profile(user_id, chat_id, profile)
        await call.message.answer(f"Язык сохранен: {lang.upper()}", reply_markup=_settings_inline_menu())
    await call.answer()


@router.callback_query(F.data.startswith("setup:"))
async def setup_callbacks(
    call: types.CallbackQuery,
    smm_service: SMMService,
    session_repo: SQLiteSessionRepository,
) -> None:
    if call.message is None or call.data is None or call.from_user is None:
        await call.answer()
        return
    user_id = call.from_user.id
    parts = call.data.split(":")
    if user_id not in _FLOW_STATE:
        _FLOW_STATE[user_id] = UserFlowState(state="setup_niche", setup_data={})
    flow = _FLOW_STATE[user_id]
    if flow.setup_data is None:
        flow.setup_data = {}

    if parts[1] == "platform" and len(parts) == 3:
        flow.setup_data["platform"] = parts[2]
        flow.state = "setup_frequency"
        await call.message.answer("Setup шаг 5/8. Выбери частоту:", reply_markup=_frequency_inline_menu())
    elif parts[1] == "frequency" and len(parts) == 3:
        value = parts[2]
        if value == "custom":
            flow.state = "setup_frequency_custom"
            await call.message.answer("Setup шаг 5/8. Введите свою частоту текстом.")
        else:
            flow.setup_data["frequency"] = value
            flow.state = "setup_tone"
            await call.message.answer(
                "Setup шаг 6/8. Выбери tone:",
                reply_markup=_tone_inline_menu("setup:tone"),
            )
    elif parts[1] == "tone" and len(parts) == 3:
        flow.setup_data["tone"] = parts[2]
        flow.state = "setup_lang"
        await call.message.answer("Setup шаг 7/8. Выберите язык:", reply_markup=_setup_lang_inline_menu())
    elif parts[1] == "lang" and len(parts) == 3:
        flow.setup_data["language"] = parts[2]
        flow.state = "setup_confirm"
        preview = (
            "Setup шаг 8/8. Подтверждение:\n"
            f"- Ниша: {flow.setup_data.get('niche', '')}\n"
            f"- ЦА: {flow.setup_data.get('audience', '')}\n"
            f"- Оффер: {flow.setup_data.get('offer', '')}\n"
            f"- Площадка: {flow.setup_data.get('platform', 'telegram')}\n"
            f"- Частота: {flow.setup_data.get('frequency', 'ежедневно')}\n"
            f"- Tone: {flow.setup_data.get('tone', 'экспертный')}\n"
            f"- Язык: {flow.setup_data.get('language', 'ru')}\n"
        )
        await call.message.answer(
            preview,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="Сохранить", callback_data="setup:confirm:save")],
                    [InlineKeyboardButton(text="Изменить", callback_data="settings:setup:start")],
                ]
            ),
        )
    elif parts[1] == "confirm" and len(parts) == 3 and parts[2] == "save":
        profile = {
            "niche": flow.setup_data.get("niche", ""),
            "audience": flow.setup_data.get("audience", ""),
            "offer": flow.setup_data.get("offer", ""),
            "platform": flow.setup_data.get("platform", "telegram"),
            "frequency": flow.setup_data.get("frequency", "ежедневно"),
            "tone": flow.setup_data.get("tone", "экспертный"),
            "language": flow.setup_data.get("language", "ru"),
        }
        await _save_profile(user_id, call.message.chat.id, smm_service, session_repo, profile)
        _FLOW_STATE.pop(user_id, None)
        await call.message.answer("Setup завершен. Профиль сохранен.", reply_markup=_main_reply_menu())
    await call.answer()


@router.callback_query(F.data == "nav:menu")
async def back_to_menu(call: types.CallbackQuery) -> None:
    if call.message is not None:
        await call.message.answer("Главное меню:", reply_markup=_main_reply_menu())
    await call.answer()


@router.callback_query(F.data.startswith("task:"))
async def task_choice_callbacks(call: types.CallbackQuery) -> None:
    if call.message is None or call.data is None or call.from_user is None:
        await call.answer()
        return
    user_id = call.from_user.id
    parts = call.data.split(":")
    if len(parts) < 3:
        await call.answer()
        return
    mode = parts[2]
    flow = UserFlowState(setup_data={})
    if mode in {"ideas", "rubrics", "hashtags", "week_plan"}:
        flow.state = "await_topic"
        flow.mode = "week_plan" if mode == "week_plan" else mode
        _FLOW_STATE[user_id] = flow
        await call.message.answer("Введите тему или '-' для темы из setup.")
    elif mode == "rewrite":
        flow.state = "await_rewrite"
        flow.mode = "rewrite"
        _FLOW_STATE[user_id] = flow
        await call.message.answer("Отправьте текст для улучшения.")
    else:
        flow.state = "await_new_task"
        flow.mode = "general"
        _FLOW_STATE[user_id] = flow
        await call.message.answer("Опишите задачу в свободной форме.")
    await call.answer()


@router.message(F.text & ~F.text.startswith("/"))
async def text_flow_router(
    message: types.Message,
    ai_usecase_service: AIUseCaseService,
    export_service: ExportService,
) -> None:
    if message.from_user is None:
        return
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = (message.text or "").strip()
    flow = _FLOW_STATE.get(user_id, UserFlowState(setup_data={}))
    if flow.setup_data is None:
        flow.setup_data = {}

    # Setup wizard
    if flow.state == "setup_niche":
        flow.setup_data["niche"] = text
        flow.state = "setup_audience"
        _FLOW_STATE[user_id] = flow
        await message.answer("Setup шаг 2/8. Введите целевую аудиторию.")
        return
    if flow.state == "setup_audience":
        flow.setup_data["audience"] = text
        flow.state = "setup_offer"
        _FLOW_STATE[user_id] = flow
        await message.answer("Setup шаг 3/8. Введите оффер/продукт.")
        return
    if flow.state == "setup_offer":
        flow.setup_data["offer"] = text
        flow.state = "setup_platform"
        _FLOW_STATE[user_id] = flow
        await message.answer("Setup шаг 4/8. Выбери площадку:", reply_markup=_platform_inline_menu())
        return
    if flow.state == "setup_frequency_custom":
        flow.setup_data["frequency"] = text
        flow.state = "setup_tone"
        _FLOW_STATE[user_id] = flow
        await message.answer("Setup шаг 6/8. Выбери tone:", reply_markup=_tone_inline_menu("setup:tone"))
        return

    # AI scenarios
    if flow.state == "await_topic" and flow.mode in {"hashtags", "rubrics", "week_plan"}:
        topic = None if text == "-" else text
        thinking = await message.answer("Генерирую...")
        try:
            if flow.mode == "hashtags":
                answer = await ai_usecase_service.generate_hashtags(user_id, chat_id, topic)
            elif flow.mode == "rubrics":
                answer = await ai_usecase_service.generate_rubrics(user_id, chat_id, topic)
            else:
                answer = await ai_usecase_service.build_week_plan(user_id, chat_id, topic)
                md_path, txt_path = export_service.export_week_plan_text(user_id, answer)
                await message.answer_document(FSInputFile(md_path))
                await message.answer_document(FSInputFile(txt_path))
            await thinking.edit_text(
                answer,
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[[InlineKeyboardButton(text="Назад в меню", callback_data="nav:menu")]]
                ),
            )
        except Exception as exc:
            logging.exception(
                "ai_mode_failed user_id=%s chat_id=%s mode=%s topic=%r error=%s",
                user_id,
                chat_id,
                flow.mode,
                topic,
                repr(exc),
            )
            await thinking.edit_text(
                f"Не удалось получить ответ от AI ({type(exc).__name__}). Попробуйте позже."
            )
        _FLOW_STATE.pop(user_id, None)
        return

    if flow.state == "await_new_task":
        thinking = await message.answer("Думаю...")
        try:
            answer = await ai_usecase_service.continue_session(user_id, chat_id, text)
            await thinking.edit_text(
                answer,
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[[InlineKeyboardButton(text="Назад в меню", callback_data="nav:menu")]]
                ),
            )
        except Exception as exc:
            logging.exception(
                "ai_new_task_failed user_id=%s chat_id=%s error=%s",
                user_id,
                chat_id,
                repr(exc),
            )
            await thinking.edit_text(f"Ошибка AI ({type(exc).__name__}). Повторите позже.")
        _FLOW_STATE.pop(user_id, None)
        return

    if flow.state == "await_rewrite":
        thinking = await message.answer("Переписываю...")
        try:
            answer = await ai_usecase_service.rewrite_content(user_id, chat_id, text)
            await thinking.edit_text(
                answer,
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[[InlineKeyboardButton(text="Назад в меню", callback_data="nav:menu")]]
                ),
            )
        except Exception as exc:
            logging.exception(
                "ai_rewrite_failed user_id=%s chat_id=%s error=%s",
                user_id,
                chat_id,
                repr(exc),
            )
            await thinking.edit_text(f"Ошибка AI ({type(exc).__name__}). Повторите позже.")
        _FLOW_STATE.pop(user_id, None)
        return

