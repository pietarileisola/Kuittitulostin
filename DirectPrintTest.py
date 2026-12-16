import json
import os
import random
import threading
import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox

import win32print
import win32ui
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageWin


WIDTH = 576
MARGIN = 20
FONT_PATH = "C:/Windows/Fonts/consola.ttf"
TITLE_FONT_SIZE = 54
BODY_FONT_SIZE = 30
META_FONT_SIZE = 28
LINE_SPACING = 8
BLOCK_SPACING = 20
BOTTOM_PADDING = 80
FEED_MARK_SIZE = 2
GOOGLE_POLL_SECONDS = 60

APP_DIR = os.path.dirname(os.path.abspath(__file__))
GOOGLE_CREDENTIALS_FILE = os.path.join(APP_DIR, "credentials.json")
GOOGLE_TOKEN_FILE = os.path.join(APP_DIR, "token.json")
PRINTED_TASKS_FILE = os.path.join(APP_DIR, "printed_tasks.json")
APP_SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")
KANJI_DATA_FILE = os.path.join(APP_DIR, "kanji_data.json")
CLONE_WARS_WISDOMS_FILE = os.path.join(APP_DIR, "clone_wars_wisdoms.json")
CLONE_WARS_PRINT_STATE_FILE = os.path.join(APP_DIR, "clone_wars_print_state.json")
CLONE_WARS_LOGO_SHEET_FILE = os.path.join(APP_DIR, "clone_wars_logos.png")
GOOGLE_TASKS_SCOPES = ["https://www.googleapis.com/auth/tasks.readonly"]

CLONE_WARS_LOGO_CENTERS_X = [365, 552, 739, 924, 1109, 1291, 1482, 1667, 1848, 2033]
CLONE_WARS_LOGO_ROWS_Y = [
    (338, 445),
    (559, 666),
    (780, 892),
    (1016, 1124),
    (1231, 1337),
    (1435, 1541),
    (1635, 1743),
    (1841, 1954),
    (2050, 2157),
    (2270, 2380),
    (2492, 2600),
    (2712, 2819),
]

INK_DARK = "#171421"
INK_PANEL = "#241d35"
INK_PANEL_ALT = "#302542"
INK_GREEN = "#b6ff00"
INK_PINK = "#ff2bd6"
INK_ORANGE = "#ff8a00"
INK_CYAN = "#11e7ff"
INK_TEXT = "#f7f3ff"
INK_MUTED = "#b8adc9"
INK_FIELD = "#0f0d18"
INK_BORDER = "#57496d"

CATEGORY_OPTIONS = [
    ("[!]", "Tarkea"),
    ("[i]", "Info"),
    ("[*]", "Idea"),
    ("[ ]", "Tehtava"),
    ("[OK]", "Valmis"),
]


def draw_ink_splat(canvas, x, y, color, scale=1):
    canvas.create_oval(
        x - 28 * scale,
        y - 20 * scale,
        x + 30 * scale,
        y + 24 * scale,
        fill=color,
        outline=color,
    )
    canvas.create_oval(
        x - 45 * scale,
        y - 8 * scale,
        x - 15 * scale,
        y + 22 * scale,
        fill=color,
        outline=color,
    )
    canvas.create_oval(
        x + 10 * scale,
        y - 38 * scale,
        x + 38 * scale,
        y - 8 * scale,
        fill=color,
        outline=color,
    )
    canvas.create_oval(
        x + 28 * scale,
        y + 16 * scale,
        x + 48 * scale,
        y + 36 * scale,
        fill=color,
        outline=color,
    )
    canvas.create_oval(
        x - 10 * scale,
        y + 26 * scale,
        x + 8 * scale,
        y + 44 * scale,
        fill=color,
        outline=color,
    )


def style_entry(widget):
    widget.configure(
        bg=INK_FIELD,
        fg=INK_TEXT,
        insertbackground=INK_GREEN,
        relief=tk.FLAT,
        highlightthickness=2,
        highlightbackground=INK_BORDER,
        highlightcolor=INK_GREEN,
    )


def style_spinbox(widget):
    widget.configure(
        bg=INK_FIELD,
        fg=INK_TEXT,
        buttonbackground=INK_PANEL_ALT,
        insertbackground=INK_GREEN,
        relief=tk.FLAT,
        highlightthickness=2,
        highlightbackground=INK_BORDER,
        highlightcolor=INK_GREEN,
    )


def style_label(widget, muted=False):
    widget.configure(
        bg=widget.master.cget("bg"),
        fg=INK_MUTED if muted else INK_TEXT,
        font=("Consolas", 10, "bold"),
    )


def style_checkbutton(widget):
    widget.configure(
        bg=INK_DARK,
        fg=INK_TEXT,
        activebackground=INK_DARK,
        activeforeground=INK_GREEN,
        selectcolor=INK_PANEL_ALT,
        font=("Consolas", 10, "bold"),
        relief=tk.FLAT,
    )


def load_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def load_kanji_font(size):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/msgothic.ttc", size)
    except OSError:
        return ImageFont.load_default()


def text_size(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def wrap_line(draw, line, font, max_width):
    if not line:
        return [""]

    words = line.split(" ")
    lines = []
    current = ""

    for word in words:
        candidate = word if not current else f"{current} {word}"
        width, _ = text_size(draw, candidate, font)

        if width <= max_width:
            current = candidate
            continue

        if current:
            lines.append(current)
            current = word
        else:
            current = word

        while text_size(draw, current, font)[0] > max_width and len(current) > 1:
            piece = current
            while text_size(draw, piece, font)[0] > max_width and len(piece) > 1:
                piece = piece[:-1]
            lines.append(piece)
            current = current[len(piece):]

    if current:
        lines.append(current)

    return lines


def wrap_text(draw, text, font, max_width):
    wrapped = []

    for raw_line in text.splitlines():
        wrapped.extend(wrap_line(draw, raw_line, font, max_width))

    return wrapped or [""]


def draw_wrapped_text(draw, text, font, y, max_width, x=MARGIN):
    _, line_height = text_size(draw, "Ag", font)
    lines = wrap_text(draw, text, font, max_width)

    for line in lines:
        draw.text((x, y), line, font=font, fill=0)
        y += line_height + LINE_SPACING

    return y


def draw_separator(draw, y):
    draw.line((MARGIN, y, WIDTH - MARGIN, y), fill=0, width=2)
    return y + BLOCK_SPACING


def load_random_clone_logo():
    crop_boxes = [
        (center_x - 78, top_y - 5, center_x + 78, bottom_y + 5)
        for top_y, bottom_y in CLONE_WARS_LOGO_ROWS_Y
        for center_x in CLONE_WARS_LOGO_CENTERS_X
    ]
    try:
        with Image.open(CLONE_WARS_LOGO_SHEET_FILE) as sheet:
            crop = sheet.convert("RGB").crop(random.choice(crop_boxes)).convert("L")
    except OSError:
        return None

    logo = crop.point(lambda value: 0 if value >= 190 else 255)
    bounds = ImageChops.difference(logo, Image.new("L", logo.size, 255)).getbbox()
    return logo.crop(bounds) if bounds else None


def make_receipt_image(receipt):
    title_font = load_font(receipt.get("title_size", TITLE_FONT_SIZE))
    body_font = load_font(receipt.get("body_size", BODY_FONT_SIZE))
    meta_font = load_font(receipt.get("meta_size", META_FONT_SIZE))

    img = Image.new("L", (WIDTH, 3000), 255)
    draw = ImageDraw.Draw(img)
    max_width = WIDTH - 2 * MARGIN
    y = MARGIN

    if receipt["use_category"]:
        category_text = f'{receipt["category_icon"]} {receipt["category_name"]}'
        y = draw_wrapped_text(draw, category_text, meta_font, y, max_width)
        y += 4

    if receipt["use_title"]:
        if y > MARGIN:
            y = draw_separator(draw, y)
        y = draw_wrapped_text(draw, receipt["title"], title_font, y, max_width)
        y += BLOCK_SPACING

    if receipt["use_body"]:
        y = draw_wrapped_text(draw, receipt["body"], body_font, y, max_width)
        y += BLOCK_SPACING

    if receipt["use_deadline"]:
        if y > MARGIN:
            y = draw_separator(draw, y)
        y = draw_wrapped_text(draw, f'Deadline: {receipt["deadline"]}', meta_font, y, max_width)
        y += BLOCK_SPACING

    logo = receipt.get("logo_image")
    if logo is not None:
        logo = logo.convert("L")
        max_logo_width = WIDTH // 2
        max_logo_height = 190
        resampling = getattr(Image, "Resampling", Image)
        logo.thumbnail((max_logo_width, max_logo_height), resampling.LANCZOS)
        y += BLOCK_SPACING
        x = (WIDTH - logo.width) // 2
        img.paste(logo, (x, y))
        y += logo.height + MARGIN

    bottom_padding = max(0, receipt.get("bottom_padding", BOTTOM_PADDING))
    final_height = max(y + MARGIN + bottom_padding, 120)

    if bottom_padding > 0:
        mark_x = WIDTH - MARGIN
        mark_y = final_height - MARGIN
        draw.rectangle(
            (
                mark_x,
                mark_y,
                mark_x + FEED_MARK_SIZE,
                mark_y + FEED_MARK_SIZE,
            ),
            fill=0,
        )

    return img.crop((0, 0, WIDTH, final_height))


def make_kanji_image(entry):
    img = Image.new("L", (WIDTH, 3000), 255)
    draw = ImageDraw.Draw(img)
    title_font = load_kanji_font(34)
    body_font = load_kanji_font(26)
    kanji_font = load_kanji_font(220)
    y = MARGIN

    y = draw_wrapped_text(draw, "KANJIHARJOITUS", title_font, y, WIDTH - 2 * MARGIN, x=MARGIN)
    y = draw_separator(draw, y + 4)

    bbox = draw.textbbox((0, 0), entry["kanji"], font=kanji_font)
    kanji_width = bbox[2] - bbox[0]
    draw.text(((WIDTH - kanji_width) // 2, y), entry["kanji"], font=kanji_font, fill=0)
    y += (bbox[3] - bbox[1]) + 20
    y = draw_separator(draw, y)

    on_readings = ", ".join(entry.get("on_readings", [])) or "-"
    kun_readings = ", ".join(entry.get("kun_readings", [])) or "-"
    meanings = ", ".join(entry.get("meanings", [])) or "-"
    for label, value in (
        ("ON", on_readings),
        ("KUN", kun_readings),
        ("MERKITYS (EN)", meanings),
    ):
        y = draw_wrapped_text(draw, f"{label}: {value}", body_font, y, WIDTH - 2 * MARGIN)
        y += 6

    y = draw_separator(draw, y + 4)
    y = draw_wrapped_text(draw, "ESIMERKKISANAT", title_font, y, WIDTH - 2 * MARGIN)
    y += 4
    for example in entry.get("examples", []):
        word = f"{example['word']} ({example['reading']})"
        y = draw_wrapped_text(draw, word, body_font, y, WIDTH - 2 * MARGIN)
        y = draw_wrapped_text(draw, example["meaning"], load_kanji_font(22), y, WIDTH - 2 * MARGIN, x=MARGIN + 12)
        y += 8

    return img.crop((0, 0, WIDTH, y + MARGIN))


def print_kanji_entry(entry):
    printer_name = win32print.GetDefaultPrinter()
    hdc = win32ui.CreateDC()
    hdc.CreatePrinterDC(printer_name)

    try:
        image = make_kanji_image(entry)
        dib = ImageWin.Dib(image)
        hdc.StartDoc("Kanji practice")
        hdc.StartPage()
        dib.draw(hdc.GetHandleOutput(), (0, 0, image.width, image.height))
        hdc.EndPage()
        hdc.EndDoc()
    finally:
        hdc.DeleteDC()


def print_receipt(receipt):
    printer_name = win32print.GetDefaultPrinter()
    hdc = win32ui.CreateDC()
    hdc.CreatePrinterDC(printer_name)

    try:
        img = make_receipt_image(receipt)
        dib = ImageWin.Dib(img)

        hdc.StartDoc("Receipt")
        hdc.StartPage()
        dib.draw(hdc.GetHandleOutput(), (0, 0, img.width, img.height))
        hdc.EndPage()
        hdc.EndDoc()
    finally:
        hdc.DeleteDC()


def set_widget_state(widget, enabled):
    state = tk.NORMAL if enabled else tk.DISABLED
    widget.configure(state=state)


def load_printed_task_ids():
    if not os.path.exists(PRINTED_TASKS_FILE):
        return set()

    try:
        with open(PRINTED_TASKS_FILE, "r", encoding="utf-8") as file:
            return set(json.load(file))
    except (OSError, json.JSONDecodeError):
        return set()


def save_printed_task_ids(task_ids):
    with open(PRINTED_TASKS_FILE, "w", encoding="utf-8") as file:
        json.dump(sorted(task_ids), file, indent=2)


def clamp_int(value, default, minimum, maximum):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default

    return max(minimum, min(maximum, number))


def load_app_settings():
    defaults = {
        "title_size": TITLE_FONT_SIZE,
        "body_size": BODY_FONT_SIZE,
        "meta_size": META_FONT_SIZE,
        "bottom_padding": BOTTOM_PADDING,
    }

    if not os.path.exists(APP_SETTINGS_FILE):
        return defaults

    try:
        with open(APP_SETTINGS_FILE, "r", encoding="utf-8") as file:
            saved = json.load(file)
    except (OSError, json.JSONDecodeError):
        return defaults

    return {
        "title_size": clamp_int(saved.get("title_size"), TITLE_FONT_SIZE, 24, 96),
        "body_size": clamp_int(saved.get("body_size"), BODY_FONT_SIZE, 18, 72),
        "meta_size": clamp_int(saved.get("meta_size"), META_FONT_SIZE, 18, 72),
        "bottom_padding": clamp_int(saved.get("bottom_padding"), BOTTOM_PADDING, 0, 400),
    }


def save_app_settings(settings):
    with open(APP_SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)


def load_kanji_data():
    with open(KANJI_DATA_FILE, "r", encoding="utf-8") as kanji_file:
        return json.load(kanji_file)


def load_clone_wars_wisdoms():
    try:
        with open(CLONE_WARS_WISDOMS_FILE, "r", encoding="utf-8") as file:
            items = json.load(file)
    except (OSError, json.JSONDecodeError):
        return []

    if not isinstance(items, list):
        return []

    return [
        item
        for item in items
        if isinstance(item, dict) and isinstance(item.get("quote"), str) and item["quote"].strip()
    ]


def load_clone_wars_print_state():
    default_state = {
        "enabled": True,
        "last_printed_date": "",
        "current_quote_date": "",
        "current_quote_index": -1,
        "used_indices": [],
    }
    try:
        with open(CLONE_WARS_PRINT_STATE_FILE, "r", encoding="utf-8") as file:
            saved_state = json.load(file)
    except (OSError, json.JSONDecodeError):
        return default_state

    if not isinstance(saved_state, dict):
        return default_state

    return {
        "enabled": bool(saved_state.get("enabled", True)),
        "last_printed_date": str(saved_state.get("last_printed_date", "")),
        "current_quote_date": str(saved_state.get("current_quote_date", "")),
        "current_quote_index": clamp_int(saved_state.get("current_quote_index"), -1, -1, 1000000),
        "next_index": max(0, clamp_int(saved_state.get("next_index"), 0, 0, 1000000)),
        "used_indices": [
            index
            for index in saved_state.get("used_indices", [])
            if isinstance(index, int) and not isinstance(index, bool) and index >= 0
        ] if isinstance(saved_state.get("used_indices", []), list) else [],
    }


def save_clone_wars_print_state(state):
    with open(CLONE_WARS_PRINT_STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(state, file, ensure_ascii=False, indent=2)


def make_clone_wars_receipt(item):
    settings = load_app_settings()
    return {
        "use_title": False,
        "title": "",
        "use_body": True,
        "body": item["quote"].strip(),
        "use_deadline": False,
        "deadline": "",
        "use_category": False,
        "category_icon": "",
        "category_name": "",
        "logo_image": load_random_clone_logo(),
        "title_size": settings["title_size"],
        "body_size": settings["body_size"],
        "meta_size": settings["meta_size"],
        "bottom_padding": settings["bottom_padding"],
    }


def format_google_due_date(due_value):
    if not due_value:
        return ""

    date_part = due_value.split("T", 1)[0]
    year, month, day = date_part.split("-", 2)
    return f"{day}.{month}.{year}"


def get_google_tasks_service():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError(
            "Google-kirjastot puuttuvat. Asenna ne komennolla: "
            "pip install -r requirements.txt"
        ) from exc

    if not os.path.exists(GOOGLE_CREDENTIALS_FILE):
        raise RuntimeError(
            "credentials.json puuttuu projektikansiosta. Luo OAuth Client ID "
            "Google Cloudissa ja tallenna ladattu tiedosto nimella credentials.json."
        )

    credentials = None
    if os.path.exists(GOOGLE_TOKEN_FILE):
        credentials = Credentials.from_authorized_user_file(
            GOOGLE_TOKEN_FILE,
            GOOGLE_TASKS_SCOPES,
        )

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                GOOGLE_CREDENTIALS_FILE,
                GOOGLE_TASKS_SCOPES,
            )
            credentials = flow.run_local_server(port=0)

        with open(GOOGLE_TOKEN_FILE, "w", encoding="utf-8") as token_file:
            token_file.write(credentials.to_json())

    return build("tasks", "v1", credentials=credentials)


def list_open_google_tasks(service):
    task_items = []
    task_lists = service.tasklists().list(maxResults=100).execute().get("items", [])

    for task_list in task_lists:
        page_token = None

        while True:
            response = (
                service.tasks()
                .list(
                    tasklist=task_list["id"],
                    showCompleted=False,
                    showDeleted=False,
                    showHidden=True,
                    maxResults=100,
                    pageToken=page_token,
                )
                .execute()
            )

            for task in response.get("items", []):
                if task.get("status") == "completed" or task.get("deleted"):
                    continue
                task_items.append(
                    {
                        "id": f'{task_list["id"]}:{task["id"]}',
                        "title": task.get("title", "Nimeton tehtava"),
                        "notes": task.get("notes", ""),
                        "due": format_google_due_date(task.get("due")),
                        "task_list": task_list.get("title", "Google Tasks"),
                    }
                )

            page_token = response.get("nextPageToken")
            if not page_token:
                break

    return task_items


def make_google_task_receipt(task):
    notes = task["notes"].strip()
    due = task["due"].strip()
    settings = load_app_settings()

    return {
        "use_title": True,
        "title": task["title"],
        "use_body": bool(notes),
        "body": notes,
        "use_deadline": bool(due),
        "deadline": due,
        "use_category": True,
        "category_icon": "[ ]",
        "category_name": task["task_list"],
        "title_size": settings["title_size"],
        "body_size": settings["body_size"],
        "meta_size": settings["meta_size"],
        "bottom_padding": settings["bottom_padding"],
    }


def run_google_tasks_monitor(stop_event, update_status):
    update_status("Google Tasks: kaynnistetaan...")

    try:
        service = get_google_tasks_service()
    except Exception as exc:
        update_status(f"Google Tasks ei kaynnistynyt: {exc}")
        return

    update_status("Google Tasks: kuuntelu kaynnissa.")

    while not stop_event.is_set():
        try:
            printed_task_ids = load_printed_task_ids()
            tasks = list_open_google_tasks(service)
            new_tasks = [task for task in tasks if task["id"] not in printed_task_ids]

            if new_tasks:
                update_status(f"Google Tasks: tulostetaan {len(new_tasks)} uutta tehtavaa.")

            for task in new_tasks:
                if stop_event.is_set():
                    break

                print_receipt(make_google_task_receipt(task))
                printed_task_ids.add(task["id"])
                save_printed_task_ids(printed_task_ids)

            if not new_tasks:
                update_status("Google Tasks: ei uusia tehtavia.")
        except Exception as exc:
            update_status(f"Google Tasks virhe: {exc}")

        stop_event.wait(GOOGLE_POLL_SECONDS)


def main():
    daily_wisdoms = load_clone_wars_wisdoms()
    daily_wisdom_state = load_clone_wars_print_state()

    root = tk.Tk()
    root.title("Kuittitulostin")
    root.geometry("680x780")
    root.minsize(560, 680)
    root.configure(bg=INK_DARK)

    header = tk.Canvas(root, height=118, bg=INK_DARK, highlightthickness=0)
    header.pack(fill=tk.X)
    draw_ink_splat(header, 70, 50, INK_GREEN, 1.15)
    draw_ink_splat(header, 590, 52, INK_PINK, 1.05)
    draw_ink_splat(header, 470, 88, INK_CYAN, 0.45)
    header.create_text(
        28,
        38,
        anchor="w",
        text="INK RECEIPT",
        fill=INK_TEXT,
        font=("Consolas", 28, "bold"),
    )
    header.create_text(
        31,
        74,
        anchor="w",
        text="Kuittitulostin",
        fill=INK_GREEN,
        font=("Consolas", 14, "bold"),
    )
    header.create_line(0, 112, 680, 112, fill=INK_PINK, width=4)
    header.create_line(0, 116, 680, 116, fill=INK_GREEN, width=3)

    frame = tk.Frame(root, padx=18, pady=18, bg=INK_DARK)
    frame.pack(fill=tk.BOTH, expand=True)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(2, weight=1)

    hub = tk.Frame(root, padx=34, pady=34, bg=INK_DARK)
    hub.columnconfigure(0, weight=1)
    hub_title = tk.Label(
        hub,
        text="VALITSE TOIMINTO",
        bg=INK_DARK,
        fg=INK_GREEN,
        font=("Consolas", 20, "bold"),
    )
    hub_title.grid(row=0, column=0, sticky="w", pady=(0, 8))
    hub_intro = tk.Label(
        hub,
        text="Mita haluat tulostaa tanaan?",
        bg=INK_DARK,
        fg=INK_MUTED,
        font=("Consolas", 11),
    )
    hub_intro.grid(row=1, column=0, sticky="w", pady=(0, 24))

    def show_todo_view():
        hub.pack_forget()
        frame.pack(fill=tk.BOTH, expand=True)

    todo_card = tk.Button(
        hub,
        text="TEHTAVIEN TULOSTUS\n\nGoogle Tasks -tehtavat ja oma kuittituloste",
        command=show_todo_view,
        anchor="w",
        justify=tk.LEFT,
        bg=INK_PANEL,
        fg=INK_TEXT,
        activebackground=INK_PANEL_ALT,
        activeforeground=INK_GREEN,
        relief=tk.FLAT,
        font=("Consolas", 12, "bold"),
        padx=22,
        pady=20,
        cursor="hand2",
    )
    todo_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))

    kanji_page = tk.Frame(root, padx=24, pady=24, bg=INK_DARK)
    kanji_entries = load_kanji_data()
    kanji_title = tk.Label(
        kanji_page,
        text=f"KANJIT · {len(kanji_entries)} MERKKIA",
        bg=INK_DARK,
        fg=INK_CYAN,
        font=("Consolas", 18, "bold"),
    )
    kanji_title.pack(anchor="w", pady=(0, 8))
    kanji_note = tk.Label(
        kanji_page,
        text="Minna no nihongo I · ryhmitelty oppitunneittain · merkitykset englanniksi · KANJIDIC2 + JMdict (CC BY-SA 4.0)",
        bg=INK_DARK,
        fg=INK_MUTED,
        font=("Consolas", 10),
        justify=tk.LEFT,
        wraplength=620,
    )
    kanji_note.pack(anchor="w", pady=(0, 12))
    kanji_content = tk.Frame(kanji_page, bg=INK_PANEL, padx=14, pady=12)
    kanji_scroll = tk.Scrollbar(kanji_content)
    kanji_scroll.pack(side=tk.RIGHT, fill=tk.Y)
    kanji_list = tk.Text(
        kanji_content,
        wrap=tk.WORD,
        yscrollcommand=kanji_scroll.set,
        bg=INK_PANEL,
        fg=INK_TEXT,
        insertbackground=INK_GREEN,
        relief=tk.FLAT,
        font=("Yu Gothic UI", 16),
        padx=8,
        pady=8,
        state=tk.DISABLED,
    )
    kanji_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    kanji_scroll.configure(command=kanji_list.yview)
    grouped_kanji = {}
    kanji_by_character = {item["kanji"]: item for item in kanji_entries}
    selected_kanji = tk.StringVar(value=kanji_entries[0]["kanji"])
    kanji_print_status = tk.StringVar(value="Klikkaa kanjia listasta ja tulosta se.")
    kanji_tags = {character: f"kanji_{ord(character):x}" for character in kanji_by_character}
    selected_tag = {"name": None}

    def select_kanji(character):
        previous_tag = selected_tag["name"]
        if previous_tag:
            kanji_list.tag_configure(previous_tag, background=INK_PANEL, foreground=INK_TEXT)
        selected_kanji.set(character)
        selected_tag["name"] = kanji_tags[character]
        kanji_list.tag_configure(selected_tag["name"], background=INK_GREEN, foreground=INK_DARK)
        kanji_print_status.set(f"Valittu kanji: {character}")

    for item in kanji_entries:
        grouped_kanji.setdefault(item["lesson"], []).append(item["kanji"])
    kanji_list.configure(state=tk.NORMAL)
    for lesson, characters in grouped_kanji.items():
        kanji_list.insert(tk.END, f"{lesson}\n", "heading")
        kanji_list.insert(tk.END, "  ")
        for character in characters:
            tag = kanji_tags[character]
            kanji_list.insert(tk.END, character, tag)
            kanji_list.tag_bind(
                tag,
                "<Button-1>",
                lambda _event, selected=character: select_kanji(selected),
            )
            kanji_list.tag_bind(tag, "<Enter>", lambda _event: kanji_list.configure(cursor="hand2"))
            kanji_list.tag_bind(tag, "<Leave>", lambda _event: kanji_list.configure(cursor="xterm"))
            kanji_list.insert(tk.END, "  ")
        kanji_list.insert(tk.END, "\n\n")
    kanji_list.tag_configure("heading", foreground=INK_GREEN, font=("Consolas", 11, "bold"))
    kanji_list.configure(state=tk.DISABLED)
    kanji_list.configure(cursor="xterm")
    select_kanji(kanji_entries[0]["kanji"])

    kanji_actions = tk.Frame(kanji_page, bg=INK_DARK)
    kanji_actions.pack(fill=tk.X, pady=(0, 10))
    tk.Label(
        kanji_actions,
        text="Klikkaa kanjia listasta ja tulosta se:",
        bg=INK_DARK,
        fg=INK_TEXT,
        font=("Consolas", 10, "bold"),
    ).pack(side=tk.LEFT, padx=(0, 8))

    def handle_kanji_print():
        entry = kanji_by_character[selected_kanji.get()]
        try:
            print_kanji_entry(entry)
        except Exception as exc:
            kanji_print_status.set("Tulostus epaonnistui.")
            messagebox.showerror("Kanji-tulostus epaonnistui", str(exc))
            return
        kanji_print_status.set(f"Tulostettu kanji: {entry['kanji']}")

    def handle_random_kanji_print():
        selected_kanji.set(random.choice(list(kanji_by_character)))
        handle_kanji_print()

    kanji_print_button = tk.Button(
        kanji_actions,
        text="Tulosta valittu",
        command=handle_kanji_print,
        bg=INK_GREEN,
        fg=INK_DARK,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        font=("Consolas", 10, "bold"),
        padx=12,
        pady=8,
    )
    kanji_print_button.pack(side=tk.LEFT, padx=(0, 8))
    kanji_random_button = tk.Button(
        kanji_actions,
        text="Arvo ja tulosta",
        command=handle_random_kanji_print,
        bg=INK_PANEL_ALT,
        fg=INK_TEXT,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        font=("Consolas", 10, "bold"),
        padx=12,
        pady=8,
    )
    kanji_random_button.pack(side=tk.LEFT)
    kanji_status_label = tk.Label(
        kanji_page,
        textvariable=kanji_print_status,
        bg=INK_DARK,
        fg=INK_MUTED,
        anchor="w",
        font=("Consolas", 9),
    )
    kanji_status_label.pack(fill=tk.X, pady=(0, 8))

    def show_hub():
        kanji_page.pack_forget()
        frame.pack_forget()
        hub.pack(fill=tk.BOTH, expand=True)

    kanji_home_button = tk.Button(
        kanji_page,
        text="Etusivu",
        command=show_hub,
        bg=INK_PANEL_ALT,
        fg=INK_TEXT,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        font=("Consolas", 10, "bold"),
        padx=12,
        pady=8,
    )
    kanji_home_button.pack(anchor="e")
    kanji_content.pack(fill=tk.BOTH, expand=True, pady=(12, 0))

    def show_kanji_page():
        hub.pack_forget()
        kanji_page.pack(fill=tk.BOTH, expand=True)

    kanji_card = tk.Button(
        hub,
        text="KANJIEN KERTAUS\n\n218 Minna no nihongo I -kanjia oppitunneittain",
        command=show_kanji_page,
        anchor="w",
        justify=tk.LEFT,
        bg=INK_PANEL,
        fg=INK_TEXT,
        activebackground=INK_PANEL_ALT,
        activeforeground=INK_CYAN,
        relief=tk.FLAT,
        font=("Consolas", 12, "bold"),
        padx=22,
        pady=20,
        cursor="hand2",
    )
    kanji_card.grid(row=3, column=0, sticky="ew")

    daily_wisdom_frame = tk.Frame(hub, bg=INK_PANEL, padx=16, pady=12)
    daily_wisdom_frame.grid(row=4, column=0, sticky="ew", pady=(16, 0))
    daily_wisdom_enabled = tk.BooleanVar(value=daily_wisdom_state["enabled"])
    daily_wisdom_status = tk.StringVar()
    daily_wisdom_toggle = tk.Checkbutton(
        daily_wisdom_frame,
        text="Tulosta Clone Wars -viisaus paivittain klo 9.00",
        variable=daily_wisdom_enabled,
        bg=INK_PANEL,
        fg=INK_TEXT,
        activebackground=INK_PANEL,
        activeforeground=INK_GREEN,
        selectcolor=INK_PANEL_ALT,
        font=("Consolas", 10, "bold"),
        relief=tk.FLAT,
    )
    daily_wisdom_toggle.pack(anchor="w")
    daily_wisdom_test_button = tk.Button(
        daily_wisdom_frame,
        text="Tulosta paivan lainaus uudelleen",
        command=lambda: print_daily_wisdom_again(),
        bg=INK_PANEL_ALT,
        fg=INK_TEXT,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        font=("Consolas", 9, "bold"),
        padx=10,
        pady=6,
    )
    daily_wisdom_test_button.pack(anchor="w", pady=(6, 0))
    daily_wisdom_status_label = tk.Label(
        daily_wisdom_frame,
        textvariable=daily_wisdom_status,
        bg=INK_PANEL,
        fg=INK_MUTED,
        anchor="w",
        justify=tk.LEFT,
        wraplength=560,
        font=("Consolas", 9),
    )
    daily_wisdom_status_label.pack(fill=tk.X, pady=(4, 0))

    saved_settings = load_app_settings()

    use_title = tk.BooleanVar(value=True)
    use_body = tk.BooleanVar(value=True)
    use_deadline = tk.BooleanVar(value=False)
    use_category = tk.BooleanVar(value=True)
    title_size = tk.IntVar(value=saved_settings["title_size"])
    body_size = tk.IntVar(value=saved_settings["body_size"])
    meta_size = tk.IntVar(value=saved_settings["meta_size"])
    bottom_padding = tk.IntVar(value=saved_settings["bottom_padding"])
    category_var = tk.StringVar(value=f"{CATEGORY_OPTIONS[0][0]} {CATEGORY_OPTIONS[0][1]}")
    status_var = tk.StringVar()
    google_status_var = tk.StringVar(value="Google Tasks: odottaa kaynnistysta.")
    google_stop_event = threading.Event()
    google_thread = None

    def read_current_settings():
        try:
            return {
                "title_size": title_size.get(),
                "body_size": body_size.get(),
                "meta_size": meta_size.get(),
                "bottom_padding": bottom_padding.get(),
            }
        except tk.TclError:
            return None

    def save_current_settings():
        current_settings = read_current_settings()
        if current_settings is not None:
            save_app_settings(current_settings)

    for setting_var in (title_size, body_size, meta_size, bottom_padding):
        setting_var.trace_add("write", lambda *_args: save_current_settings())

    title_entry = tk.Entry(frame, font=("Consolas", 12))
    body_text = tk.Text(frame, wrap=tk.WORD, font=("Consolas", 12), height=10)
    deadline_entry = tk.Entry(frame, font=("Consolas", 12))
    category_menu = tk.OptionMenu(
        frame,
        category_var,
        *[f"{icon} {name}" for icon, name in CATEGORY_OPTIONS],
    )

    style_entry(title_entry)
    style_entry(deadline_entry)
    body_text.configure(
        bg=INK_FIELD,
        fg=INK_TEXT,
        insertbackground=INK_GREEN,
        relief=tk.FLAT,
        highlightthickness=2,
        highlightbackground=INK_BORDER,
        highlightcolor=INK_GREEN,
        padx=10,
        pady=10,
    )
    category_menu.configure(
        bg=INK_PANEL_ALT,
        fg=INK_TEXT,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        highlightthickness=2,
        highlightbackground=INK_BORDER,
        font=("Consolas", 10, "bold"),
    )
    category_menu["menu"].configure(
        bg=INK_PANEL_ALT,
        fg=INK_TEXT,
        activebackground=INK_GREEN,
        activeforeground=INK_DARK,
        font=("Consolas", 10),
    )

    title_entry.insert(0, "Otsikko")
    body_text.insert("1.0", "Kirjoita leipateksti tahan.")
    deadline_entry.insert(0, "pp.kk.vvvv klo 12:00")

    title_toggle = tk.Checkbutton(
        frame,
        text="Otsikko",
        variable=use_title,
        command=lambda: set_widget_state(title_entry, use_title.get()),
    )
    body_toggle = tk.Checkbutton(
        frame,
        text="Leipateksti",
        variable=use_body,
        command=lambda: set_widget_state(body_text, use_body.get()),
    )
    deadline_toggle = tk.Checkbutton(
        frame,
        text="Deadline",
        variable=use_deadline,
        command=lambda: set_widget_state(deadline_entry, use_deadline.get()),
    )
    category_toggle = tk.Checkbutton(
        frame,
        text="Kategoria",
        variable=use_category,
        command=lambda: set_widget_state(category_menu, use_category.get()),
    )

    for toggle in (title_toggle, category_toggle, body_toggle, deadline_toggle):
        style_checkbutton(toggle)

    title_toggle.grid(row=0, column=0, sticky="w", pady=(0, 8))
    title_entry.grid(row=0, column=1, sticky="ew", pady=(0, 8))

    category_toggle.grid(row=1, column=0, sticky="w", pady=(0, 8))
    category_menu.grid(row=1, column=1, sticky="ew", pady=(0, 8))

    body_toggle.grid(row=2, column=0, sticky="nw", pady=(0, 8))
    body_text.grid(row=2, column=1, sticky="nsew", pady=(0, 8))

    deadline_toggle.grid(row=3, column=0, sticky="w", pady=(0, 8))
    deadline_entry.grid(row=3, column=1, sticky="ew", pady=(0, 8))

    sizes_frame = tk.Frame(frame, bg=INK_PANEL, padx=12, pady=10)
    sizes_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(4, 8))

    tk.Label(sizes_frame, text="Tekstikoot").grid(row=0, column=0, sticky="w", padx=(0, 12))

    tk.Label(sizes_frame, text="Otsikko").grid(row=0, column=1, sticky="w")
    title_size_spinbox = tk.Spinbox(
        sizes_frame,
        from_=24,
        to=96,
        width=5,
        textvariable=title_size,
    )
    style_spinbox(title_size_spinbox)
    title_size_spinbox.grid(row=0, column=2, sticky="w", padx=(4, 14))

    tk.Label(sizes_frame, text="Leipateksti").grid(row=0, column=3, sticky="w")
    body_size_spinbox = tk.Spinbox(
        sizes_frame,
        from_=18,
        to=72,
        width=5,
        textvariable=body_size,
    )
    style_spinbox(body_size_spinbox)
    body_size_spinbox.grid(row=0, column=4, sticky="w", padx=(4, 14))

    tk.Label(sizes_frame, text="Muut").grid(row=0, column=5, sticky="w")
    meta_size_spinbox = tk.Spinbox(
        sizes_frame,
        from_=18,
        to=72,
        width=5,
        textvariable=meta_size,
    )
    style_spinbox(meta_size_spinbox)
    meta_size_spinbox.grid(row=0, column=6, sticky="w", padx=(4, 0))

    for index, child in enumerate(sizes_frame.winfo_children()):
        if isinstance(child, tk.Label):
            style_label(child, muted=index != 0)
    sizes_frame.winfo_children()[0].configure(fg=INK_GREEN)

    spacing_frame = tk.Frame(frame, bg=INK_PANEL, padx=12, pady=10)
    spacing_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 8))

    tk.Label(spacing_frame, text="Tyhjaa loppuun").grid(
        row=0,
        column=0,
        sticky="w",
        padx=(0, 12),
    )
    bottom_padding_spinbox = tk.Spinbox(
        spacing_frame,
        from_=0,
        to=400,
        increment=10,
        width=5,
        textvariable=bottom_padding,
    )
    style_spinbox(bottom_padding_spinbox)
    bottom_padding_spinbox.grid(row=0, column=1, sticky="w")
    tk.Label(spacing_frame, text="px").grid(row=0, column=2, sticky="w", padx=(4, 0))

    for index, child in enumerate(spacing_frame.winfo_children()):
        if isinstance(child, tk.Label):
            style_label(child, muted=index != 0)
    spacing_frame.winfo_children()[0].configure(fg=INK_PINK)

    google_frame = tk.Frame(frame, bg=INK_PANEL, padx=12, pady=10)
    google_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(0, 8))
    google_frame.columnconfigure(1, weight=1)

    google_title = tk.Label(google_frame, text="Google Tasks")
    google_title.grid(row=0, column=0, sticky="w", padx=(0, 12))
    style_label(google_title)
    google_title.configure(fg=INK_CYAN)

    google_status_label = tk.Label(
        google_frame,
        textvariable=google_status_var,
        anchor="w",
    )
    google_status_label.grid(row=0, column=1, sticky="ew")
    style_label(google_status_label, muted=True)

    set_widget_state(deadline_entry, use_deadline.get())

    def read_category():
        selected = category_var.get()
        for icon, name in CATEGORY_OPTIONS:
            if selected == f"{icon} {name}":
                return icon, name
        return CATEGORY_OPTIONS[0]

    def read_font_sizes():
        try:
            return title_size.get(), body_size.get(), meta_size.get()
        except tk.TclError:
            messagebox.showwarning(
                "Virheellinen tekstikoko",
                "Tekstikokojen taytyy olla numeroita.",
            )
            return None

    def read_bottom_padding():
        try:
            return bottom_padding.get()
        except tk.TclError:
            messagebox.showwarning(
                "Virheellinen tyhja tila",
                "Lopun tyhjan tilan taytyy olla numero.",
            )
            return None

    def build_receipt():
        category_icon, category_name = read_category()
        font_sizes = read_font_sizes()
        if font_sizes is None:
            return None
        extra_bottom_space = read_bottom_padding()
        if extra_bottom_space is None:
            return None

        title_font_size, body_font_size, meta_font_size = font_sizes
        receipt = {
            "use_title": use_title.get(),
            "title": title_entry.get().strip(),
            "use_body": use_body.get(),
            "body": body_text.get("1.0", tk.END).strip(),
            "use_deadline": use_deadline.get(),
            "deadline": deadline_entry.get().strip(),
            "use_category": use_category.get(),
            "category_icon": category_icon,
            "category_name": category_name,
            "title_size": title_font_size,
            "body_size": body_font_size,
            "meta_size": meta_font_size,
            "bottom_padding": extra_bottom_space,
        }

        missing = []
        if receipt["use_title"] and not receipt["title"]:
            missing.append("otsikko")
        if receipt["use_body"] and not receipt["body"]:
            missing.append("leipateksti")
        if receipt["use_deadline"] and not receipt["deadline"]:
            missing.append("deadline")

        if missing:
            messagebox.showwarning(
                "Tietoja puuttuu",
                "Tayta valitut kentat: " + ", ".join(missing),
            )
            return None

        if not any(
            [
                receipt["use_title"],
                receipt["use_body"],
                receipt["use_deadline"],
                receipt["use_category"],
            ]
        ):
            messagebox.showwarning("Ei tulostettavaa", "Valitse ainakin yksi tulostettava kohta.")
            return None

        return receipt

    def handle_print():
        receipt = build_receipt()
        if receipt is None:
            return

        try:
            save_current_settings()
            printer_name = win32print.GetDefaultPrinter()
            print_receipt(receipt)
        except Exception as exc:
            status_var.set("Tulostus epaonnistui.")
            messagebox.showerror("Tulostus epaonnistui", str(exc))
            return

        status_var.set(f"Tulostettu: {printer_name}")

    def update_google_status(message):
        root.after(0, google_status_var.set, message)

    def start_google_monitor():
        nonlocal google_thread
        if google_thread and google_thread.is_alive():
            return

        google_thread = threading.Thread(
            target=run_google_tasks_monitor,
            args=(google_stop_event, update_google_status),
            daemon=True,
        )
        google_thread.start()

    daily_schedule_after_id = None
    daily_wisdom_thread = None

    def update_daily_wisdom_status(message):
        try:
            root.after(0, daily_wisdom_status.set, message)
        except tk.TclError:
            pass

    def schedule_daily_wisdom():
        nonlocal daily_schedule_after_id
        if daily_schedule_after_id is not None:
            try:
                root.after_cancel(daily_schedule_after_id)
            except tk.TclError:
                pass
            daily_schedule_after_id = None

        if not daily_wisdom_enabled.get():
            return
        if not daily_wisdoms:
            daily_wisdom_status.set(
                "Lisää lainaukset tiedostoon clone_wars_wisdoms.json, jotta automaattitulostus voi alkaa."
            )
            return

        now = datetime.now()
        today = now.date().isoformat()
        state = load_clone_wars_print_state()
        target = now.replace(hour=9, minute=0, second=0, microsecond=0)
        if state["last_printed_date"] == today or now >= target:
            target += timedelta(days=1) if state["last_printed_date"] == today else timedelta(0)
        delay_ms = max(1000, int((target - now).total_seconds() * 1000))
        daily_wisdom_status.set("Seuraava automaattitulostus klo 9.00.")
        daily_schedule_after_id = root.after(delay_ms, print_daily_wisdom)

    def get_today_wisdom_index(state, today):
        current_index = state["current_quote_index"]
        if state["current_quote_date"] == today and 0 <= current_index < len(daily_wisdoms):
            return current_index

        # Migrate the previously saved sequential index if today's quote was already printed.
        if state["last_printed_date"] == today and daily_wisdoms:
            current_index = (state["next_index"] - 1) % len(daily_wisdoms)
            used = {index for index in state["used_indices"] if index < len(daily_wisdoms)}
            used.add(current_index)
            state["used_indices"] = sorted(used)
        else:
            used = {index for index in state["used_indices"] if index < len(daily_wisdoms)}
            available = [index for index in range(len(daily_wisdoms)) if index not in used]
            if not available:
                used.clear()
                available = list(range(len(daily_wisdoms)))
            current_index = random.choice(available)
            used.add(current_index)
            state["used_indices"] = sorted(used)

        state["current_quote_date"] = today
        state["current_quote_index"] = current_index
        save_clone_wars_print_state(state)
        return current_index

    def start_wisdom_print(index, mark_daily_printed):
        nonlocal daily_wisdom_thread
        if daily_wisdom_thread and daily_wisdom_thread.is_alive():
            daily_wisdom_status.set("Tulostus on jo kaynnissa.")
            return

        today = datetime.now().date().isoformat()
        wisdom = daily_wisdoms[index]

        def print_in_background():
            try:
                print_receipt(make_clone_wars_receipt(wisdom))
                if mark_daily_printed:
                    updated_state = load_clone_wars_print_state()
                    updated_state["last_printed_date"] = today
                    save_clone_wars_print_state(updated_state)
                    root.after(0, daily_wisdom_status.set, "Paivan viisaus tulostettu.")
                    root.after(0, schedule_daily_wisdom)
                else:
                    root.after(0, daily_wisdom_status.set, "Paivan lainaus tulostettu uudelleen.")
                    root.after(0, schedule_daily_wisdom)
            except Exception as exc:
                try:
                    root.after(0, daily_wisdom_status.set, f"Tulostus epaonnistui: {exc}")
                    if mark_daily_printed:
                        root.after(300000, print_daily_wisdom)
                except tk.TclError:
                    pass

        daily_wisdom_status.set(
            "Tulostetaan paivan Clone Wars -viisautta..."
            if mark_daily_printed
            else "Tulostetaan paivan lainaus uudelleen..."
        )
        daily_wisdom_thread = threading.Thread(target=print_in_background, daemon=True)
        daily_wisdom_thread.start()

    def print_daily_wisdom():
        nonlocal daily_schedule_after_id
        daily_schedule_after_id = None
        if not daily_wisdom_enabled.get() or not daily_wisdoms:
            return

        today = datetime.now().date().isoformat()
        state = load_clone_wars_print_state()
        if state["last_printed_date"] == today:
            schedule_daily_wisdom()
            return
        index = get_today_wisdom_index(state, today)
        start_wisdom_print(index, mark_daily_printed=True)

    def print_daily_wisdom_again():
        if not daily_wisdoms:
            daily_wisdom_status.set("Lainauslista puuttuu.")
            return
        today = datetime.now().date().isoformat()
        state = load_clone_wars_print_state()
        index = get_today_wisdom_index(state, today)
        start_wisdom_print(index, mark_daily_printed=False)

    def toggle_daily_wisdom():
        state = load_clone_wars_print_state()
        state["enabled"] = daily_wisdom_enabled.get()
        save_clone_wars_print_state(state)
        if daily_wisdom_enabled.get():
            schedule_daily_wisdom()
        else:
            daily_wisdom_status.set("Paivittainen tulostus on pois kaytosta.")

    daily_wisdom_toggle.configure(command=toggle_daily_wisdom)

    def on_close():
        save_current_settings()
        google_stop_event.set()
        root.destroy()

    controls = tk.Frame(frame, bg=INK_DARK)
    controls.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(10, 0))
    controls.columnconfigure(0, weight=1)

    home_button = tk.Button(
        controls,
        text="Etusivu",
        command=lambda: (frame.pack_forget(), hub.pack(fill=tk.BOTH, expand=True)),
        bg=INK_PANEL_ALT,
        fg=INK_TEXT,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        font=("Consolas", 10, "bold"),
        padx=12,
        pady=8,
    )
    home_button.grid(row=0, column=1, sticky="e", padx=(0, 10))

    status_label = tk.Label(controls, textvariable=status_var, anchor="w")
    status_label.configure(
        bg=INK_DARK,
        fg=INK_MUTED,
        font=("Consolas", 10, "bold"),
    )
    status_label.grid(row=0, column=0, sticky="ew")

    print_button = tk.Button(controls, text="Tulosta", command=handle_print, width=14)
    print_button.configure(
        bg=INK_GREEN,
        fg=INK_DARK,
        activebackground=INK_PINK,
        activeforeground=INK_TEXT,
        relief=tk.FLAT,
        font=("Consolas", 12, "bold"),
        padx=12,
        pady=8,
    )
    print_button.grid(row=0, column=2, sticky="e")

    title_entry.focus_set()
    frame.pack_forget()
    hub.pack(fill=tk.BOTH, expand=True)
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.after(1000, start_google_monitor)
    root.after(1200, schedule_daily_wisdom)
    root.mainloop()


if __name__ == "__main__":
    main()
