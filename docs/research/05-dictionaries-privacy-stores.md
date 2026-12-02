# 05 — Словари, приватность, магазины, голосовые данные

2026-11-30. Отвечает на ТЗ p.9 (clipboard), p.14 (персональный словарь), p.15 (источник подсказок 03: «общие словари — с проверенной лицензией»), p.16 (приватность), p.18 («Лицензия / данные») и `questions.md` Q3 (20 голосов для теста).
**Это не юридическая консультация.** Места, где нужен юрист, помечены **[ЮРИСТ]**. Утверждения без первичного источника помечены **[не проверено]**.

## Сводка

1. **Чистый набор словарей для закрытого коммерческого APK:** EN — SCOWL/Hunspell en_US (лицензия типа MIT, нужна только атрибуция) и словари AOSP LatinIME (Apache-2.0). RU — Hunspell ru_RU Лебедева (BSD-3 с условием «помечать изменённые версии») и морфология OpenCorpora (CC BY-SA 3.0). Её кладём **отдельным файлом данных**, и производный бинарный словарь тоже публикуем под CC BY-SA. Код приложения остаётся закрытым. Имена берём из `datacoon/russiannames` (BSD-3), транслитерацию — из платформенного `android.icu.text.Transliterator` (API 29+, Unicode License). Фонетику (Russian Metaphone Каньковского, около пяти правил) пишем сами по описанию алгоритма.
2. **Избегать в APK:** wordfreq-данные и FrequencyWords (CC BY-SA 4.0, а частотная таблица из них почти наверняка «адаптация»), Kelly/Sharoff learner lists (CC BY-**NC**-SA), gramdict/Зализняк (CC BY-**NC**), частотный словарь Ляшевской–Шарова (открытой лицензии нет), AOT-hunspell (LGPL), HeliBoard-зеркало словарей (GPL-3.0 на репо). Частоты для RU берём из Leeds/Sharoff Internet corpus (**CC BY**) или считаем сами.
3. **Clipboard:** на Android 10+ буфер читают только приложение в фокусе и **IME по умолчанию**. Для IME по умолчанию AOSP не показывает тост «вставлено из буфера» (Android 12+). Android 15–16 правил не меняли (официального подтверждения нет). Флаг `EXTRA_IS_SENSITIVE` (Android 13+) обязан ставить автор клипа, и **мы должны его уважать**: такие клипы не сохраняем в историю.
4. **Микрофон:** `InputMethodService` не может сам показать диалог `RECORD_AUDIO`. Нужна прозрачная Activity-«трамплин». Индикатор микрофона (Android 12+) и глобальный тумблер — штатные, обходить нельзя.
5. **Google Play:** политика конфиденциальности **обязательна всем**. Данные, которые не покидают устройство, в Data safety не раскрываются. Prominent disclosure не нужен, пока ничего не уходит с устройства. С 31.08.2026 новые приложения и обновления должны таргетить **API 36**. **RuStore:** разрешения должны соответствовать функциям, рабочая политика конфиденциальности, модерация до 6 дней.
6. **Голос по 152-ФЗ:** запись голоса — это **персональные данные** (ст. 3). **Биометрией** (ст. 11) она становится, только если используется для установления личности. Для бенч-набора на 20 голосов достаточно отдельного письменного согласия по ст. 9 (с 01.09.2025 строго отдельным документом). Данные храним в РФ, если собираем у граждан РФ (ч. 5 ст. 18). **[ЮРИСТ]** нужен для шаблона согласия и для ответа на вопрос, нужно ли уведомлять РКН.
7. **Публичные RU-наборы для бенча:** SOVA (CC BY 4.0), Russian LibriSpeech (public domain в США), Common Voice ru (CC0, но запрещено идентифицировать говорящих и перераспространять), Golos (собственная лицензия Сбера на основе CC BY-SA 4.0, коммерческое использование не запрещено). **OpenSTT — CC BY-NC**: только для внутреннего ресёрча, коммерческий продукт по нему не «тюним» без договора.

---

## 1. Лексические ресурсы RU/EN

### 1.1 Как читать share-alike для закрытого APK

- В CC BY-SA условие ShareAlike действует **только для адаптаций**, а не для коллекций и «простой агрегации» ([CC wiki: ShareAlike interpretation](https://wiki.creativecommons.org/wiki/ShareAlike_interpretation)). Адаптацию можно лицензировать только под BY-SA или совместимой лицензией из закрытого списка (GPLv3, FAL 1.3) ([CC wiki: compatibility](https://wiki.creativecommons.org/wiki/ShareAlike_compatibility), [CC FAQ](https://creativecommons.org/faq/)). Проприетарная лицензия для адаптации невозможна ([Pitt libguide](https://pitt.libguides.com/openlicensing/cc-sharealike)).
- Практический вывод (**[ЮРИСТ]** подтвердить для РФ и для конкретной сборки):
  - Неизменённый BY-SA файл данных, лежащий в APK рядом с закрытым кодом, — это агрегация. Код не заражается, атрибуция обязательна.
  - Скомпилированный из BY-SA данных бинарник (DAWG/trie/наш `.dict`) — почти наверняка адаптация. Он сам должен распространяться под CC BY-SA (с атрибуцией и указанием изменений), но код приложения закрытым остаётся.
  - Так поступают другие проекты: `ruMorph` ставит `MIT AND CC-BY-SA-3.0` и кладёт `LICENSE-DICTIONARY.txt` ([PR](https://github.com/SergeyShk/ruMorph/pull/2)); `flang` собирает словарь на машине пользователя со сверкой sha256 и не хранит его в репо ([PR #643](https://github.com/digitable-lol/flang/pull/643)).
- Минимум для приложения: экран «Лицензии открытых компонентов» с перечнем данных, авторов, лицензий и ссылками на тексты. Производные BY-SA файлы публикуем по ссылке (например, отдельный публичный репозиторий или архив данных).

### 1.2 Таблица ресурсов

| Ресурс | Что даёт | Лицензия | Для закрытого APK | Источник |
|---|---|---|---|---|
| **OpenCorpora** (словарь) | ~390k лемм / ~5M форм, грамматика RU | CC BY-SA 3.0 | Да, как отдельные данные. Производный словарь — под BY-SA, атрибуция | [NLPub](https://nlpub.ru/OpenCorpora), [rulemma](https://rulemma.ru/ecosystem/russian-dictionaries-for-nlp/), [dev-qa (позиция проекта о закрытых продуктах)](https://dev-qa.com/1189364/morphological-dictionary-opencorpora-commercial-project) |
| **pymorphy2/3-dicts-ru** | готовый DAWG из OpenCorpora (rev. 417150) | код MIT, **данные CC BY-SA** | Как OpenCorpora. В метаданных PyPI указан только MIT, это ловушка | [PyPI](https://pypi.org/project/pymorphy3-dicts-ru/), [pymorphy2-dicts](https://github.com/pymorphy2/pymorphy2-dicts) |
| gramdict (Зализняк) | словарь Зализняка | CC BY-**NC** 4.0. Правообладатель заявляет права и на производные, в том числе на OpenCorpora **[не проверено, «asserted»]** | **Нет** | [targum PR #1170](https://github.com/DLangellotti/targum/pull/1170) |
| **Hunspell ru_RU (Лебедев)** | орфография RU | BSD-3-Clause-Modification («modified versions must be clearly marked») | **Да** | [Fedora](https://packages.fedoraproject.org/pkgs/hunspell-ru/hunspell-ru/index.html), [wooorm/dictionaries](https://github.com/wooorm/dictionaries), [Mozilla hg](https://hg.mozilla.org/l10n-central/ru/rev/fda82294ded3) |
| Hunspell ru (AOT) | орфография RU | LGPL | Нежелательно (LGPL на данные трактуется неоднозначно) | [LibreOffice ext](https://extensions.libreoffice.org/en/extensions/show/russian-spellcheck-dictionary.-based-on-works-of-aot-group), [AUR](https://aur.archlinux.org/packages/hunspell-ru-aot) |
| ru-spelling-dictionary (Goudron) | орфография RU, новый | MPL 2.0 (пофайловый копилефт) | Да, но правки в файлах словаря придётся публиковать | [GitHub](https://github.com/Goudron/ru-spelling-dictionary) |
| **SCOWL / Hunspell en_US** | орфография EN | permissive, MIT-подобная («use, copy, modify, distribute and sell … for any purpose»). Сохранять копирайт-нотисы SCOWL, Ispell и Kuenning; UKACD-нотис дословно (касается в основном en_GB/en_CA) | **Да** | [wordlist.aspell.net readme](https://wordlist.aspell.net/hunspell-readme/), [SCOWL-LICENSE](https://github.com/myint/scspell/blob/master/SCOWL-LICENSE.txt) |
| **AOSP LatinIME wordlists** (`dictionaries/*_wordlist.combined.gz`) | EN-список с частотами 0–255, флаги offensive, биграммы. **RU в AOSP-наборе нет [не проверено]** | Apache-2.0 (© AOSP). Происхождение данных Google не раскрывает | **Да**, сохранить Apache NOTICE | [hkr-dictionaries](https://github.com/AnessZurba/hkr-dictionaries), [Zenboard](https://github.com/Zeniths-Space/Zenboard), [makedict_aosp](https://android.googlesource.com/platform/packages/inputmethods/LatinIME/+/7f713e4/tools/dicttool/etc/makedict_aosp?autodive=0%2F%2F%2F%2F%2F%2F%2F) |
| Helium314/aosp-dictionaries (HeliBoard) | зеркало + экспериментальные списки | репо GPL-3.0. `main_*` — AOSP Apache-2.0, experimental — CC BY 4.0 | Брать только `main_*` из исходного AOSP, не из зеркала | [kinetica](https://github.com/jstumfoll2/kinetica) |
| **wordfreq** | частоты RU/EN (Wikipedia, субтитры, новости, книги, Twitter) | код Apache, **данные CC BY-SA 4.0**. Снимок заморожен примерно на 2021 годе (SUNSET). В составе SUBTLEX (EN) по письменному разрешению Brysbaert | Частотная таблица из wordfreq = адаптация → BY-SA. Лучше не класть в APK | [GitHub](https://github.com/rspeer/wordfreq) |
| hermitdave/FrequencyWords | частоты по OpenSubtitles 2016/2018 | код MIT, **контент CC BY-SA 4.0** | как wordfreq | [GitHub](https://github.com/hermitdave/FrequencyWords) |
| **Leeds CTS / Sharoff, Internet corpus RU** (~90M слов, 2005) | частоты лемм и форм | **CC BY** (по Wiktionary — 2.5) | **Да**, только атрибуция | [corpus.leeds.ac.uk/list.html](http://corpus.leeds.ac.uk/list.html), [Wiktionary](https://en.wiktionary.org/wiki/Wiktionary:Frequency_lists/Russian) |
| Kelly lists (Sharoff, RU learner) | частоты для изучающих | CC BY-**NC**-SA 2.0 | **Нет** | [ssharoff.github.io/kelly](https://ssharoff.github.io/kelly/) |
| Ляшевская–Шаров, частотный словарь НКРЯ (2009) | 50k слов, 92M словоупотреблений | открытой лицензии **не найдено**, электронная версия на dict.ruslang.ru | **Нет** без письменного разрешения ИРЯ РАН/авторов | [dict.ruslang.ru](http://dict.ruslang.ru/freq.php) |
| SUBTLEX (US/UK…) | частоты по субтитрам | условия авторов (атрибуция, «похоже на CC BY-SA», по описанию wordfreq). Русского SUBTLEX в wordfreq нет | Нежелательно | [wordfreq README](https://github.com/rspeer/wordfreq) |

### 1.3 Имена (кейс «Роман/роман»)

| Ресурс | Объём | Лицензия | Вывод |
|---|---|---|---|
| **datacoon/russiannames** | 32 134 имени, 48 274 отчества, 375 449 фамилий (parquet) | BSD-3-Clause | **Рекомендую** |
| mdanina/nen-imena-dataset | 1 551 имя, популярность по ЗАГС Москвы | CC BY 4.0 | Да, с атрибуцией. Хорош как приоритетный топ |
| sigpwned/popular-names-by-country | 2 370 имён, все страны | CC0 | Да, но русских имён мало |
| rustemgareev/russian-names (HF) | 12 311 имён с рангами | CC BY-SA 4.0 | Нежелательно |
| Kaggle rai220 | ФИО + пол | Unknown | **Нет** |

Источник: [поиск по датасетам](https://github.com/datacoon/russiannames), [nen-imena](https://github.com/mdanina/nen-imena-dataset), [sigpwned](https://github.com/sigpwned/popular-names-by-country-dataset), [HF](https://huggingface.co/datasets/rustemgareev/russian-names). Списки имён частично есть и в OpenCorpora (грамема `Name`) **[не проверено]**. Важное замечание: регистр «Роман/роман» решает контекст (n-best + модель регистра), а не словарь. Словарь даёт только флаг «может быть именем».

### 1.4 Транслитерация

- **`android.icu.text.Transliterator`** входит в платформу, «Added in API level 29» ([reference](https://developer.android.com/reference/android/icu/text/Transliterator)). Есть `Russian-Latin/BGN`, `Cyrillic-Latin` и обратные ([ICU4J list](https://www.avajava.com/tutorials/lessons/what-are-the-system-transliterators-available-with-icu4j.html), [CLDR guidelines](https://cldr.unicode.org/index/cldr-spec/transliteration-guidelines)). Лицензия ICU/CLDR — Unicode-3.0 **[не проверено, по памяти]**. Ничего не бандлим, APK не растёт. Минус: BGN схлопывает й→i.
- ГОСТ 7.79-2000: `kalenchukov/Transliteration` (Java, MIT) и `zulkar/russian-translit` (Apache-2.0) ([kalenchukov](https://github.com/kalenchukov/Transliteration), [zulkar](https://github.com/zulkar/russian-translit)). Избегать `litwr2/rucnv` (GPL-2).
- Для голосового сценария (EN-термины в русской речи: «пул реквест» → «pull request») стандартная транслитерация почти не помогает. Нужен свой словарь пар «произношение → написание» в персональном словаре (ТЗ p.14) **[вывод автора]**.

### 1.5 Фонетика RU

- Russian Metaphone — алгоритм **П. Каньковского** (не «Каменева»). Оригинальное описание: [web.archive](https://web.archive.org/web/20071107145942/http://kankowski.narod.ru/dev/metaphoneru.htm). Реализации: [pavlo/russian_metaphone](https://github.com/pavlo/russian_metaphone) (Ruby), [Insolita/metaphone](https://github.com/Insolita/metaphone) (PHP), [kolipass/phonetic-lib](https://github.com/kolipass/phonetic-lib) (Java), [max-frai/metaphone-rs](https://github.com/max-frai/metaphone-rs). По статье arXiv в нём около пяти правил ([arXiv 1911.00152](https://arxiv.org/pdf/1911.00152)). Лицензии реализаций **[не проверено]**. Рекомендация: **написать на Kotlin самим по описанию** (алгоритм не охраняется авторским правом, код — да), это примерно 100 строк.
- Для ранжирования барабана полезнее фонетическое расстояние по ASR-путанице (n-best, confusion pairs из бенча), чем Metaphone **[вывод автора]**.

### 1.6 Рекомендуемый чистый набор

| Слой | EN | RU |
|---|---|---|
| Орфография / словник | SCOWL en_US size 60 (+70) | Hunspell ru_RU Лебедева |
| Морфология / формы (ТЗ p.15 «морфологические формы») | — (SCOWL + affix) | OpenCorpora → свой бинарник, **опубликованный под CC BY-SA 3.0** |
| Частоты | AOSP `en_US_wordlist.combined` (Apache-2.0) | Leeds/Sharoff Internet corpus (CC BY); позже свои частоты из бенча |
| Имена | AOSP/SCOWL (имена там уже есть) | datacoon/russiannames (BSD-3) + nen-imena (CC BY) |
| Транслит | платформенный ICU | платформенный ICU (+ GOST: kalenchukov, MIT) |
| Фонетика | Double Metaphone (Apache Commons Codec, Apache-2.0) **[не проверено]** | свой Russian Metaphone |

Риск: opencorpora.org сейчас отдаёт дефолтную страницу nginx (проверено 2026-11-30, а также [targum PR](https://github.com/DLangellotti/targum/pull/1170)). Снимок данных зафиксировать у себя с sha256 и текстом лицензии ([snapshot 2024](https://github.com/quazar-m/pymorphy3-dicts/releases/tag/opencorpora-snapshot-2024)).

---

## 2. Ограничения Android и магазинов

### 2.1 Clipboard (ТЗ p.9, p.16 [13])

- **Android 10:** «Unless your app is the default input method editor (IME) or is the app that currently has focus, your app cannot access clipboard data» ([Android 10 privacy changes](https://developer.android.com/about/versions/10/privacy/changes)). Значит, историю наша клавиатура видит только пока выбрана по умолчанию, а `OnPrimaryClipChangedListener` получает только IME по умолчанию или приложение в фокусе ([grepx/android-clipboard-security](https://github.com/grepx/android-clipboard-security/blob/master/README.md)). Когда IME не выбрана, копии пропускаются. Это нормальное поведение, его надо отразить в UX.
- **Android 12:** при первом `getPrimaryClip()` чужого клипа показывается тост «APP pasted from your clipboard» ([behavior changes 12](https://developer.android.com/about/versions/12/behavior-changes-all), [copy-paste guide](https://developer.android.com/develop/ui/views/touch-and-input/copy-paste)). В исходниках AOSP `ClipboardService.showAccessNotificationLocked` пропускает тост для IME по умолчанию: «Exclude special cases: IME, ContentCapture, Autofill» ([cs.android.com](https://cs.android.com/android/platform/superproject/+/master:frameworks/base/services/core/java/com/android/server/clipboard/ClipboardService.java;l=655), [mirror](https://github.com/aosp-mirror/platform_frameworks_base/blob/master/services/core/java/com/android/server/clipboard/ClipboardService.java)). OEM-прошивки могут вести себя иначе, проверить на Samsung/Xiaomi **[не проверено]**.
- **Android 13:** система сама показывает превью скопированного. Флаг чувствительного содержимого `ClipDescription.EXTRA_IS_SENSITIVE` / `"android.content.extra.IS_SENSITIVE"` ставит **копирующее** приложение ([copy-paste guide](https://developer.android.com/develop/ui/views/touch-and-input/copy-paste)). Для нас: (а) клипы с этим флагом **не сохранять в историю** (менеджеры паролей его ставят); (б) когда сами кладём в буфер чувствительный черновик, флаг ставим.
- **Android 14–16:** официальных изменений по clipboard для IME не найдено. На API 36 правило Android 10 по-прежнему действует ([callstack issue #2685](https://github.com/callstack/agent-device/issues/2685), не первичный источник). Рекомендации по безопасности: [Secure clipboard handling](https://developer.android.com/privacy-and-security/risks/secure-clipboard-handling).
- Предложения для политики clipboard (ТЗ p.18 «лимиты clipboard»): история только текстовая, N≈20–50 записей с TTL (например, 1 час или 24 часа; Gboard держит около часа **[не проверено]**). Не сохранять: sensitive-флаг, текст из полей `TYPE_TEXT_VARIATION_PASSWORD`/`VISIBLE_PASSWORD`/`WEB_PASSWORD`, `IME_FLAG_NO_PERSONALIZED_LEARNING`. Хранить в `noBackupFilesDir` или с `android:allowBackup`/`dataExtractionRules`, исключающими историю. Не логировать **[вывод автора; правила из ТЗ p.16]**.

### 2.2 Микрофон из IME

- `RECORD_AUDIO` — runtime-разрешение. `InputMethodService` не может сам показать системный диалог, поэтому все открытые голосовые IME используют прозрачную Activity-трамплин (`FLAG_ACTIVITY_NEW_TASK` из сервиса) ([MyTypeless](https://github.com/bigbigdata/MyTypeless), [HeliBoard fork PR](https://github.com/alex-kassel/heli-board/pull/7), [dictus issue #307](https://github.com/getdictus/dictus-android/issues/307)). Официального текста Google с этим ограничением не найдено **[не проверено]**. UX: первый тап по микрофону открывает объяснение (prominent disclosure по Play идёт **непосредственно перед** runtime-запросом), затем трамплин. При отказе ведём в настройки приложения.
- Android 12+: индикатор в статус-баре и глобальный тумблер «Доступ к микрофону» ([behavior changes 12](https://developer.android.com/about/versions/12/behavior-changes-all)). Тумблер нужно детектировать и подсказывать пользователю.
- Запись идёт только пока IME видима. Foreground service для записи не нужен, если запись не переживает скрытие клавиатуры **[не проверено]**.

### 2.3 Полноэкранный / extract mode (ТЗ p.3)

- По умолчанию `onEvaluateFullscreenMode()` включает fullscreen только в ландшафте. Режим переопределяется, переоценка — через `updateFullscreenMode()`. Стандартный extract editor стоит над вводом ([InputMethodService](https://developer.android.com/reference/android/inputmethodservice/InputMethodService)). Приложения могут запросить `IME_FLAG_NO_EXTRACT_UI` / `IME_FLAG_NO_FULLSCREEN` в `EditorInfo.imeOptions` **[не проверено по тексту доки, известно по API]**. Наш портретный fullscreen-черновик должен уважать `IME_FLAG_NO_FULLSCREEN` (fallback — высокая, но не полноэкранная панель). Это go/no-go пункт фазы 0 ТЗ.

### 2.4 Google Play

- **Политика конфиденциальности обязательна всем приложениям**: ссылка в Play Console и в приложении, даже если приложение ничего не собирает ([User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311?hl=en)). Микрофон относится к personal and sensitive data.
- **Prominent disclosure** нужен, когда обработка «may not be within the reasonable expectation of the user», и ставится сразу перед согласием или runtime-разрешением (там же). Если всё офлайн и микрофон работает только по нажатию, формально его не требуют, но короткий экран перед `RECORD_AUDIO` всё равно рекомендую. Он же закрывает требования RuStore. Если появится «обучение на правках» с отправкой куда-либо или крэш-репорты с текстом, disclosure обязателен.
- **Data safety:** «Collect means transmitting data from your app off a user's device». Данные, которые обрабатываются только локально, раскрывать не нужно. Эфемерная обработка в памяти тоже не раскрывается ([Data safety help](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en)). Аналитика или крэш-SDK (Firebase и т. п.) это меняет: их надо декларировать, а для клавиатуры они — главный источник претензий. Рекомендация: никаких сторонних SDK.
- Отдельной политики Play для клавиатур не найдено. Применяются общие User Data и Permissions ([Permissions policy](https://support.google.com/googleplay/android-developer/answer/16558241?hl=en-GB)). Исследование приватности клавиатур подчёркивает, что через IME идут пароли и платёжные данные ([TCD, Leith](https://www.scss.tcd.ie/Doug.Leith/pubs/gboard_kamil.pdf)).
- **Target API:** с 31.08.2026 новые приложения и обновления — Android 16 (API 36) ([Play target API](https://support.google.com/googleplay/android-developer/answer/11926878?hl=en-GB)).
- Модели в APK: лимит базового модуля Play и доставка больших файлов через Play Asset Delivery. Тема для отдельного исследования **[не проверено здесь]**.

### 2.5 RuStore

- По официальному блогу: разрешения должны соответствовать функциям, модерация проверяет работу самого приложения, есть требования по категориям, срок до 6 дней ([RuStore blog](https://www.rustore.ru/developer/blog/moderaciya-v-rustore-trebovaniya-sroki-i-etapy-proverki)).
- Агентства добавляют: рабочая политика конфиденциальности по URL, которая соответствует реальной обработке. Каждое опасное разрешение обосновывается. Возрастная маркировка обязательна. RuStore может блокировать версии старше, чем в других магазинах ([cleverence](https://www.cleverence.ru/articles/it-i-razrabotka/-bezopasnost-prilozheniy-v-rustore-rukovodstvo-dlya-kompaniy/), [roboweb](https://roboweb.team/blog/publikaciya-prilozheniya-v-rustore/)). Сам текст правил публикации RuStore первично не прочитан **[не проверено]**. Перед публикацией сверить с консолью разработчика.
- Платежи (если коммерция в РФ) — RuStore Pay и, возможно, 54-ФЗ (там же). **[ЮРИСТ]**

---

## 3. Голос и закон

### 3.1 152-ФЗ: голос — ПДн, но не обязательно биометрия

- Ст. 11: биометрия — сведения о физиологических и биологических особенностях, «на основании которых можно установить его личность и которые **используются оператором для установления личности**» ([ст. 11](https://www.zakonrf.info/zakon-o-personalnyh-dannyh/11/), [разъяснения РКН о фото/видео/биометрии](https://legalacts.ru/doc/razjasnenija-roskomnadzora-o-voprosakh-otnesenija-foto-i/)).
- Позиция РКН по голосу (в пересказе юрфирмы, номера письма нет): если голос не размещается в ЕБС и обрабатывается не для идентификации, к записи применяются общие требования ст. 6 ([Lukash & Partners](https://lukash.partners/article/ob-otnesenii-golosa-k-biometricheskim-personalnym-dannym)). То же вывод для записи звонков ([telecom.perm.ru](https://telecom.perm.ru/2025/06/neobhodimo-li-pri-audiozapisi-telefonnyih-razgovorov-poluchat-pismennoe-soglasie-subekta-na-obrabotku-ego-biometricheskih-personalnyih-dannyih/), [imot.io](https://imot.io/tpost/152fz-recording)). Есть и противоположная позиция «голос уникален, значит биометрия» ([harant Q&A](https://harant.ru/questions/q-72501/)).
- 572-ФЗ (ЕБС): запись голоса входит в виды биометрических данных, которые размещаются в ЕБС ([Lukash](https://lukash.partners/article/ob-otnesenii-golosa-k-biometricheskim-personalnym-dannym), ссылка на ч. 4 ст. 3 572-ФЗ). К нам это не относится, пока мы не делаем идентификацию по голосу.
- **Вывод для продукта:** ASR, который не делает speaker-ID и speaker-эмбеддингов, не обрабатывает биометрию. **Не добавлять** в продукт и бенч распознавание или верификацию диктора и сохранение голосовых эмбеддингов: это переводит обработку в ст. 11 (письменное согласие и т. д.). **[ЮРИСТ]** подтвердить.

### 3.2 20 тестовых голосов (Q3)

Что нужно (**[ЮРИСТ]** проверить шаблон):
- **Отдельное согласие** по ст. 9. С 01.09.2025 его оформляют отдельно от любых других документов (156-ФЗ), иначе согласие считается неполученным. Штрафы — до 700 тыс. руб. ([Гарант](https://www.garant.ru/article/1862510/), [law.ru](https://www.law.ru/news/43017-s-1-sentyabrya-soglasie-na-obrabotku-persdannyh-nujno-oformlyat-otdelnym-dokumentom)). Сотрудникам не вписывать его в трудовой договор и NDA.
- Письменная форма ст. 9 ч. 4 для обычных ПДн обязательна не всегда, но для доказуемости делаем письменную (или ПЭП). Состав по ч. 4 ст. 9 (перечень **по памяти, сверить с актуальной редакцией** [Гарант](https://www.garant.ru/article/1862510/)):
  1. ФИО, адрес, паспортные данные субъекта (для письменной формы);
  2. наименование и адрес оператора (юрлицо или ИП, которое ведёт проект);
  3. **цель**: «оценка качества распознавания речи (тестовый набор); не для идентификации личности»;
  4. **перечень данных**: аудиозапись голоса, текст расшифровки, псевдоним/ID, при желании пол и возрастная группа, модель телефона;
  5. лицо, обрабатывающее по поручению (хостинг стенда, если он сторонний);
  6. действия: запись, хранение, систематизация, использование для прогонов моделей, удаление. Запрет публикации и передачи третьим лицам (или отдельное согласие на передачу — его нельзя смешивать с основным);
  7. **срок** (например, 3 года или до окончания проекта) и **способ отзыва** (email; удаление в течение N дней);
  8. подпись.
- Дополнительно (не по закону, а по здравому смыслу и по аналогии с Common Voice):
  - диктовать **по сценарию**, без реальных ПДн третьих лиц (имена, телефоны, адреса в тексте — вымышленные);
  - файлы называть псевдо-ID, таблицу соответствия ID и ФИО хранить отдельно от аудио;
  - согласие на авторско-смежные права на запись (исполнение) для коммерческого использования бенча **[ЮРИСТ]**.
- **Где хранить:** при сборе ПДн граждан РФ запись, хранение и прочие операции «при сборе» нельзя вести в иностранных базах (ч. 5 ст. 18 в редакции с 01.07.2025) ([chistyisait](https://chistyisait.ru/blog/lokalizatsiya-personalnyh-dannyh-v-rossii-chto-trebuet-ch-5-st-18-152-fz), [pr-cy](https://pr-cy.ru/news/p/10608-novye-trebovaniya-personal-dannye)). Отсюда: **приватный репозиторий на GitLab.com или GitHub (серверы вне РФ) для первичного хранения голосов не годится**. Подходит стенд или хранилище в РФ, git-репозиторий хранит только манифест и хэши, а аудио лежит в РФ-хранилище. Это прямой ответ на Q3: дефолт «приватный репозиторий» менять **[ЮРИСТ]**.
- **Уведомление РКН** (ст. 22) оператор подаёт до начала обработки. В уведомлении указывается место нахождения БД ([pr-cy](https://pr-cy.ru/news/p/10608-novye-trebovaniya-personal-dannye), [ic-tech](https://ic-tech.ru/blog/faq/questions-rkn/chto-ukazat-v-pole-mestonahozhdenie-bazy-dannyh/)). Есть ли исключение для небольшого набора с согласия **[ЮРИСТ]**: исключения ч. 2 ст. 22 сузились в последние годы **[не проверено]**.
- Если говорящие — иностранцы или в ЕС, применяется ещё и GDPR (см. 3.4).

### 3.3 Обработка на устройстве: что остаётся

- Если аудио, текст, словарь и clipboard не покидают устройство, разработчик, скорее всего, не является оператором этих ПДн: он их не собирает и не определяет обработку. Открытого разъяснения РКН именно для on-device обработки не найдено ([pr-cy поиск](https://pr-cy.ru/news/p/10608-novye-trebovaniya-personal-dannye) не покрывает) **[ЮРИСТ]**.
- Всё равно нужны: политика конфиденциальности (Play требует от всех, RuStore — при обработке ПДн), которая честно описывает, что всё остаётся на устройстве; никакой телеметрии с текстом; явный опт-ин для любой выгрузки (крэш-репорты, экспорт словаря JSON по ТЗ p.14 — это действие пользователя, не сбор).
- Как только появится сервер (крэш-лог, облачный ASR, синхронизация), разработчик становится оператором: ст. 18 ч. 5, ст. 22, согласие.

### 3.4 GDPR (EN-пользователи в ЕС), кратко

- Голос — персональные данные. Биометрией по ст. 9 он становится только после «specific technical processing» с целью уникальной идентификации (ст. 4(14), ст. 9(1); recital 51 говорит о фото, по аналогии). EDPB (Guidelines 02/2021 по голосовым ассистентам) называет голос «inherently biometric» и относит его к special category при идентификации ([lexlint art. 9](https://lexlint.io/l/eu-2016-679-9), [reson8 wiki](https://www.reson8.dev/wiki/gdpr-and-voice-data); обзоры вторичные, первоисточник EDPB не прочитан **[не проверено]**).
- Для on-device ASR без speaker-ID режим тот же, что в РФ: без отправки данных обязанности сводятся к прозрачности (политике). Для бенч-голосов резидентов ЕС нужны согласие по ст. 6(1)(a) и уведомление по ст. 13.

---

## 4. Публичные RU-наборы для бенча (дополнение к своим 20)

| Набор | Объём / тип | Лицензия | Для нашего бенча | Источник |
|---|---|---|---|---|
| **Golos** (Сбер) | ~1 240 ч, crowd + farfield | «Public license with attribution and conditions reserved» — **не CC**, переработка CC BY-SA 4.0. Атрибуция; адаптации под лицензию «with the same License Elements» (share-alike); прямого NC нет | Да: внутренний прогон — не распространение. Производные наборы публиковать только под той же лицензией | [OpenSLR 114](https://www.openslr.org/114/), [GitHub, license/en_us.pdf](https://github.com/salute-developers/golos), [Sber](https://developers.sber.ru/portal/products/golos) |
| **SOVA** (RuDevices 101 ч, RuAudiobooksDevices 298 ч, RuYoutube) | реальные устройства | **CC BY 4.0**, коммерция разрешена | **Да**. RuDevices ближе всего к нашему микрофону телефона | [sova-dataset README](https://github.com/sovaai/sova-dataset/blob/master/README.md), [HF](https://huggingface.co/datasets/bond005/sova_rudevices) |
| **Common Voice ru** | крауд, чтение | **CC0**, но условия скачивания запрещают идентифицировать говорящих и (по MDC) **перехостить/перераспространять** | Да, внутренне. В наш репо или стенд для других не выкладывать | [HF CV 9.0](https://huggingface.co/datasets/mozilla-foundation/common_voice_9_0), [MDC datasheet](https://mozilladatacollective.com/datasets/cmu5nqn1h00vwmi07b4dbk085) |
| **Russian LibriSpeech (RuLS)** | ~98 ч аудиокниг LibriVox | **Public Domain in the USA** | Да (но это чтение книг, далеко от диктовки) | [OpenSLR 96](https://openslr.org/96/) |
| **OpenSTT** | ~20k ч (звонки, YouTube, книги) | **CC BY-NC**, коммерция по договору с авторами; radio_2 — PD; VoxForge — GPL-3.0 | **Только внутренний исследовательский замер.** Не тюнить модели продукта, не выкладывать результаты как маркетинг **[ЮРИСТ]**: использование NC-данных для оценки коммерческого продукта — серая зона | [open_stt](https://github.com/rprilepskiy/open_stt), [HF balalaika](https://huggingface.co/datasets/lab260/openstt_balalaika), [arXiv 2006.08274](https://arxiv.org/pdf/2006.08274) |

Рекомендация: в публичный «поддерживающий» бенч брать SOVA RuDevices + Golos crowd/farfield (test-сплиты) + CV ru (test). OpenSTT держать отдельной меткой `nc_internal`. Для EN — LibriSpeech test-clean/other (CC BY 4.0, [OpenSLR 12](https://www.openslr.org/12/) **[не проверено]**) и CV en.

---

## 5. Что вынести владельцу и в ТЗ p.18

1. **Цель — коммерческая?** Тогда все NC-ресурсы (Kelly, gramdict, OpenSTT для тюнинга) вне продукта. FUTO-основа тоже отпадает (см. ТЗ p.16).
2. **OpenCorpora под CC BY-SA:** согласны ли публиковать производный бинарный словарь (не код)? Если нет, RU-морфология остаётся без открытого источника. Тогда остаются Hunspell-аффиксы Лебедева (BSD) для порождения форм, менее полно **[вывод автора]**.
3. **Хранение 20 голосов:** РФ-хранилище, а не GitLab/GitHub. Нужно отдельное согласие и решение юриста по уведомлению РКН.
4. **Политика clipboard:** TTL, лимит, исключение sensitive и password-полей, без бэкапа.
5. **Политика черновиков:** аудио удаляется по завершении сессии (уже в ТЗ p.16). Черновик восстанавливаем только в рамках сессии, без бэкапа. Ни одного стороннего SDK аналитики.
