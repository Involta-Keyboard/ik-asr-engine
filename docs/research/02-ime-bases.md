# 02. Основа для IME: сравнение кандидатов

Дата: 2026-11-30. Контекст ТЗ v0.3: KEYBOARD-01 (p.4/5) — минимальный IME, постоянный ряд цифр, без панели подсказок и swipe typing; IME-POC (p.3) — свой полноэкранный редактор через `InputMethodService`; ARCHITECTURE (p.16) — FUTO под Source First License, альтернатива «LatinIME с проверкой лицензий».

## Сводка

1. **FUTO Keyboard для коммерции не годится, а для личного проекта годится лишь с оговорками.** Лицензия разрешает модификацию только «for non-commercial purposes», а распространение только «free of charge for non-commercial purposes». Удалять платёжный функционал FUTO в распространяемых копиях нельзя ([LICENSE.md](https://github.com/futo-org/android-keyboard/blob/master/LICENSE.md)).
2. **«Голый» AOSP LatinIME устарел как основа.** Код под Apache-2.0 ([NOTICE](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+/refs/heads/main/NOTICE)), но последний коммит в `main` датирован 26.02.2025 ([log](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+log/refs/heads/main)). С марта 2025 разработка AOSP ведётся во внутренних ветках Google ([Android Authority](https://www.androidauthority.com/google-android-development-aosp-3538503/)). Свайп в AOSP — пустая заглушка, а проприетарную библиотеку Google брать нельзя.
3. **Лучшая готовая основа для закрытой коммерции — Simple Keyboard (rkkr), Apache-2.0.** Это прямой потомок LatinIME: Java и Views, меньше 1 МБ, ряд цифр есть, а свайпа, эмодзи и спеллчекера нет «и не будет». Раскладка `east_slavic` (ЙЦУКЕН) на месте, последний релиз вышел 22.10.2026. По сути, это уже и есть «KEYBOARD-01».
4. **HeliBoard, OpenBoard, Fossify и Sayboard распространяются под GPL-3.0.** Закрытый коммерческий продукт на их основе невозможен: всё приложение пришлось бы открыть под GPL.
5. **Вариант с нуля реалистичен**, потому что ТЗ отказывается от свайпа, подсказок, тем и эмодзи. По моей оценке (не измерено), минимальный IME (ЙЦУКЕН/QWERTY, символы, ряд цифр, shift, повтор backspace, Enter по `imeOptions`) займёт 2–4 недели одного Android-разработчика. Полноэкранный редактор, жесты и ASR в любом случае пишутся свои.
6. **Словарь для MVP не нужен:** панели подсказок нет, а персональный словарь (LEARNING) свой.
7. **Рекомендация.** (a) Для личного/некоммерческого проекта: Simple Keyboard или свой IME, запасной вариант — HeliBoard (GPL допустим) или FUTO. (b) Для коммерческого закрытого продукта: Simple Keyboard (Apache-2.0) как форк либо свой IME с заимствованием Apache-кода раскладок из LatinIME/Simple Keyboard. FlorisBoard и AnySoftKeyboard (Apache-2.0) идут запасными вариантами.

---

## 1. Сравнительная таблица

Данные о лицензиях и релизах взяты из GitHub API (`/repos/{r}` → `license.spdx_id`, `/releases`) на 2026-11-30, если не указано иное.

| Проект | SPDX | Последний релиз | Пуш в репо | UI-стек | Ряд цифр | Свайп | Русский | Пригодность для закрытой коммерции |
|---|---|---|---|---|---|---|---|---|
| FUTO Keyboard ([repo](https://github.com/futo-org/android-keyboard)) | нестандартная, FUTO Source First 1.1-kb (`NOASSERTION`) | 0.1.30, 04.08.2026 | 30.11.2026 | форк LatinIME ([README](https://github.com/futo-org/android-keyboard/blob/master/README.md)) | да (см. ТЗ) | есть | есть | **нет** без отдельного договора с FUTO |
| AOSP LatinIME ([gitiles](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/)) | Apache-2.0 | релизов нет, `main` от 26.02.2025 | — | Java, Views, C++ JNI | настраивается | заглушка | `ru_wordlist.combined.gz` | да, но код устарел |
| HeliBoard ([repo](https://github.com/HeliBorg/HeliBoard)) | GPL-3.0 | v4.3-beta2, 15.11.2026 | 15.11.2026 | форк OpenBoard (Kotlin/Java, Views) | да | только через закрытую библиотеку | словари во внешнем репо | **нет** (copyleft) |
| OpenBoard ([repo](https://github.com/openboard-team/openboard)) | GPL-3.0 | v1.4.5, 05.08.2022 | 16.05.2024 | Java, Views | да | нет | есть | **нет**; проект заброшен |
| FlorisBoard ([repo](https://github.com/florisboard/florisboard)) | Apache-2.0 | v0.6.0-alpha02, 23.01.2026 | 18.11.2026 | Kotlin, Compose (не подтверждено на странице README) | да | ? | ? (языковые пакеты) | да, но проект в beta, без подсказок |
| AnySoftKeyboard ([repo](https://github.com/AnySoftKeyboard/AnySoftKeyboard)) | Apache-2.0 | 1.13-r2, 08.09.2026 | 26.11.2026 | Java, Views | да | собственная реализация | пакет Russian2 (Apache-2.0) | да, но тяжёлая кодовая база |
| Simple Keyboard (rkkr) ([repo](https://github.com/rkkr/simple-keyboard)) | Apache-2.0 | 149 (versionName 6.8), 22.10.2026 | 29.11.2026 | Java (96 файлов), Views | **да** | **нет** | **да** (`kbd_east_slavic.xml`) | **да, лучший кандидат** |
| Fossify Keyboard ([repo](https://github.com/FossifyOrg/Keyboard)) | GPL-3.0 | 1.9.1, 02.02.2026 | 30.11.2026 | Kotlin, Views | да (`show_numbers_row`) | нет | да (`keys_letters_russian.xml`) | **нет** (copyleft) |
| Sayboard ([repo](https://github.com/ElishaAz/Sayboard)) | GPL-3.0 | v4.2.1, 23.08.2024 | 01.07.2025 | голосовой IME на Vosk | — | — | зависит от модели Vosk | **нет** |
| Dicio ([repo](https://github.com/DicioTeam/dicio-android)) | GPL-3.0 | v4.2, 11.10.2026 | 23.10.2026 | голосовой ассистент, не клавиатура | — | — | — | **нет**, к тому же это не IME |
| WhisperIME ([repo](https://github.com/woheller69/whisperIME)) | MIT | V3.9, 26.11.2026 | 30.11.2026 | голосовой IME + RecognitionService, Whisper TFLite | — | — | мультиязычная модель Whisper | да (MIT), но это только голосовая часть |
| Transcribro ([repo](https://github.com/soupslurpr/Transcribro)) | ISC | 7, 07.08.2025 | 12.11.2026 | голосовой IME + сервис, Compose, whisper.cpp + Silero VAD | — | — | пока только English | да (ISC), образец архитектуры |
| whisper-to-input ([repo](https://github.com/j3soon/whisper-to-input)) | GPL-3.0 | v0.4, 10.07.2025 | 21.12.2025 | голосовой IME | — | — | — | нет |

---

## 2. Разбор по кандидатам

### 2.1 FUTO Keyboard (база из ТЗ)
- Лицензия: «FUTO Source First License 1.1-kb». Цитаты из [LICENSE.md](https://github.com/futo-org/android-keyboard/blob/master/LICENSE.md):
  - «You may modify the software only for non-commercial purposes such as personal use…»
  - «You may distribute the software … only if you do so free of charge for non-commercial purposes.»
  - «you may not remove or obscure any functionality in the software related to payment to the Licensor»
- Это **не open source** по OSI. Для коммерции нужен отдельный договор с FUTO Holdings: лицензия прямо оставляет за ними право «granting licenses to anyone else».
- Даже в личном форке, который распространяется бесплатно, нельзя вырезать платёжные элементы FUTO (экран оплаты/поддержки). Это противоречит минимализму KEYBOARD-01.
- PR в репо требуют CLA ([README](https://github.com/futo-org/android-keyboard/blob/master/README.md)). Раскладки из [futo-keyboard-layouts](https://github.com/futo-org/futo-keyboard-layouts) лежат под Apache-2.0 (по тому же README) и их можно брать в любой вариант.
- Сам FUTO — «fork of LatinIME … with significant changes» ([README](https://github.com/futo-org/android-keyboard/blob/master/README.md)). Значит, исходный Apache-код LatinIME доступен напрямую из AOSP, минуя FUTO.
- Голосовая часть FUTO ([futo-org/voice-input](https://github.com/futo-org/voice-input)) по GitHub API тоже `NOASSERTION`. Предположительно, это та же Source First (**не проверено**).

### 2.2 AOSP LatinIME
- Лицензия Apache-2.0, «Copyright (c) 2008, The Android Open Source Project» ([NOTICE](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+/refs/heads/main/NOTICE)).
- Ветка `main`: последние коммиты 26.02.2025 (удаление Mockito) и 11.12.2024 (NPE в `SuggestionStripView`) ([log](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+log/refs/heads/main)). Это поддержка на минимуме, развития нет.
- С 27.03.2025 Google ведёт разработку Android во внутренних ветках и публикует код только в релизных ветках ([Android Authority](https://www.androidauthority.com/google-android-development-aosp-3538503/), [9to5Google](https://9to5google.com/2025/03/26/google-android-aosp-developement-private/)). Брать стоит `android-latest-release`; её содержимое для LatinIME я **не проверил** (gitiles не отдал refs).
- Нативная часть: модуль `libjni_latinime` ([native/jni/Android.bp](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+/refs/heads/main/native/jni/Android.bp)) с декодером словаря и подсказок. Свайп-декодер в AOSP — пустой указатель: `sGestureSuggestFactoryMethod)() = 0` ([gesture_suggest_policy_factory.cpp](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+/refs/heads/main/native/jni/src/suggest/policyimpl/gesture/gesture_suggest_policy_factory.cpp)).
- Рабочий свайп существует только в проприетарной библиотеке Google из Gboard. HeliBoard так и пишет: «only with closed source library … library not included in the app» ([README](https://github.com/HeliBorg/HeliBoard/blob/main/README.md)). Для нас это неважно, потому что свайп вне MVP. Подключать её нельзя ни в одном из вариантов.
- Словари: каталог `dictionaries/` содержит `ru_wordlist.combined.gz` и ещё 28 языков ([tree](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+/refs/heads/main/dictionaries)). Формально на них распространяется Apache-2.0 репозитория. Происхождение исходных списков слов не задокументировано (**не проверено**).
- Для минимального IME из LatinIME пришлось бы вырезать: suggestion strip, JNI-словарь, spell checker, gesture, emoji, персональный словарь, синхронизацию. Simple Keyboard уже проделал это (п. 2.5).

### 2.3 HeliBoard и OpenBoard
- HeliBoard: GPL-3.0, «as a fork of OpenBoard». Поскольку код восходит к AOSP, рядом лежит и `LICENSE-Apache-2.0` ([README](https://github.com/HeliBorg/HeliBoard/blob/main/README.md)). Проект активен: v4.3-beta2 вышел 15.11.2026, финансирование от NLnet.
- OpenBoard: GPL-3.0, последний релиз 2022 года. Проект брошен, его продолжает HeliBoard.
- Словари HeliBoard лежат в [aosp-dictionaries](https://codeberg.org/Helium314/aosp-dictionaries), лицензии у каждого свои:
  - `main_ru__experimental` (1,54 млн слов) — исходные списки Leipzig Wortschatz под CC BY 4.0 ([source](https://codeberg.org/Helium314/aosp-dictionaries/raw/branch/main/wordlists/main_ru__experimental.source));
  - legacy `main_ru` — это `ru_wordlist.combined.gz` из OpenBoard v1.4.5 ([source](https://codeberg.org/Helium314/aosp-dictionaries/raw/branch/main/wordlists/main_ru.source)), лицензия в репозитории не указана;
  - emoji — Unicode V3 + **AGPL-3.0** (данные Signal);
  - некоторые словари под NC-лицензиями (sk).
- Вывод: функционально сильнейший вариант (ряд цифр, гибкие раскладки, буфер обмена), но GPL исключает закрытую коммерцию. Убирать пришлось бы много: подсказки, эмодзи, темы, свайп-хуки.

### 2.4 FlorisBoard
- Apache-2.0, статус «Currently in beta». Подсказки и проверка орфографии «are not included in the current releases» ([README](https://github.com/florisboard/florisboard)). На Google Play только закрытое тестирование, публичная beta обещана с v0.7.
- UI-стек: Kotlin с Jetpack Compose. В README Compose прямо не назван, поэтому стек **не проверен по build-файлу**. Наличие русской раскладки на странице не подтверждено, она идёт через языковые пакеты.
- Лицензия годится, а Compose-стек совпадает с вероятным выбором для редактора. Минусы: незрелость, частые архитектурные переделки и большой объём кода для «минимальной» задачи.

### 2.5 Simple Keyboard (rkkr) — главный кандидат для коммерции
- «Licensed under Apache License Version 2 … based on AOSP LatinIME keyboard» ([README](https://github.com/rkkr/simple-keyboard)).
- Функции из README: «Small size (<1MB)», «Number row», «Swipe space to move pointer», «Delete swipe», «Custom theme colors», «Minimal permissions (only Vibrate)». Чего нет и «probably will never have»: Emojis, GIFs, Spell checker, Swipe typing.
- Русский: `kbd_east_slavic.xml`, `rowkeys_east_slavic1..3.xml` ([tree](https://github.com/rkkr/simple-keyboard/tree/master/app/src/main/res/xml)).
- Сборка: `minSdkVersion 24`, `targetSdkVersion 37` ([app/build.gradle](https://github.com/rkkr/simple-keyboard/blob/master/app/build.gradle)); 96 Java-файлов, Kotlin нет, нативного кода нет. Последний релиз 149 вышел 22.10.2026, проект есть на Google Play.
- Что доделать под ТЗ:
  - кнопка «Диктовать» и кнопка буфера в нижнем ряду;
  - жест «свайп вниз скрывает клавиатуру»;
  - запуск полноэкранного режима (`onEvaluateFullscreenMode`/собственное окно);
  - встраивание клавиатуры в наш редактор;
  - ребрендинг (имя пакета, иконка).
- Удалять почти нечего. Моя оценка (**не измерено**): 1–2 недели на форк и интеграцию, без учёта редактора и ASR.
- Обязательства Apache-2.0 (§4): сохранить LICENSE/NOTICE и копирайты, пометить изменённые файлы. Закрывать собственный код можно.

### 2.6 AnySoftKeyboard
- Apache-2.0 ([repo](https://github.com/AnySoftKeyboard/AnySoftKeyboard)), активен (1.13-r2, 08.09.2026). Свайп собственный, языки идут внешними пакетами, русский называется «Russian2» под Apache-2.0 ([packs](https://anysoftkeyboard.github.io/languages/)).
- Кодовая база большая, с системой аддонов. Урезать её до минимума дороже, чем взять Simple Keyboard.

### 2.7 Fossify Keyboard
- GPL-3.0 ([LICENSE](https://github.com/FossifyOrg/Keyboard/blob/main/LICENSE)), Kotlin, Views. Есть настройка «Show numbers on a separate row», голосовой ввод через внешний метод (`voice_typing_method`), буфер с закреплениями ([strings.xml](https://github.com/FossifyOrg/Keyboard/blob/main/app/src/main/res/values/strings.xml)) и русская раскладка.
- По духу ближе всех к ТЗ, но GPL. Что это форк Simple Mobile Tools, я **не проверил** по первоисточнику.

### 2.8 Голосовые IME (образцы, а не основа клавиатуры)
- **Sayboard**: GPL-3.0, голосовой IME + `RecognitionService` на Vosk, модели скачиваются из alphacephei ([README](https://github.com/ElishaAz/Sayboard)). Последний релиз вышел в 2024 году.
- **WhisperIME**: MIT, Whisper TFLite, IME + RecognitionService + `ACTION_RECOGNIZE_SPEECH`. Запись ограничена 30 с, модели под MIT по README ([repo](https://github.com/woheller69/whisperIME)).
- **Transcribro**: ISC, Kotlin + Compose, whisper.cpp + Silero VAD. Пока только английский ([repo](https://github.com/soupslurpr/Transcribro)).
- **Dicio**: GPL-3.0. Это голосовой ассистент, не клавиатура ([repo](https://github.com/DicioTeam/dicio-android)).
- Ни один из этих проектов не даёт полноэкранного редактора с барабаном. Пригодны как справочный код по связке «IME → микрофон → ASR → `commitText`».
- Под пермиссивными лицензиями только WhisperIME (MIT) и Transcribro (ISC). Их код можно заимствовать в закрытый продукт с атрибуцией.

---

## 3. Copyleft и магазины (Google Play, RuStore)
- **GPL-3.0** (HeliBoard, OpenBoard, Fossify, Sayboard, Dicio): производное приложение при распространении должно идти целиком с исходниками под GPL-3.0 ([текст GPL-3.0](https://www.gnu.org/licenses/gpl-3.0.html), §5–6). Закрытый коммерческий продукт так сделать нельзя. Открытое платное приложение формально допустимо.
- **Apache-2.0, MIT, ISC** (LatinIME, Simple Keyboard, FlorisBoard, AnySoftKeyboard, WhisperIME, Transcribro) разрешают закрытые производные. Условия: атрибуция и сохранение NOTICE ([Apache-2.0 §4](https://www.apache.org/licenses/LICENSE-2.0)). Отдельных требований Google Play и RuStore к лицензиям Apache-кода я не нашёл (**не проверено**).
- **FUTO Source First** запрещает и модификацию, и распространение в коммерческих целях независимо от магазина.

---

## 4. Свой IME с нуля
ТЗ убирает свайп, темы, эмодзи, подсказки и новые раскладки, поэтому остаётся:
- `InputMethodService` с собственным `View` (Canvas) или Compose;
- раскладки ЙЦУКЕН, QWERTY и символы, переключение языка;
- shift и caps, долгое нажатие для альтернативных символов (ъ/ь, ё);
- повтор backspace, Enter по `EditorInfo.imeOptions`, учёт типа поля (пароль, число, email);
- haptic, превью клавиш, настройка высоты.

Эта часть небольшая. Всё сложное (полноэкранный редактор, жесты, ASR, буфер, словарь) в любом варианте пишется своё и не зависит от выбора основы.

Моя оценка (**не измерено**):
- 2–4 недели одного опытного Android-разработчика до качества «как Simple Keyboard» по базовой печати;
- ещё 1–2 недели на тонкости: точность касаний у краёв, доступность (TalkBack), поведение на HyperOS, разные плотности экрана.

Риск — мелкие недочёты печати, которые в LatinIME-потомках давно вылечены. Его снижает заимствование Apache-кода раскладок и `KeyDetector` из LatinIME или Simple Keyboard.

---

## 5. Рекомендация

**(a) Личный / некоммерческий проект**
1. **Simple Keyboard (форк)**: минимум удаления, ряд цифр и ЙЦУКЕН уже есть, лицензия ничем не связывает.
2. **Свой IME**: если редактор пишется на Compose и нужна одна парадигма UI.
3. **HeliBoard или Fossify**: при согласии открыть код под GPL.
4. **FUTO**: только без распространения за деньги и с сохранением платёжных элементов FUTO. На практике это неудобнее вариантов выше.

**(b) Коммерческий закрытый продукт (Google Play / RuStore)**
1. **Simple Keyboard (Apache-2.0) как форк**: сохранить LICENSE/NOTICE и пометить изменения. Самый быстрый путь к KEYBOARD-01.
2. **Свой IME** с точечным заимствованием Apache-кода из LatinIME/Simple Keyboard: полный контроль и единый стек с редактором. Дороже на 1–3 недели (оценка).
3. **FlorisBoard / AnySoftKeyboard** (Apache-2.0): только при явных причинах (Compose или готовая инфраструктура языков), иначе избыточны.
4. **FUTO** — только при письменной коммерческой лицензии от FUTO Holdings. GPL-проекты исключены.

В обоих вариантах:
- закрытую свайп-библиотеку Google не подключать;
- словари для MVP не нужны; если позже понадобятся, брать только с явной пермиссивной лицензией (CC BY 4.0 Leipzig-вариант — с атрибуцией), без NC и AGPL;
- голосовые части брать как образец из MIT/ISC-проектов (WhisperIME, Transcribro), но не из GPL-проектов (Sayboard).

## Непроверенное (сводно)
- Compose в FlorisBoard; русская раскладка FlorisBoard.
- Происхождение `ru_wordlist.combined.gz` в AOSP и лицензия legacy-словарей HeliBoard.
- Лицензия `futo-org/voice-input` (API: `NOASSERTION`).
- Происхождение Fossify Keyboard от Simple Mobile Tools.
- Состояние LatinIME в ветке `android-latest-release`.
- Все оценки трудозатрат — экспертные, не измерены.
