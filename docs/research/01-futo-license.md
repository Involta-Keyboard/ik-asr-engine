# 01 · Лицензия FUTO Keyboard и baseline ASR

Дата исследования: 2026-11-30. Предмет: `futo-org/android-keyboard` (зеркало `gitlab.futo.org/keyboard/latinime`), `master` и тег `0.1.30`.
Метод: первичные тексты лицензий (raw-файлы репозиториев), история `LICENSE.md` через GitHub API, model cards на Hugging Face, страницы FUTO. Где факт не подтверждён первоисточником, стоит пометка **unverified**. Это инженерный разбор, а не юридическое заключение.

## Сводка и вердикты

1. **Текущая лицензия: «FUTO Source First License 1.1-kb».** Использовать программу можно для любых целей. Модифицировать её можно только некоммерчески, «without any anticipated commercial application». Распространять программу или любую часть её исходников можно только бесплатно и некоммерчески. Удалять или скрывать платёжную функциональность FUTO в розданных копиях нельзя. Отдельного пункта «non-compete» в лицензии нет.
2. **Личная цель.** Модифицированный форк для себя допустим. Бесплатная некоммерческая публикация тоже допустима, если сохранены лицензия, пометка о модификации и платёжный экран FUTO, а имя FUTO не используется как бренд. **Риск низкий.**
3. **Коммерческая цель (в том числе разработка по заказу клиента).** Модификация кода FUTO запрещена уже на этапе PoC, потому что у работы есть «anticipated commercial application». Взять часть кода (например, IME-обвязку) в закрытый продукт тоже нельзя. **Риск высокий, вариант исключён без письменной лицензии FUTO.**
4. **Старый коммит не помогает.** До 1.1-kb действовали более строгие условия: SFL 1.0 (запрещала даже коммерческое использование), до неё «FUTO Temporary License», а ещё раньше у правок FUTO лицензии не было вовсе. Под Apache-2.0 доступен только чистый AOSP-код до коммита `d847619a2b48945465f840b8d81644fa455cc115`. Apache-заголовки в файлах FUTO не делают правки FUTO апачевскими.
5. **Публичной программы коммерческого лицензирования у FUTO не найдено.** Остаётся писать на общий адрес (`contact@futo.tech`). Есть прецеденты некоммерческих форков, FUTO их терпит. Свежий issue #2423 (2026-11) показывает, что безотзывность лицензии формально не прописана.
6. **Зависимости в основном permissive:** AOSP LatinIME, whisper.cpp/ggml, llama.cpp, sentencepiece, tflite, android-vad, mozc, RIME. Флаги: японские словари mozc (alt-cannadic и SKK-JISYO под **GPL-2.0**, Wikipedia и edict2 под **CC BY-SA 4.0**), сезонная тема под **Proprietary**, лицензия трансформерной LM `ml4_q6_k.gguf` не указана (**unverified**). Веса голосовых моделей (ACFT-finetune Whisper) под Apache-2.0, коммерческое использование разрешено.
7. **FUTO baseline (Q4).** Встроенный голосовой ввод клавиатуры работает на whisper.cpp с ACFT-finetune OpenAI Whisper (q8_0). Для русского FUTO рекомендует «Multilingual-74», это `base_acft_q8_0.bin` (sha256 `e44f352c…efc4`). Пин: тег `0.1.30`, commit `0246cbe2fb2f130a5dc475c508215760044dea20`. Новые модели FUTO `asr4all` пока только английские, к русскому не применимы.
8. **Рекомендация.** Для коммерции основа — AOSP LatinIME (Apache-2.0) или FlorisBoard (Apache-2.0), плюс свой ASR-слой на sherpa-onnx (Apache-2.0) или whisper.cpp (MIT). Сток-FUTO использовать только немодифицированным, как эталон для сравнения.

---

## 1. Текст лицензии и разбор по пунктам

Источник: [LICENSE.md (master)](https://github.com/futo-org/android-keyboard/blob/master/LICENSE.md), raw: <https://raw.githubusercontent.com/futo-org/android-keyboard/master/LICENSE.md>. Тот же текст лежит на [GitLab FUTO](https://gitlab.futo.org/keyboard/latinime/-/blob/master/LICENSE.md). README называет её «FUTO Source First License 1.1» ([README](https://github.com/futo-org/android-keyboard/blob/master/README.md)). GitHub не распознаёт её как стандартную: `license.spdx_id = NOASSERTION` ([API](https://api.github.com/repos/futo-org/android-keyboard)).

### 1.1 Полный текст (verbatim, master на 2026-11-30)

```
# FUTO Source First License 1.1-kb

## Acceptance
By using the software, you agree to all of the terms and conditions below.

## Copyright License
FUTO Holdings, Inc. (the "Licensor") grants you a non-exclusive, royalty-free, worldwide, non-sublicensable, non-transferable license to use, copy, distribute, make available, and prepare derivative works of the software, in each case subject to the limitations below.

## Limitations
You may use the software for any purpose.

You may modify the software only for non-commercial purposes such as personal use for research, experiment, and testing for the benefit of public knowledge, personal study, private entertainment, hobby projects, amateur pursuits, or religious observance, all without any anticipated commercial application.

You may distribute the software or any part of its source code only if you do so free of charge for non-commercial purposes.

Notwithstanding the above, you may not remove or obscure any functionality in the software related to payment to the Licensor in any copy you distribute to others.

You may not alter, remove, or obscure any licensing, copyright, or other notices of the Licensor in the software. Any use of the Licensor's trademarks is subject to applicable law.

## Patents
If you make any written claim that the software infringes or contributes to infringement of any patent, your license for the software granted under these terms ends immediately. If your company makes such a claim, your license ends immediately for work on behalf of your company.

## Notices
You must ensure that anyone who gets a copy of any part of the software from you also gets a copy of these terms. If you modify the software, you must include in any modified copies of the software a prominent notice stating that you have modified the software, such as but not limited to, a statement in a readme file or an in-application about section.

## Fair Use
You may have "fair use" rights for the software under the law. These terms do not limit them.

## No Other Rights
These terms do not allow you to sublicense or transfer any of your licenses to anyone else, or prevent the Licensor from granting licenses to anyone else. These terms do not imply any other licenses.

## Termination
If you use the software in violation of these terms, such use is not licensed, and your license will automatically terminate. If the licensor provides you with a notice of your violation, and you cease all violation of this license no later than 30 days after you receive that notice, your license will be reinstated retroactively. However, if you violate these terms after such reinstatement, any additional violation of these terms will cause your license to terminate automatically and permanently.

## No Liability
As far as the law allows, the software comes as is, without any warranty or condition, and the Licensor will not be liable to you for any damages arising out of these terms or the use or nature of the software, under any kind of legal claim.

## Definitions
- The "Licensor" is the entity offering these terms, FUTO Holdings, Inc.
- The "software" is the software the licensor makes available under these terms, including any portion of it.
- "You" refers to the individual or entity agreeing to these terms.
- "Your company" is any legal entity, sole proprietorship, or other kind of organization that you work for, plus all organizations that have control over, are under the control of, or are under common control with that organization. [...]
- "Your license" is the license granted to you for the software under these terms.
- "Use" means anything you do with the software requiring your license.
- "Trademark" means trademarks, service marks, and similar rights.
```

(В определении «Your company» сокращено только продолжение про «Control»; полный текст в источнике.)

### 1.2 Что разрешено (по пунктам задачи)

| Сценарий | Вердикт | Основание (пункт лицензии) |
|---|---|---|
| (a) Личное или внутреннее использование без изменений | **Да, для любых целей, в том числе коммерческих.** Например, сток-FUTO как эталон в бенчмарке у коммерческой команды. | «You may use the software for any purpose.» |
| (b) Модификация | **Только некоммерческая**: исследование «for the benefit of public knowledge», личное обучение, хобби и т.п., «all without any anticipated commercial application». Правка кода FUTO подрядчиком под будущий коммерческий продукт подпадает под запрет уже на этапе PoC. | Limitations, абзац 2 |
| (c) Распространение модифицированной сборки | **Только бесплатно и некоммерчески.** Обязательно: копия лицензии получателю, заметная пометка «modified», нетронутые копирайты и уведомления, **сохранённая платёжная функциональность FUTO**. Права нельзя сублицензировать. | Limitations 3–5, Notices, No Other Rights |
| (d) Коммерческое использование | Использование без изменений разрешено. Коммерческая модификация и коммерческое распространение запрещены. | Limitations |
| (e) Публикация в Google Play / RuStore | **Нет**, если продукт коммерческий: платный, с рекламой или подпиской, или служит коммерческим целям компании. Формально **возможна** бесплатная некоммерческая публикация модифицированной сборки с сохранённым платёжным экраном FUTO и пометкой о модификации. Использовать торговую марку FUTO при этом нельзя. В Google Play публикует и сам FUTO (в README отдельный ключ подписи «except Google Play»: [README](https://github.com/futo-org/android-keyboard/blob/master/README.md)). | Limitations 3–5 |
| (f) Часть кода (только IME-обвязка) в закрытом продукте | **Нет.** «software» определено как «including any portion of it», распространять можно «the software or any part of its source code» только бесплатно и некоммерчески. Исключение: код, который остаётся чистым AOSP (Apache-2.0), см. §2.3. | Definitions, Limitations 3 |
| Non-compete | **Явного пункта «no competing product» нет.** Ограничение работает через запрет коммерческой модификации и распространения. | весь текст |
| Патентная оговорка | Любая письменная претензия о нарушении патента прекращает лицензию. Если претензию заявит «your company», лицензия прекращается для работы в её интересах. | Patents |
| Прекращение | Автоматически при нарушении. Восстанавливается, если нарушение устранено в течение 30 дней после уведомления. Повторное нарушение прекращает лицензию навсегда. Права расторгнуть лицензию «по желанию» у FUTO в тексте нет (так же читает сотрудник FUTO в [issue #2423](https://github.com/futo-org/android-keyboard/issues/2423)). | Termination |

### 1.3 Что значит «-kb»

Официального определения суффикса нигде не нашлось (**unverified**). Из первоисточников видно следующее:

- У Grayjay лицензия «Source First License 1.1» без суффикса, и в ней по-прежнему стоит «You may use or modify the software only for non-commercial purposes» ([Grayjay LICENSE.md](https://gitlab.futo.org/videostreaming/grayjay/-/raw/master/LICENSE.md)).
- В варианте «-kb» коммит [`87739b7`](https://github.com/futo-org/android-keyboard/commit/87739b7e97170cdff655acf779207bd205533598) с сообщением «Update LICENSE to allow use for any purpose» (2024-07-24) сделал две вещи. Он разделил «use» (разрешено для любых целей) и «modify» (только некоммерчески). Он также расширил запрет распространения до «any part of its source code».

Вывод: «-kb» = keyboard-специфичная редакция Source First, которая смягчает использование и ужесточает раздачу частей кода. Расшифровку «kb = keyboard» FUTO нигде прямо не даёт.

Общая позиция FUTO по Source First: модификация «only for non-commercial purposes», «If you are a large organization you are obligated to pay developers». Отдельной программы коммерческого лицензирования на странице нет ([sourcefirst.com](https://sourcefirst.com/)).

---

## 2. История лицензии

### 2.1 Хронология (по истории репозитория)

| Период / коммит | Лицензия на правки FUTO | Источник |
|---|---|---|
| AOSP LatinIME до `d847619a2b48945465f840b8d81644fa455cc115` (2023-03-20, «Merge "Remove unused variables"») | **Apache-2.0** (AOSP) | [NOTICE](https://github.com/futo-org/android-keyboard/blob/master/NOTICE), [commit d847619](https://github.com/futo-org/android-keyboard/commit/d847619a2b48945465f840b8d81644fa455cc115) |
| `434f8b6b27f2` «Initial working build of fork» (2023-07-06) … `62ff4f47e426` (2023-08-14) | **Лицензии нет.** Файла лицензии FUTO не существовало, по умолчанию все права защищены (**вывод, не мнение юриста**) | [commits до 2023-08-16](https://github.com/futo-org/android-keyboard/commits/master?until=2023-08-16) |
| `69f6c29860fe` «Add license» (2023-08-15) → `FTL_LICENSE.md` | **FUTO TEMPORARY LICENSE** (Last updated 7 August 2023). Разрешены только «review, compilation and non-commercial distribution». Модификации не разрешены. FUTO оставлял за собой право «suspend, terminate or vary» лицензию в любой момент. В NOTICE добавлено: Apache относится «only to the original AOSP keyboard code, which is up to commit d847619…» | [commit 69f6c29](https://github.com/futo-org/android-keyboard/commit/69f6c29860fed8c55c37d26a3b60374052f02f76) |
| `4be6fda364fe` (2024-06-18) → `LICENSE.md` | **FUTO Source First License 1.0**: «use or modify … only for non-commercial purposes» | [commit 4be6fda](https://github.com/futo-org/android-keyboard/commit/4be6fda364fe3defc021110a841874b3269a8588) |
| `87739b7e9717` (2024-07-24) | **1.0-kb**: use for any purpose, modify only non-commercial, «any part of its source code» | [commit 87739b7](https://github.com/futo-org/android-keyboard/commit/87739b7e97170cdff655acf779207bd205533598) |
| `a3bd4f823bdf` (2024-10-14) → текущая | **1.1-kb**: патентная оговорка прекращает не только патентную, а всю лицензию | [commit a3bd4f8](https://github.com/futo-org/android-keyboard/commit/a3bd4f823bdf494cd90e40e06dd10f8e00f1c0a6) |

Под GPL репозиторий никогда не был. Apache-2.0 покрывает только AOSP-базу. Репозиторий на GitHub создан 2024-05-07 ([API](https://api.github.com/repos/futo-org/android-keyboard)); ранняя история импортирована с GitLab FUTO.

### 2.2 Можно ли взять старый коммит под старой лицензией?

- Взять коммит FUTO между 2023-07 и 2024-06 бессмысленно: там лицензия либо отсутствует, либо это FTL, и обе строже текущей.
- Коммит между 2024-06 и 2024-07 под SFL 1.0 тоже строже: в нём некоммерческим ограничено даже использование.
- Для коммерции ни одна ревизия FUTO не даёт больше прав, чем 1.1-kb.
- Единственная действительно свободная точка — `d847619a2b48945465f840b8d81644fa455cc115`. Это неизменённый AOSP LatinIME, и его разумнее брать прямо из [AOSP](https://android.googlesource.com/platform/packages/inputmethods/LatinIME).

### 2.3 Apache-заголовки в текущем коде

Многие файлы FUTO-репозитория сохраняют заголовок «Copyright (C) 2008 The Android Open Source Project … Apache License, Version 2.0». Примеры: [`LatinIMELegacy.java`](https://github.com/futo-org/android-keyboard/blob/master/java/src/org/futo/inputmethod/latin/LatinIMELegacy.java), [`BinaryDictionary.java`](https://github.com/futo-org/android-keyboard/blob/master/java/src/org/futo/inputmethod/latin/BinaryDictionary.java). Новые Kotlin-файлы FUTO (например, [`LatinIME.kt`](https://github.com/futo-org/android-keyboard/blob/master/java/src/org/futo/inputmethod/latin/LatinIME.kt)) заголовка не имеют. На `master` 559 `.java` и 232 `.kt` ([tree API](https://api.github.com/repos/futo-org/android-keyboard/git/trees/master?recursive=1)).

**Важно:** Apache-заголовок в файле, который FUTO изменил, распространяется только на AOSP-часть. Правки FUTO в этом же файле идут под SFL. Так прямо сказано в [NOTICE](https://github.com/futo-org/android-keyboard/blob/master/NOTICE) («applies only to the original AOSP keyboard code, which is up to commit d847619…»). Поэтому «переиспользовать под Apache» можно только содержимое этих файлов на ревизии `d847619`, то есть фактически upstream AOSP. Текущие версии этих файлов так брать нельзя.

Под Apache-2.0 у FUTO отдельно лежат раскладки: [futo-keyboard-layouts](https://github.com/futo-org/futo-keyboard-layouts), «Contributions to the layouts repo don't require CLA as they're Apache-2.0» ([README](https://github.com/futo-org/android-keyboard/blob/master/README.md)).

---

## 3. Коммерческое лицензирование, контакт, прецеденты форков

- **Программы коммерческой лицензии нет в публичном доступе.** Ни README, ни [sourcefirst.com](https://sourcefirst.com/), ни [FAQ](https://docs.keyboard.futo.tech/troubleshooting/faq) не описывают покупку коммерческой лицензии. FAQ отправляет «contact [email]» (адрес на странице обфусцирован). В лицензии весов asr4all FUTO указывает для исключений адрес `contact@futo.tech` ([asr4all-m LICENSE](https://huggingface.co/futo-org/asr4all-m/blob/main/LICENSE)). Это ближайший публичный канал. Готовность FUTO выдать коммерческую лицензию на код клавиатуры не подтверждена (**unverified**). Механизм для этого есть: «No Other Rights … [does not] prevent the Licensor from granting licenses to anyone else», а для контрибьюторов используется CLA ([cla.futo.org](https://cla.futo.org/), [README](https://github.com/futo-org/android-keyboard/blob/master/README.md)).
- **Прецеденты форков.** Все известные форки некоммерческие: [Theo-Erickson/fxboard](https://github.com/Theo-Erickson/fxboard) (явно без доната, LICENSE и NOTICE не тронуты), [gezimos/futo-keyboard-eink](https://github.com/gezimos/futo-keyboard-eink), [Sparkway/futo-keyboard](https://github.com/Sparkway/futo-keyboard), [rszyma/futo-keyboard](https://github.com/rszyma/futo-keyboard), [casualsav/futo-keyboard](https://github.com/casualsav/futo-keyboard). Всего у репозитория 343 форка ([API](https://api.github.com/repos/futo-org/android-keyboard)). Публичных DMCA и takedown против форков не найдено (**unverified**: отсутствие найденного не доказывает отсутствие).
- **Позиция FUTO ([issue #2423](https://github.com/futo-org/android-keyboard/issues/2423), 2026-11-23, закрыт 2026-11-24).** Collaborator объяснил, почему требование сохранить платёжную функцию остаётся: FUTO хочет помешать «low-effort forks» убрать единственный источник дохода, а сейчас разбирается с проблемными «vibe coded» форками. Лицензию, по его словам, писали «mostly a company of engineers and not lawyers». Явного пункта о безотзывности в лицензии нет. Для нас это значит, что форк должен быть безупречно комплаентным, а коммерческий форк попадает в зону прямого конфликта.
- **FUTO Voice Input (отдельное приложение) до сих пор под SFL 1.0:** «use or modify … only for non-commercial purposes» ([futo-org/voice-input LICENSE.md](https://github.com/futo-org/voice-input/blob/master/LICENSE.md), [GitLab](https://gitlab.futo.org/alex/voiceinput/-/raw/master/LICENSE.md)). Значит, в коммерческом контексте даже немодифицированное приложение Voice Input использовать формально нельзя. Встроенный голосовой ввод клавиатуры (1.1-kb) можно.

---

## 4. Сторонние зависимости и их лицензии

Источники: [`build.gradle`](https://github.com/futo-org/android-keyboard/blob/master/build.gradle), [`voiceinput-shared/build.gradle`](https://github.com/futo-org/android-keyboard/blob/master/voiceinput-shared/build.gradle), [`.gitmodules`](https://github.com/futo-org/android-keyboard/blob/master/.gitmodules), список в приложении [`ThirdPartyList.kt`](https://github.com/futo-org/android-keyboard/blob/master/java/src/org/futo/inputmethod/latin/uix/settings/pages/credits/ThirdPartyList.kt), [README android-libs](https://gitlab.futo.org/keyboard/android-libs).

### 4.1 Код и библиотеки

| Компонент | Где | Лицензия | Флаг |
|---|---|---|---|
| AOSP LatinIME | основа | Apache-2.0 ([NOTICE](https://github.com/futo-org/android-keyboard/blob/master/NOTICE)) | — |
| LineageOS LatinIME (раскладки) | assets | Apache-2.0 (ThirdPartyList) | — |
| whisper.cpp, ggml, llama.cpp (вендорены в `native/jni/src/ggml/`) | native | MIT ([whisper.cpp LICENSE](https://github.com/ggml-org/whisper.cpp/blob/master/LICENSE), ThirdPartyList) | — |
| OpenAI Whisper | voice | MIT ([openai/whisper LICENSE](https://github.com/openai/whisper/blob/main/LICENSE)); в ThirdPartyList указано Apache2, это расхождение | — |
| sentencepiece + absl, darts_clone, esaxx, protobuf-lite (`native/jni/src/sentencepiece`, `third_party/*/LICENSE`) | native | Apache-2.0 / BSD (у sentencepiece в ThirdPartyList BSD3, «Google Inc 2010-2018») (**unverified** по каждому файлу) | — |
| WebRTC VAD, android-vad (`vad-release.aar`, форк [abb128/android-vad](https://github.com/abb128/android-vad)) | voice | BSD-3 / MIT (ThirdPartyList) | — |
| TensorFlow Lite (`tensorflow-lite*.aar`, оптимизированная сборка) | libs | Apache-2.0 ([android-libs README](https://gitlab.futo.org/keyboard/android-libs)) (**unverified** для конкретной сборки) | — |
| pocketfft-jni | libs | не указана (**unverified**); upstream pocketfft под BSD-3 | проверить |
| mozc (`mozc-release.aar`), protobuf-javalite, guava | японский ввод | BSD-3 / Apache-2.0 | — |
| RIME / RimeJNI (`rime-release.aar`) | китайский ввод | BSD-3 / MIT (ThirdPartyList) | — |
| futo-swipe-release.aar ([swipe-library](https://gitlab.futo.org/keyboard/swipe-library)) | swipe | код FUTO, лицензия не указана (**unverified**, вероятно SFL) | закрытая для коммерции |
| AndroidX, Compose, Material, kotlinx-serialization, ktoml, kaml, Reorderable | Gradle | Apache-2.0 (Reorderable указан в ThirdPartyList; остальные по Maven-метаданным, **unverified** поштучно) | — |
| Feather Icons | UI | MIT | — |
| Шрифты Noto Emoji, Noto Mono, Anton, Sour Gummy | UI | OFL-1.1 | — |

### 4.2 Данные и словари

| Компонент | Лицензия | Флаг |
|---|---|---|
| `dictionaries/*_wordlist.combined.gz` (в том числе `ru_wordlist`) | структура как в AOSP LatinIME, вероятно Apache-2.0 (**unverified** происхождение конкретных файлов) | проверить |
| `main_ru.dict` и др. в [keyboard-large-resources](https://gitlab.futo.org/keyboard/keyboard-large-resources) | не указана (**unverified**) | проверить |
| Японские словари mozc: IPAdic (NAIST-2003), UT Dictionary (Apache-2.0), SudachiDict (Apache-2.0) | ThirdPartyList | — |
| **alt-cannadic, SKK-JISYO** | **GPL-2.0** (ThirdPartyList) | **copyleft** |
| **Wikipedia (ja), edict2** | **CC BY-SA 4.0** (ThirdPartyList) | **share-alike** |
| Сезонная тема «Christmas 2025» (zilluzion) | **Proprietary** (ThirdPartyList) | **закрытая** |
| ClearFlow layout | Public domain (ThirdPartyList) | — |

### 4.3 Модели

| Модель | Лицензия | Флаг |
|---|---|---|
| ACFT-finetune Whisper (`futo-org/acft-whisper-{tiny,base,small}[.en]`) | **Apache-2.0** ([model card](https://huggingface.co/futo-org/acft-whisper-base)); метод и ноутбуки: MIT ([whisper-acft](https://github.com/futo-org/whisper-acft)) | коммерция OK |
| Трансформерная LM `ml4_q6_k.gguf` (Llama-архитектура, ~36M параметров по [вики](https://gitlab.futo.org/keyboard/keyboard-wiki/-/wikis/Keyboard-LM-docs)) в `keyboard-large-resources` | **не указана** (**unverified**), по умолчанию считать FUTO и SFL | **закрытая для коммерции** |
| FUTO Swipe ([HF futo-org/futo-swipe](https://huggingface.co/futo-org/futo-swipe)) | «FUTO Model Weights License 1.0»: коммерция разрешена при видимой атрибуции «powered by FUTO Swipe»; распространяется и на модели, обученные на выходах | attribution; swipe не нужен в MVP |
| asr4all ([HF futo-org/asr4all-m](https://huggingface.co/futo-org/asr4all-m)) | «FUTO Model Weights License (Restricted Use) 1.0»: коммерция разрешена, с этическими ограничениями (слежка, профилирование, разведка и т.д.); диктовка прямо разрешена | только EN (и `-es`), для RU не применима |

Copyleft и non-commercial в цепочке голоса **нет**: whisper.cpp под MIT, ACFT-веса под Apache-2.0. Copyleft есть только в японских словарях, а non-commercial только в самом коде FUTO.

---

## 5. FUTO baseline для ASR (Q4): что пинить

**Движок.** whisper.cpp (ggml), вендорен в [`native/jni/src/ggml/whisper.cpp`](https://github.com/futo-org/android-keyboard/tree/master/native/jni/src/ggml). JNI: [`org_futo_voiceinput_WhisperGGML.cpp`](https://github.com/futo-org/android-keyboard/blob/master/native/jni/org_futo_voiceinput_WhisperGGML.cpp). Применяется динамический `audio_ctx` по длине клипа: в этом суть ACFT, без неё модель зацикливается на коротких клипах ([whisper-acft README](https://github.com/futo-org/whisper-acft)).

**Модели.** Список взят из [`Models.kt`](https://github.com/futo-org/android-keyboard/blob/master/voiceinput-shared/src/main/java/org/futo/voiceinput/shared/Models.kt), sha256 тоже из исходника. Публичные имена и URL: [keyboard.futo.tech/voice-input-models](https://keyboard.futo.tech/voice-input-models), [whisper-acft README](https://github.com/futo-org/whisper-acft).

| Публичное имя | Файл ggml | sha256 (из `Models.kt`) | URL | HF safetensors (revision) |
|---|---|---|---|---|
| English-39 (встроена) | `tiny_en_acft_q8_0.bin` (в APK как `.bin.not.tflite`) | — (встроена, submodule `voice-input-models` @ `7692bc6096c51c44beba716a3c429ff09dbfffd9`) | <https://voiceinput.futo.org/VoiceInput/tiny_en_acft_q8_0.bin> | `futo-org/acft-whisper-tiny.en` @ `d8245aa343ada5f849d7955773f5663d65f9f13f` |
| English-74 | `base_en_acft_q8_0.bin` | `e9b4b7b81b8a28769e8aa9962aa39bb9f21b622cf6a63982e93f065ed5caf1c8` | <https://voiceinput.futo.org/VoiceInput/base_en_acft_q8_0.bin> | `futo-org/acft-whisper-base.en` @ `cf5dc919c1511a194dbdd3577e770dbaaf07e470` |
| English-244 | `small_en_acft_q8_0.bin` | `58fbe949992dafed917590d58bc12ca577b08b9957f0b3e0d7ee71b64bed3aa8` | <https://voiceinput.futo.org/VoiceInput/small_en_acft_q8_0.bin> | `futo-org/acft-whisper-small.en` @ `8fade991687abdcf24e14f7c08c9153539cbc77c` |
| Multilingual-39 | `tiny_acft_q8_0.bin` | `07aa4d514144deacf5ffec5cacb36c93dee272fda9e64ac33a801f8cd5cbd953` | <https://voiceinput.futo.org/VoiceInput/tiny_acft_q8_0.bin> | `futo-org/acft-whisper-tiny` @ `ae994ab828581c8a16468eaa74ab4b491c9b779e` |
| **Multilingual-74 (рекомендована FUTO для русского)** | `base_acft_q8_0.bin` (81 768 602 байт) | `e44f352c9aa2c3609dece20c733c4ad4a75c28cd9ab07d005383df55fa96efc4` (проверено: скачанный 2026-11-30 файл даёт тот же sha256) | <https://voiceinput.futo.org/VoiceInput/base_acft_q8_0.bin>, <https://keyboard.futo.org/voice-input-multilingual-74.bin> (→ `dl.keyboard.futo.org`, тот же размер) | `futo-org/acft-whisper-base` @ `fdd4cc9a78d47ea4bb010c2ccc7701f389fceff2` |
| Multilingual-244 | `small_acft_q8_0.bin` | `15ef255465a6dc582ecf1ec651a4618c7ee2c18c05570bbe46493d248d465ac4` | <https://voiceinput.futo.org/VoiceInput/small_acft_q8_0.bin> | `futo-org/acft-whisper-small` @ `a8f8b33e0a2799970c3b04d48e41fae5e052b41b` |

FUTO рекомендует Multilingual-74 «only for Chinese, German, Spanish, Russian, French, Portuguese, Korean, and Japanese», а Multilingual-244 «for all other languages» ([voice-input-models](https://keyboard.futo.tech/voice-input-models)). Для RU-baseline берём **Multilingual-74**, а Multilingual-244 добавляем как верхнюю планку FUTO.

**Версия клавиатуры.** Последний стабильный релиз `0.1.30` от 2026-08-04, тег указывает на commit `0246cbe2fb2f130a5dc475c508215760044dea20` ([releases](https://github.com/futo-org/android-keyboard/releases), [tags API](https://api.github.com/repos/futo-org/android-keyboard/tags)). Список моделей в `Models.kt` взят с `master` от 2026-11-30. Совпадение с `0.1.30` **unverified**, хотя checksums исторически стабильны.

**Новое у FUTO (осень 2026).** В nightly FUTO Voice Input модель по умолчанию — `asr4all medium` (streaming). Доступны также Whisper, Parakeet, Nemotron и Moonshine. asr4all пока «English-only», для других языков рекомендуют Nemotron Multilingual ([Voice Input nightly](https://docs.keyboard.futo.tech/improvements/voice-input-nightly-september-2026)). Это приложение под SFL 1.0, см. §3, поэтому как коммерческий baseline не годится. Для RU-baseline берём whisper-ACFT из клавиатуры.

---

## 6. Итог: варианты для «личной» и «коммерческой» цели

| Вариант | Личная цель | Коммерческая цель | Риск |
|---|---|---|---|
| A. Сток FUTO Keyboard без изменений (эталон, бенчмарк) | ок | ок («use for any purpose») | **низкий** |
| B. Форк FUTO `master` / `0.1.30` с нашим редактором и ASR | ок: бесплатно, с пометкой о модификации, с платёжным экраном FUTO, без бренда FUTO | **запрещено**: модификация с «anticipated commercial application», раздача частей кода | личная — низкий; коммерческая — **высокий / недопустимо** |
| C. Форк старого коммита FUTO | хуже, чем B (старые лицензии строже) | запрещено | **высокий** |
| D. Переговоры с FUTO о коммерческой лицензии | не нужно | возможно, но публичной программы нет; запрос на `contact@futo.tech`; сроки и цена неизвестны (**unverified**) | **средний** (неопределённость сроков, юридическая проверка договора) |
| E. Основа AOSP LatinIME (Apache-2.0), свой IME-слой | ок | ок; обязательства Apache: NOTICE, пометка изменений | **низкий**; цена — больше своей работы: FUTO-UI (Compose, тулбар) недоступен |
| F. Основа FlorisBoard (Apache-2.0, [API](https://api.github.com/repos/florisboard/florisboard)) | ок | ок | **низкий**; другой код, Kotlin/Compose |
| G. HeliBoard (GPL-3.0, [LICENSE](https://github.com/Helium314/HeliBoard/blob/main/LICENSE)) | ок | возможно, только если весь продукт открыт под GPL-3.0 | **средний** (copyleft несовместим с закрытым продуктом) |

**Рекомендация для этапа 0 «IME PoC + лицензия».**

- Если цель коммерческая или проект выполняется по заказу, PoC строим на AOSP LatinIME или FlorisBoard (E/F).
- ASR-слой собираем из пермиссивных частей: whisper.cpp (MIT) или sherpa-onnx (Apache-2.0, [API](https://api.github.com/repos/k2-fsa/sherpa-onnx)), веса ACFT Apache-2.0.
- FUTO используем только как немодифицированный эталон (A).
- Параллельно можно отправить запрос в FUTO (D), но планировать на нём нельзя.
- Если цель личная, допустим форк FUTO (B) с соблюдением всех пунктов Notices и платёжного экрана.

Открытые проверки (**unverified** выше):
- лицензии `ml4_q6_k.gguf`, `main_ru.dict`, `ru_wordlist.combined.gz`, pocketfft-jni, `futo-swipe-release.aar`;
- совпадает ли `Models.kt` на теге `0.1.30` с `master`.
