# Исследование: лицензии и возможности (2026-11-30)

Пять отчётов по вопросам ТЗ v0.3 (p.11, p.15, p.16, p.17 этап 0, p.18 «Лицензия / данные»). Это инженерный разбор первоисточников, а не юридическое заключение: места, где нужен юрист, помечены в отчётах. Непроверенное помечено там же.

| № | Тема | Отчёт |
|---|---|---|
| 01 | Лицензия FUTO Keyboard, её история, зависимости, FUTO baseline (Q4) | [01-futo-license.md](01-futo-license.md) |
| 02 | Альтернативные основы IME | [02-ime-bases.md](02-ime-bases.md) |
| 03 | Лицензии весов ASR и рантаймов | [03-asr-licenses.md](03-asr-licenses.md) |
| 04 | Возможности на устройстве: streaming, n-best, hotwords, NPU (Q6, Q7) | [04-asr-capabilities.md](04-asr-capabilities.md) |
| 05 | Словари, буфер обмена, Google Play / RuStore, 152-ФЗ, датасеты | [05-dictionaries-privacy-stores.md](05-dictionaries-privacy-stores.md) |

## Главный вывод

**Цель продукта (личная или коммерческая) решает всё, и FUTO для коммерции закрыт.** Source First License 1.1-kb разрешает менять код только «without any anticipated commercial application» и распространять только бесплатно; удалять платёжный экран FUTO нельзя. Работа по заказу клиента — уже коммерческая цель, так что даже PoC этапа 0 на модифицированном FUTO нарушает лицензию. Старые коммиты FUTO дают меньше прав, а не больше; Apache-2.0 — только чистый AOSP-код (01).

Всё остальное в стеке коммерцию допускает: веса ASR и рантаймы под MIT / Apache-2.0 / CC-BY-4.0 (03), для IME есть Apache-основы (02), для словарей — чистый набор (05).

## Вердикты по направлениям

| Вопрос | Вердикт | Отчёт |
|---|---|---|
| Основа IME, коммерция | Форк **Simple Keyboard** (rkkr, Apache-2.0; урезанный LatinIME: ряд цифр, ЙЦУКЕН, без свайпа и подсказок; живой) — 1–2 нед. Запасной путь: свой IME с нуля на Apache-коде LatinIME — 2–4 нед. + 1–2. FlorisBoard/AnySoftKeyboard юридически годятся, но дороже. GPL-проекты (HeliBoard, OpenBoard, Fossify, Sayboard) исключены. Оценки экспертные. | 02, 01 |
| Основа IME, личная цель | Форк FUTO допустим с лицензией, пометкой о модификации и платёжным экраном FUTO; но Simple Keyboard проще и в этом случае. | 01, 02 |
| FUTO как baseline (Q4) | Штатный FUTO без модификаций можно использовать для сравнения. Голос: whisper.cpp + ACFT-finetune Whisper q8_0; для RU — Multilingual-74 = `base_acft_q8_0.bin` (sha256 `e44f352c…6efc4`, HF `futo-org/acft-whisper-base@fdd4cc9a`), верхняя планка — `small_acft_q8_0.bin`. Клавиатура `0.1.30` = `0246cbe2`. Веса ACFT — Apache-2.0. | 01 |
| Лицензии весов ASR | GigaAM v3 — MIT; Whisper и CT2-конвертации — MIT; T-one, Vosk — Apache-2.0; Parakeet v2/v3 — CC-BY-4.0 (атрибуция NVIDIA, пометка «изменено: ONNX/int8», не шифровать веса). Некоммерческих лицензий в реестре нет. | 03 |
| Рантаймы | sherpa-onnx, kaldi-native-fbank — Apache-2.0; onnxruntime, onnx-asr, CTranslate2, faster-whisper, whisper.cpp — MIT. В APK: экран лицензий + `ThirdPartyNotices.txt` onnxruntime. | 03 |
| **Телеметрия ONNX Runtime** | Официальные сборки шлют 1DS-телеметрию по умолчанию, в т.ч. Linux и Android (проверено по `Privacy.md` в образе стенда, ORT 1.32.0). Стенд: `ORT_DISABLE_TELEMETRY=1` — сделано. APK: собирать ORT с `--no_telemetry` или проверить сборку, которую несёт sherpa-onnx. | 03 |
| NPU Qualcomm (QNN) | Библиотеки QNN проприетарные, право класть их в APK не подтверждено → юрист. До тех пор CPU int8. | 03, 04 |
| n-best (источник подсказок №01) | Ни один выпущенный рантайм не отдаёт n-best для наших моделей. В sherpa-onnx открыт PR #3859 (NeMo-декодер, т.е. GigaAM и Parakeet; только Python). | 04 |
| Hotwords | GigaAM RNNT и Parakeet TDT в sherpa-onnx ≥ 2.0.2 с `modified_beam_search`; для BPE-моделей нужен `bpe.vocab`. Для CTC нет. | 04 |
| Новый кандидат | **GigaAM v4** (по данным агента — 2026-11, MIT, RU+EN одной моделью, заявлен streaming, export sherpa-onnx от 2026-11-28 только offline). Нами ещё не проверен. | 04 |
| Q6 — следующий бэкенд стенда | sherpa-onnx 2.0.3: GigaAM v4 e2e RNNT → GigaAM v3 e2e → Parakeet v3; greedy и beam+hotwords; затем сборка из PR #3859 и замер прироста top-5/oracle. | 04 |
| Q7 — модель ранжирования | Без LLM: классический ранжировщик (<1 мс), регистр и пунктуацию дают e2e-головы; при нужде rubert-tiny2 (MIT). Qwen 0.5B — только в фоне после финализации. | 04 |
| Xiaomi 17 | Snapdragon 8 Elite Gen 5, 12 ГБ, Android 16. Реалистичный путь — CPU int8. Whisper turbo в бюджет ≤1 с не укладывается. 10 пунктов проверяются только на устройстве. | 04 |
| Словари | Можно в закрытый APK: SCOWL/Hunspell en_US, частоты AOSP, Hunspell ru_RU (Лебедев, BSD-3), Sharoff (CC BY), russiannames (BSD-3), `android.icu.Transliterator`. OpenCorpora — CC BY-SA: производный словарь придётся публиковать (код остаётся закрытым). Избегать: wordfreq, FrequencyWords, Kelly, Зализняк/gramdict, AOT-Hunspell (LGPL), словари HeliBoard. | 05 |
| Буфер обмена, микрофон | Android 10+: буфер читает только приложение в фокусе и IME по умолчанию; клипы с `EXTRA_IS_SENSITIVE` не сохранять. `RECORD_AUDIO` из IME — через прозрачную Activity-трамплин. | 05 |
| Магазины | Google Play: политика конфиденциальности обязательна; данные, не покидающие устройство, в Data safety не раскрываются; с 31.08.2026 target API 36. Не ставить сторонних SDK аналитики. RuStore: правила прочитаны не полностью. | 05 |
| Голоса для набора v1 (Q3) | Голос — персональные данные (не биометрия, если не опознаём диктора → распознавание диктора не делаем). Отдельное письменное согласие каждого. Первичная запись данных граждан РФ — в базу в РФ, поэтому **аудио не в GitLab/GitHub**, в git — только манифест и sha256. Уведомление РКН — юрист. | 05 |
| Публичные наборы для бенча | SOVA (CC BY 4.0), Russian LibriSpeech, Common Voice ru (CC0, не идентифицировать говорящих) — можно; Golos — CC BY-SA с условиями Сбера; OpenSTT — NC, только внутренний замер. | 05 |

## Что сделано по итогам

- Стенд: `ORT_DISABLE_TELEMETRY=1` в образе `ik-engine` и в `ik_engine/__init__.py` (до импорта onnxruntime), тест `tests/test_privacy.py`.
- Открытые вопросы владельцу (приватные документы, спросить владельца): Q3, Q4, Q6, Q7, Q11 обновлены по результатам; добавлены Q15–Q19.

## Следующие шаги (без решения владельца не начинаю только то, что помечено)

1. В `models.yaml` добавить поля `license`, `license_url`, `upstream`, `revision` (пины по sha; репозиторий turbo-конвертации сменил владельца) — из них потом собирается экран лицензий.
2. Бэкенд sherpa-onnx на стенде и GigaAM v4 в реестр (Q6).
3. FUTO baseline: `base_acft_q8_0.bin` и `small_acft_q8_0.bin` через whisper.cpp в реестр как точка отсчёта.
4. **Владелец:** цель продукта (Q11) → выбор основы IME (Q15); где хранить голоса (Q3); юрист по 152-ФЗ, QNN и OpenCorpora (Q16–Q18).
