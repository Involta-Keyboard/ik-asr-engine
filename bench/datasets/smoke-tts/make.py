"""Regenerate the synthetic smoke set (macOS `say` + ffmpeg). Run from this folder."""
import json
import subprocess

ITEMS = [
    ("001", "ru", "names", "Завтра встречаемся с Романом в офисе.", ["Романом"], "Milena"),
    ("002", "ru", "names", "Вчера я прочитал интересный роман.", [], "Milena"),
    ("003", "ru", "plain", "Нужно обсудить план проекта. Я подготовлю прототип до конца недели, "
                           "а ты посмотри требования и пришли комментарии.", [], "Milena"),
    ("004", "ru", "numbers", "Встреча перенесена на двадцать пятое декабря в пятнадцать тридцать.", [], "Milena"),
    ("005", "en", "plain", "Please review the pull request on GitHub before Friday.", ["GitHub"], "Samantha"),
    ("006", "en", "names", "Tomorrow I will meet Roman at the office.", ["Roman"], "Samantha"),
]

with open("manifest.jsonl", "w", encoding="utf-8") as f:
    for sid, lang, cat, text, ents, voice in ITEMS:
        aiff, wav = f"audio/{sid}.aiff", f"audio/{sid}.wav"
        subprocess.run(["say", "-v", voice, "-o", aiff, text], check=True)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", aiff,
                        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav], check=True)
        subprocess.run(["rm", aiff], check=True)
        f.write(json.dumps({"id": sid, "audio": wav, "reference": text, "language": lang,
                            "category": cat, "entities": ents}, ensure_ascii=False) + "\n")
