import os
from fastapi import FastAPI, UploadFile, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from github import Github

# ===================== Настройки =====================
GITHUB_TOKEN = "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"  # Вставь сюда свой токен
GITHUB_ORG = None  # None для личного аккаунта, или имя организации
TEMPLATE_DIR = "template"  # Папка с твоим шаблоном index.html
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ===================== FastAPI =====================
app = FastAPI()

# Раздаём статические файлы (если нужны для фронтенда)
app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")

# Главная страница → upload.html
@app.get("/")
def root():
    return FileResponse(os.path.join(BASE_DIR, "upload.html"))

# ===================== Загрузка файлов =====================
@app.post("/upload")
async def upload(photo: UploadFile, music: UploadFile):
    try:
        # ====== Сохраняем временно файлы ======
        temp_photo = os.path.join(BASE_DIR, "temp_photo.jpg")
        temp_music = os.path.join(BASE_DIR, "temp_music.mp3")

        with open(temp_photo, "wb") as f:
            f.write(await photo.read())
        with open(temp_music, "wb") as f:
            f.write(await music.read())

        # ====== Создание нового репозитория на GitHub ======
        g = Github(GITHUB_TOKEN)

        if GITHUB_ORG:
            user_or_org = g.get_organization(GITHUB_ORG)
        else:
            user_or_org = g.get_user()

        repo_name = f"site-{photo.filename.split('.')[0]}-{os.urandom(2).hex()}"
        repo = user_or_org.create_repo(repo_name)

        # ====== Копируем шаблон в репозиторий ======
        template_path = os.path.join(BASE_DIR, TEMPLATE_DIR, "index.html")
        with open(template_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Здесь можно заменить пути к файлам в шаблоне
        content = content.replace("assets/photo.jpg", photo.filename)
        content = content.replace("assets/music.mp3", music.filename)

        # Загружаем index.html
        repo.create_file("index.html", "Initial commit", content)

        # Загружаем фото и музыку
        with open(temp_photo, "rb") as f:
            repo.create_file(photo.filename, "Add photo", f.read())
        with open(temp_music, "rb") as f:
            repo.create_file(music.filename, "Add music", f.read())

        # Ссылка на GitHub Pages
        url = f"https://{repo.owner.login}.github.io/{repo.name}/"

        # ====== Удаляем временные файлы ======
        os.remove(temp_photo)
        os.remove(temp_music)

        return JSONResponse({"success": True, "url": url})

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)})
