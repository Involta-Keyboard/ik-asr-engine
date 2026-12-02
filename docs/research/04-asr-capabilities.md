# 04 — Технические возможности ASR-рантаймов для on-device клавиатуры (RU+EN)

Дата: 2026-11-30. Контекст: ТЗ p.11–p.17, разбор ТЗ §3/§6 и вопросы Q6/Q7 (приватные документы, спросить владельца), реестр `models.yaml`.

## Сводка

1. **Главная новость: GigaAM-v4 (2026-11, MIT).** Одна модель на 238M параметров распознаёт RU и EN, по заявлению авторов умеет настоящий streaming (160/320/640 мс) и имеет две головы, e2e и raw. В sherpa-onnx он уже экспортирован: пакет `sherpa-onnx-nemo-transducer-punct-giga-am-v4-ru-en-2026-11-28`. Но экспорт только **offline и только e2e-голова**. По собственной таблице GigaAM на русском v4 лучше v3 на 35%, а в RU-таблице авторов Parakeet Ultra отстаёт сильно (средний WER 12.84 против 5.99). Модели нет в нашем реестре, её нужно добавить первой.
2. **n-best нет ни в одном релизном рантайме для наших кандидатов.** В sherpa-onnx 2.0.3 modified_beam_search держит `max_active_paths` гипотез, но наружу отдаёт одну лучшую (код ниже). Два PR, которые выставляют n-best (#3859 и #3953), открыты и не влиты. #3859 покрывает и NeMo-декодер (GigaAM/Parakeet), но биндинги только у Python. whisper.cpp и faster-whisper n-best тоже не отдают.
3. **Hotwords работают в sherpa-onnx для всех наших transducer'ов**: GigaAM v3/v4 RNNT и Parakeet TDT, offline и streaming NeMo, при `decoding_method=modified_beam_search`. Словарь можно задать на поток: `createStream(hotwords)` есть и в Kotlin. Для BPE-моделей нужен `bpe.vocab`, в пакетах GigaAM его нет, но он генерируется скриптом. Для CTC (GigaAM CTC, T-one) hotwords нет, beam search тоже нет: только greedy или FST/HLG.
4. **NPU на Xiaomi 17 (Snapdragon 8 Elite Gen 5, SM8850, Hexagon v81, 12/16 ГБ).** Реалистичный путь только один: собственный QNN-бэкенд sherpa-onnx. CI экспортирует под SM8850 Parakeet TDT v3, но только offline, только greedy и с фиксированными окнами 3…30 с. Готового QNN-экспорта GigaAM нет. NNAPI deprecated с Android 15. Для ORT QNN EP на Android нет готовой сборки, он требует квантованных моделей со статическими формами. **Рабочий план — CPU int8.** Параллельные замеры Parakeet v3 int8 в sherpa-onnx на Snapdragon 8+ Gen 1: RTF 0.12 и 1.3 ГБ пиковой памяти. У стокового int8-энкодера заметная потеря точности.
5. **Whisper small/turbo на телефоне годится только как второй проход.** Опубликованный бенч whisper.cpp на Android: энкодер окна 30 с занимает 0.17 с для small и около 1 с для turbo, плюс 7–11 мс на каждый токен. Устройство в бенче не названо. Prompt и beam в whisper.cpp есть, n-best нет.
6. **Рекомендация по Q6:** следующий бэкенд стенда — **sherpa-onnx (pip 2.0.3)**. Первыми моделями ставим GigaAM v4 e2e RNNT, GigaAM v3 e2e RNNT/CTC и Parakeet v3 int8, режимы greedy и modified_beam_search+hotwords. Для n-best на стенде нужна сборка из ветки PR #3859 или своя beam/prefix-beam поверх ONNX-логитов (оценки трудозатрат в §5). **Рекомендация по Q7:** классический ранжировщик на признаках, без LLM. Регистр даёт e2e-голова, омонимы типа «Роман/роман» решает tiny-BERT (rubert-tiny2, MIT). Qwen 0.5B не укладывается в 100 мс на касание, его можно запускать только в фоновом префетче.

Метки: **[src]** — проверено чтением исходников (коммиты ниже); **[doc]** — первичная документация или карточка модели; **[рассчёт]** — моя оценка; **[не проверено]** — нужно подтвердить.

Прочитанные исходники (shallow clone в scratchpad, код не запускался):
- `k2-fsa/sherpa-onnx` @ `f5c335b` (2026-11-30), `SHERPA_ONNX_VERSION "2.0.3"` (CMakeLists.txt:38)
- `salute-developers/GigaAM` @ `e9bbf2e` (2026-11-27)
- `ggml-org/whisper.cpp` @ `9f255e3` (2026-11-30)

---

## 0. Целевое устройство: Xiaomi 17

| Параметр | Значение | Источник |
|---|---|---|
| SoC | Qualcomm **SM8850 Snapdragon 8 Elite Gen 5**, 3 нм; 2×4.6 ГГц Oryon V3 + 6×3.62 ГГц; GPU Adreno 840 | [GSMArena](https://m.gsmarena.com/xiaomi_17-ampp-14134.php), [mi.com spec](https://www.mi.com/in/product/xiaomi-17/specs/) |
| NPU | Hexagon, **HTP arch v81**, soc_id 87, VTCM 8 МБ | sherpa-onnx `scripts/qnn/device_info.py:14` [src] |
| RAM | 12 ГБ LPDDR5X (глобальная и индийская версии); 12/16 ГБ (Китай) | [fonearena](https://www.fonearena.com/blog/476449/xiaomi-17-price-specifications-global.html), [GSMArena](https://m.gsmarena.com/xiaomi_17-ampp-14134.php) |
| ОС | HyperOS 3 на Android 16 | там же |
| Оговорка | Notebookcheck называет реализацию 8 Elite Gen 5 в Xiaomi 17 «underwhelming»: компактный корпус и троттлинг | [Notebookcheck](https://www.notebookcheck.net/Xiaomi-17-review-A-compact-Android-smartphone-heralding-a-new-era.1150243.0.html) |

Android 16 означает, что NNAPI уже deprecated: «deprecated in Android 15» ([developer.android.com](https://developer.android.com/ndk/guides/neuralnetworks)).

---

## 1. Поддержка кандидатов в sherpa-onnx

### 1.1 GigaAM

Официальные экспорты собирает CI-воркфлоу `.github/workflows/export-nemo-giga-am-to-onnx.yaml` [src]. Скрипты лежат в `scripts/nemo/GigaAM/`, пакеты публикуются в HF `csukuangfj/<name>` (наличие проверено через HF API 2026-11-30):

| Пакет sherpa-onnx | Тип в sherpa | Голова | Файлы |
|---|---|---|---|
| `sherpa-onnx-nemo-ctc-giga-am-v3-russian-2025-12-16` | offline NeMo CTC | raw (символы) | `model.int8.onnx` |
| `sherpa-onnx-nemo-ctc-punct-giga-am-v3-russian-2025-12-16` | offline NeMo CTC | **e2e** (регистр + пунктуация) | `model.int8.onnx` |
| `sherpa-onnx-nemo-transducer-giga-am-v3-russian-2025-12-16` | offline NeMo transducer | raw | `encoder.int8.onnx`, `decoder.onnx`, `joiner.onnx` |
| `sherpa-onnx-nemo-transducer-punct-giga-am-v3-russian-2025-12-16` | offline NeMo transducer | **e2e** | то же |
| **`sherpa-onnx-nemo-transducer-punct-giga-am-v4-ru-en-2026-11-28`** | offline NeMo transducer | **e2e**, ru+en | то же; HF-репо обновлено 2026-11-29 |

Подробности:
- int8 только у энкодера, decoder и joiner в fp32 (они маленькие). Квантизация `quantize_dynamic` [src: `export-onnx-rnnt-v4-punct.py:8,162`].
- Экспорт v4 сделан **в offline-режиме**: «Full-context (offline) mode of the dual-mode Zapformer encoder» [src: `scripts/nemo/GigaAM/export-onnx-rnnt-v4-punct.py:63`]. Экспортирована только голова `e2e` [там же, `head = model.heads["e2e"]`], метаданные `model_type=EncDecRNNTBPEModel`, `is_giga_am=1`, `language="Russian, English"` [там же, :144–158].
- **Streaming GigaAM v4 в sherpa-onnx нет** [src: экспортного скрипта streaming-варианта нет]. Streaming есть в самом репо GigaAM: `gigaam.load_model("v4_rnnt", streaming=True, future_context_ms=160)` и ONNX-раннер `OnnxGigaAMStreaming` [src: GigaAM `gigaam/onnx_utils.py:745`, README:97–103, :164–171]. Это Python-референс. Для Android раннер придётся писать самим поверх onnxruntime-android (§5).
- Авторы GigaAM меряют streaming v4 RNNT на русском (средний WER по 9 наборам): 160 мс — 9.53, 320 мс — 8.52, 640 мс — 7.85. Для сравнения, T-one CTC+LM (300 мс) — 17.93 [doc: GigaAM `evaluation.md:51–67`]. Offline v4 RNNT — 5.99, v3 RNNT — 9.51, Parakeet Ultra — 12.84 [doc: `evaluation.md:13–27`]. Это цифры авторов, в ТЗ (p.11) прямо сказано, что победителя выбирает наш стенд.
- Лицензия весов MIT ([GigaAM LICENSE](https://github.com/salute-developers/GigaAM/blob/main/LICENSE), HF `ai-sage/GigaAM-v4` cardData.license=mit).
- Временные метки: transducer- и CTC-результаты sherpa несут `timestamps` по токенам [src: `offline-transducer-decoder.h:19–21`]. Пословные метки строим сами склейкой BPE (у нас это делает `words_from_tokens`).

### 1.2 Parakeet TDT 0.6B v3
- Официальные пакеты `sherpa-onnx-nemo-parakeet-tdt-0.6b-v3` (fp32) и `-int8`, один **offline transducer** (TDT) [doc: `scripts/nemo/parakeet-tdt-0.6b-v3/README.md`]. Запуск: `OfflineRecognizer.from_transducer(..., model_type="nemo_transducer")`. Поток (stream) несёт `durations` — они валидны только для TDT.
- **Streaming нет** (из README пакета: «one offline transducer»). Ограничение из того же README: длинное аудио резать по паузам на куски по 15–20 с, иначе растут WER и память.
- **QNN (NPU):** CI экспортирует v2/v3 под все SoC из `device_info` (включая SM8850) с окнами `num_seconds ∈ {3,5,8,10,13,15,18,20,23,25,28,30}` [src: `.github/workflows/export-parakeet-tdt-qnn.yaml:21–22`, `.github/scripts/export-qnn/generate_parakeet_tdt.py:22–23`]. Есть ли эти бинарники в релизах, я не проверял **[не проверено]**. На QNN поддерживается только greedy: «Only greedy_search is supported for parakeet TDT QNN» [src: `csrc/qnn/offline-recognizer-parakeet-tdt-qnn-impl.h:145–147`]. Значит, на NPU нет ни hotwords, ни beam.
- Лицензия весов CC-BY-4.0, атрибуция обязательна.
- Другие стриминговые NeMo в sherpa: `nemotron-3.5-asr-streaming-0.6b` (многоязычный, чанки 80…1120 мс, есть QNN-экспорт) [src: `scripts/nemo/nemotron-3.5-asr-streaming-0.6b/README.md`]. По замеру GigaAM на русском у него WER 22–28%, так что кандидатом он не является [doc: `evaluation.md:62–66`].

### 1.3 Whisper small / turbo
- sherpa-onnx: `OfflineRecognizer` (whisper) поддерживает **только greedy_search** [src: `csrc/offline-recognizer-whisper-impl.h:54–60`]. Опции prompt/initial_prompt в `OfflineWhisperModelConfig::Register` нет [src: `offline-whisper-model-config.cc:47–96`]. Есть сегментные и токенные метки времени (DTW по cross-attention) [src: `offline-recognizer-whisper-impl.h:200–300`]. Язык задаётся на поток (CHANGELOG 2.0.2, #4189). Есть QNN-экспорт Whisper [src: `.github/workflows/export-whisper-qnn.yaml`].
- whisper.cpp — см. §4.

### 1.4 T-one (T-Bank)
- `sherpa-onnx-streaming-t-one-russian-2025-09-08`: **streaming CTC**, `model.onnx` [src: `.github/workflows/c-api.yaml:845`]. Endpointing починен в 2.0.2 (#4157).
- Онлайн-CTC в sherpa декодирует только greedy или FST [src: `csrc/online-recognizer-ctc-impl.h:334`]. Hotwords и n-best нет.

### 1.5 Android-доступность sherpa-onnx
- Готовый AAR лежит в релизах GitHub: `sherpa-onnx-2.0.3.aar`. Есть и JitPack-координаты `com.github.k2-fsa:sherpa-onnx:2.0.3` [src: `jitpack.yml`]. Kotlin-API идёт внутри AAR через симлинки `kotlin-api` [src: CLAUDE.md репо].
- Kotlin `OfflineRecognizerResult` содержит `text, tokens, timestamps, lang, emotion, event, durations, words` и **не содержит `ys_log_probs`** [src: `sherpa-onnx/kotlin-api/OfflineRecognizer.kt:5–19`]. У Python это поле есть [src: `python/csrc/offline-stream.cc:97`], у C API тоже (`float *ys_log_probs`) [src: `c-api/c-api.h:1527`]. Значит, пословная уверенность для барабана в Kotlin требует либо патча JNI (несколько строк), либо работы через C API.
- Конфиг Kotlin: `decodingMethod`, `maxActivePaths=4`, `hotwordsFile`, `hotwordsScore=1.5f`, а также `createStream(hotwords: String)` для словаря на сессию [src: `OfflineRecognizer.kt:183–186, 224`].
- Квантизация: все официальные пакеты распространяются в int8 (dynamic quantization ORT). Для Parakeet есть публичные измерения, по которым стоковый int8-энкодер теряет точность (§3.3).

---

## 2. Streaming, timestamps, n-best, hotwords, beam

### 2.1 n-best — точный ответ по коду

**sherpa-onnx 2.0.3: n-best не выставлен ни в одном API (Python, C, Kotlin).**
- Результат декодера содержит одну гипотезу на поток: `struct OfflineTransducerDecoderResult { tokens; timestamps; durations; ys_log_probs; }` [src: `csrc/offline-transducer-decoder.h:15–30`].
- NeMo modified_beam_search (это путь GigaAM и Parakeet) держит `max_active_paths` гипотез (`MergeAndPrune`), но в конце берёт `std::max_element` по `log_prob` и выбрасывает остальные [src: `csrc/offline-transducer-modified-beam-search-nemo-decoder.cc:495–511`]. Поэтому n-best — это патч примерно на 30 строк в этом месте плюс протаскивание поля через `OfflineRecognitionResult` и биндинги.
- `grep -ri "nbest|n_best|alternative"` по `csrc`, `c-api`, `python/csrc`, `jni`, `kotlin-api` находит ноль релевантных совпадений [src].
- Открытые PR:
  - [#3859](https://github.com/k2-fsa/sherpa-onnx/pull/3859) «Expose N-best hypotheses from offline transducer modified beam search». Статус **open**. Добавляет `OfflineRecognitionResult::hypotheses` (text/tokens/timestamps/durations/ys_log_probs/score) и опцию потока `num_return_paths` через `SetOption`. Покрывает **оба** декодера, включая NeMo. Биндинги только Python. Мейнтейнер (csukuangfj) сначала попросил доказать выигрыш, потом попросил перейти на `SetOption`; автор отчитался, что сделано, и привёл −4.11% относительной ошибки на JSUT с реранкером.
  - [#3953](https://github.com/k2-fsa/sherpa-onnx/pull/3953). Статус **open, changes requested**. По ревью Copilot, NeMo и QNN там возвращают пустой список.
  - Issue [#4164](https://github.com/k2-fsa/sherpa-onnx/issues/4164): для CTC n-best нет, Kotlin отдаёт один результат.
- Streaming (online) n-best: ни PR, ни issue не нашёл.

**GigaAM (родной пакет)**: декодирование только greedy, в `gigaam/` нет ни `beam`, ни `nbest` [src: grep по `gigaam/`]. **onnx-asr** (текущий бэкенд стенда): тоже greedy, это уже зафиксировано в analysis §3.

### 2.2 Hotwords / contextual biasing
- Официальная документация: «Only transducer models support hotwords», нужен `modified_beam_search`, greedy не поддерживает hotwords ([docs hotwords](https://k2-fsa.github.io/sherpa/onnx/hotwords/index.html)).
- NeMo transducer offline: `modified_beam_search` + `hotwords_file`, а для BPE ещё `bpe_vocab` [src: `csrc/offline-recognizer-transducer-nemo-impl.h:51–72`]. Hotwords на поток задаются через `CreateStream(hotwords)`, фразы разделяются `/` [там же, :120–158]. Буст применяется при выборе top-k токенов в NeMo-beam, в том числе для TDT [src: `offline-transducer-modified-beam-search-nemo-decoder.cc:353–369, 468–490`]. Добавлено в PR [#3077](https://github.com/k2-fsa/sherpa-onnx/pull/3077). Баг «modified_beam_search теряет речь на TDT» (~20% пустых или галлюцинаций) исправлен в 2.0.2 ([#4084](https://github.com/k2-fsa/sherpa-onnx/pull/4084)), **поэтому нужна версия ≥ 2.0.2**.
- Streaming NeMo transducer: `modified_beam_search` поддерживается ([#3895](https://github.com/k2-fsa/sherpa-onnx/pull/3895)), но LM fusion для него не реализован [src: `csrc/online-recognizer-transducer-nemo-impl.h:61–67`]. Для GigaAM это неважно: стримингового экспорта всё равно нет.
- **Единицы моделирования** [src: `csrc/utils.cc:104–215`]:
  - `bpe` — нужен `bpe.vocab`, который делается из SentencePiece-модели скриптом `scripts/export_bpe_vocab.py`. Подходит для **Parakeet v3** и **GigaAM v3-e2e/v4-e2e**: у них SentencePiece-токенизаторы; у v4 это `e2e_tokenizer.model` в HF `ai-sage/GigaAM-v4`. В пакетах sherpa для GigaAM `bpe.vocab` **нет** (проверено по списку файлов HF), его надо сгенерировать.
  - `cjkchar` — хотворд разбивается на UTF-8 символы. Формально подходит для **символьных** моделей GigaAM v3 raw (ctc/rnnt), у которых словарь — кириллические буквы. Как это работает с токеном пробела GigaAM **[не проверено]**: границы слов во фразе при таком разбиении теряются.
  - Есть обходной путь: фраза, заданная готовыми токенами из `tokens.txt` (начинается с `▁`), используется как есть [src: `utils.cc:152–160`].
  - Хотворды матчатся по токенам **с учётом регистра**. Для e2e-моделей (регистр в словаре) пишем канонический вид («GitHub», «Роман») **[не проверено, следует из механики]**.
- CTC (GigaAM CTC, T-one): **hotwords нет**. Offline CTC — это только greedy или FST-граф (`ctc_fst_decoder_config.graph`, HLG/TLG) [src: `csrc/offline-recognizer-ctc-impl.h:187–218`]. Там же стоит `// TODO(fangjun): Support android to read the graph from` [src: :188]: чтение графа из assets на Android не поддержано, путь к файлу на диске, вероятно, работает **[не проверено]**.

### 2.3 Матрица возможностей

Обозначения: ✔ есть в релизе; ✖ нет; ◐ частично или с оговоркой; PR — только в открытом PR.

| Модель × рантайм | Streaming | Timestamps | n-best | Hotwords | Beam | Регистр/пункт. | Android prebuilt | NPU |
|---|---|---|---|---|---|---|---|---|
| **GigaAM v4 e2e RNNT × sherpa-onnx 2.0.3** | ✖ (экспорт offline) | токены ✔ | ✖ (PR #3859 ◐, только Python) | ✔ bpe, нужен bpe.vocab | ✔ modified_beam | ✔ | ✔ AAR | ✖ |
| GigaAM v4 RNNT × родной GigaAM ONNX | ✔ 160/320/640 мс | слова ✔ | ✖ | ✖ | ✖ greedy | ✔ e2e и raw | ✖ (Python; Android — свой раннер) | ✖ |
| GigaAM v3 e2e RNNT × sherpa | ✖ | токены ✔ | ✖ (PR) | ✔ bpe | ✔ | ✔ | ✔ | ✖ |
| GigaAM v3 e2e CTC × sherpa | ✖ | токены ✔ | ✖ | ✖ | ✖ (greedy/FST) | ✔ | ✔ | ✖ |
| GigaAM v3 raw RNNT × sherpa | ✖ | токены ✔ | ✖ (PR) | ◐ cjkchar [не проверено] | ✔ | ✖ | ✔ | ✖ |
| GigaAM v3 raw CTC × sherpa | ✖ | токены ✔ | ✖ | ✖ | ✖ | ✖ | ✔ | ✖ |
| **Parakeet TDT v3 × sherpa (CPU)** | ✖ | токены + durations ✔ | ✖ (PR) | ✔ bpe (≥2.0.2) | ✔ | ✔ | ✔ | — |
| Parakeet TDT v3 × sherpa QNN | ✖ (окна 3…30 с) | ◐ | ✖ | ✖ | ✖ greedy only | ✔ | ◐ (сборка с QNN SDK) | ✔ HTP SM8850 [не проверено на устройстве] |
| Parakeet TDT v3 × whisper.cpp `parakeet-cli` | ✖ | сегменты | ✖ | ✖ | ✖ | ✔ | ✖ (пример CLI) | ◐ Vulkan/Hexagon эксп. |
| Whisper small/turbo × sherpa | ✖ | сегменты + токены (DTW) | ✖ | ✖ | ✖ greedy | ✔ | ✔ | ◐ QNN-экспорт есть |
| **Whisper small/turbo × whisper.cpp** | ◐ (окна, пример `stream`) | токены ✔ | ✖ (beam внутри, наружу 1) | ◐ `initial_prompt` / grammar / logits-callback | ✔ beam_size/best_of | ✔ | ◐ пример `whisper.android` (JNI) | ◐ Vulkan / ggml-hexagon эксп. |
| Whisper × faster-whisper (стенд) | ✖ | слова ✔ | ✖ | ◐ hotwords через prompt | ✔ | ✔ | ✖ (нет Android) | ✖ |
| T-one × sherpa | ✔ streaming CTC | токены ✔ | ✖ | ✖ | ✖ | ✖ | ✔ | ✖ |
| onnx-asr (стенд, все выше) | ✖ | токены (моменты эмиссии) | ✖ | ✖ | ✖ | по модели | ✖ | ✖ |

---

## 3. NPU/GPU на Android для SM8850

### 3.1 Что существует
| Путь | Статус | Применимость к нам |
|---|---|---|
| **sherpa-onnx собственный QNN-бэкенд** (`csrc/qnn/*`, не ORT EP) | Есть offline-модели: Parakeet TDT, Parakeet CTC, zipformer, SenseVoice, Whisper, Moonshine, paraformer. Online — NeMo transducer (nemotron) и zipformer [src: `ls csrc/qnn`]. Документация: SoC от SM8350 до SM8850, нужен QNN SDK, на устройство копируются либы и выставляется `ADSP_LIBRARY_PATH` ([docs QNN](https://k2-fsa.github.io/sherpa/onnx/qnn/index.html)) | Parakeet v3 — да, но greedy и фиксированные окна. **GigaAM — нет**: нужен свой wrapper по образцу `scripts/nemo/qnn/parakeet-tdt/wrapper.py`, 1–2 недели [рассчёт] |
| ORT **QNN EP** | На Android prebuilt нет: «Pre-built Packages (Windows Only)», собирать из исходников. HTP «only supports quantized models» (uint8/uint16 QDQ), «does not support models with dynamic shapes» ([ORT QNN EP](https://onnxruntime.ai/docs/execution-providers/QNN-ExecutionProvider.html)) | Для conformer-энкодеров переменной длины нужен паддинг до фиксированных окон и QDQ-квантизация с калибровкой. Это проект, а не флажок |
| ORT **NNAPI** EP | NNAPI deprecated в Android 15 ([Android NDK](https://developer.android.com/ndk/guides/neuralnetworks)); sherpa его принимает (`provider=nnapi`) [src: `csrc/provider.cc`] | Не закладываться |
| ORT **XNNPACK** EP | sherpa принимает `provider=xnnpack` [src: `csrc/provider.cc`] | Ускорение для int8-dynamic трансформеров не гарантировано, мерить [не проверено] |
| GPU (Adreno 840) | В списке провайдеров sherpa нет GPU-EP для Android (cpu/cuda/coreml/xnnpack/nnapi/trt/directml/spacemit/openvino) [src: `csrc/provider.cc`]. whisper.cpp: Vulkan (эксп.), ggml-hexagon для Android — эксп. ([whisper.rn PR #337](https://github.com/mybigday/whisper.rn/pull/337)) | Не на критическом пути |
| Qualcomm AI Hub (QNN context binary) | Whisper-Small на «8 Elite»: энкодер 65 мс, декодер ~8.3 мс/токен; Large-v3-Turbo: энкодер ~300 мс, ~6.7 мс/токен ([qualcomm/Whisper-Small](https://huggingface.co/qualcomm/Whisper-Small), [qualcomm/Whisper-Large-V3-Turbo](https://huggingface.co/qualcomm/Whisper-Large-V3-Turbo)) | Отдельный рантайм (QNN/LiteRT), не наш стек. Ориентир того, что NPU даёт Whisper |

**Вывод:** для GigaAM и Parakeet MVP на CPU int8 реалистичен. Parakeet на NPU через sherpa QNN можно попробовать как эксперимент лаборатории (ТЗ p.12: «runtime и поддержка NPU/GPU — по фактическим результатам»). Для GigaAM NPU сейчас означает инвестицию в свой экспорт.

### 3.2 Опубликованные цифры на Android (CPU)
| Модель / рантайм | Устройство | RTF | Пик памяти | Источник |
|---|---|---|---|---|
| Parakeet v3 int8 (sherpa export), sherpa 2.0.1, 4 потока | Xiaomi Pad 6 Max 14, **Snapdragon 8+ Gen 1** | **0.12** | 1.3 ГБ | [fyychs card](https://huggingface.co/fyychs/parakeet-tdt-0.6b-v3-nbits-sherpa-onnx) (2026-11-22) |
| то же, 4-bit / 8-bit / fp32 | то же | 0.18 / 0.20 / 0.19 | 1.8 / 1.9 / 3.2 ГБ | там же |
| то же int8 | Pixel 9 Pro Fold (Tensor G4) | 0.31 (троттлинг; 0.21 ранее) | 1.6 ГБ | там же |
| Parakeet v3 int8 (MatMul-only), sherpa 2.0.1 CLI | Redmi Note 9 Pro (SD 720G) | 0.183 (клип 10 с), загрузка 4.6 с | 1076 МБ | [Geode card](https://huggingface.co/Maximilian228/Geode-STT-parakeet-v3) |
| Whisper small / turbo, sherpa-onnx | Android, вероятно слабое устройство (4 ГБ) | 0.41 / 0.60 | — | [VoicePing](https://voiceping.net/en/blog/research-offline-speech-transcription-benchmark/) |
| GigaAM v3/v4 на Android | — | **не найдено** | — | — |

### 3.3 Качество int8
- По карточке fyychs, sherpa-int8-энкодер Parakeet v3 сделан как «dynamic quantization, one scale per tensor» и «loses most of far-field speech». На FLEURS-клипе int8 даёт 3.5–4.5% неверных слов против 2.5–3.5% у fp32 и 1.5–3% у 4-bit.
- По карточке Geode, стоковый int8 стоит «up to 6 WER points (de 11.3 → 5.4, uk 8.8 → 5.7)». Исправление — квантовать только веса MatMul (QInt8), conv и LSTM оставить в fp32.
- Следствие для стенда: каждую модель ставим в реестр **в двух квантизациях** (sherpa-int8 и MatMul-only int8 или fp32). Иначе на стенде будем мерить артефакт квантизации, а не модель. Для GigaAM v4 энкодер в sherpa тоже квантован через `quantize_dynamic` [src: `export-onnx-rnnt-v4-punct.py:162`], то же семейство рисков **[не проверено на RU]**.

### 3.4 Оценка для Xiaomi 17 [рассчёт, не проверено]
- Parakeet v3 int8: RTF 0.12 на 8+ Gen 1. У 8 Elite Gen 5 одноядерный Geekbench около 3.5k против примерно 1.7k у 8+ Gen 1, так что ожидаю **RTF ~0.05–0.08** до троттлинга. Финализация 10-секундной фразы займёт 0.5–0.8 с, это укладывается в «≤1 с», но без запаса. Значит, финализировать надо **инкрементально по VAD-сегментам**, а не перекодировать всю сессию после «Стоп» (на стенде сейчас именно так, analysis §4 п.4).
- GigaAM v4 (238M, примерно в 2.6 раза меньше Parakeet) должен дать RTF ~0.02–0.04 и ~0.4–0.6 ГБ RSS. На M5 у v3 было 325 МБ.
- Псевдо-streaming с шагом 0.8 с над окном до 15 с на CPU выполним для обеих моделей. Настоящий streaming есть только у GigaAM v4 (родной раннер) и у T-one.

---

## 4. whisper.cpp на Android (small / turbo)

- API: `initial_prompt`, `carry_initial_prompt`, `prompt_tokens`; `beam_search.beam_size`, `greedy.best_of`; `token_timestamps`, `dtw_token_timestamps`; `suppress_regex`; `logits_filter_callback`; GBNF `grammar_rules` с `grammar_penalty` [src: `whisper.cpp/include/whisper.h:122, 480–588`]. Через prompt и logits-callback можно сделать biasing словаря, через grammar — ограничение вывода.
- **n-best:** до `WHISPER_MAX_DECODERS` декодеров (beam/best_of) [src: `src/whisper.cpp:7051–7066`], но в результат попадает `best_decoder_id`, остальные последовательности наружу не выходят [src: `src/whisper.cpp:7227`]. n-best можно получить патчем (декодеры доступны внутри `whisper_full_with_state`) **или** запуском с `best_of=N` и температурой — но это сэмплы, а не n-best.
- Android: пример `examples/whisper.android` (JNI) с рекомендацией «tiny or base models for running on an Android device» [src: `examples/whisper.android/README.md`]. Готового AAR нет.
- Латентность: в [whisper.rn PR #337](https://github.com/mybigday/whisper.rn/pull/337) (устройство не названо) энкодер small занимает ~166 мс, turbo ~950–1010 мс, декодер 7–11 мс/токен. Мой пересчёт [рассчёт]: фраза на 30 токенов у small занимает ~0.4–0.5 с, у turbo ~1.3–1.5 с. Энкодер Whisper всегда работает на 30-секундном окне, поэтому короткий отрезок слова для барабана стоит не дешевле полного окна. **Turbo не укладывается ни в «первый текст ≤1 с», ни в 100 мс барабана**, small — только как асинхронный второй проход.
- Кстати, в whisper.cpp появился `examples/parakeet-cli` (Parakeet TDT v3 в GGUF) [src: `examples/parakeet-cli/README.md`]. Сейчас это CLI-пример без beam и hotwords.

---

## 5. Если n-best нужен: варианты и трудозатраты [рассчёт]

| # | Вариант | Что даёт | Стенд (Python) | Android | Трудозатраты |
|---|---|---|---|---|---|
| A | **Взять PR #3859** (или свой минимальный патч в `offline-transducer-modified-beam-search-nemo-decoder.cc:495`: вместо `max_element` — top-N после `MergeAndPrune`) | n-best для GigaAM RNNT и Parakeet TDT вместе с hotwords, с ts и log-probs по токенам | сборка wheel из ветки: 0.5–1 дня | + JNI/Kotlin-поле `hypotheses`, сборка своего AAR (`build-android-arm64-v8a.sh`): 2–3 дня; потом поддерживать форк, пока апстрим не вольёт | **3–5 дней** |
| B | **Своя beam search поверх ORT** (encoder → кэш `encoder_out`; decoder/joiner вызывает наш код, MAES/modified beam для RNNT/TDT) | n-best, hotwords, **перекодирование отрезка без повторного энкодера**: держим `encoder_out` фразы в памяти и гоняем beam с другим словарём или весом только на кадрах слова | numpy + onnxruntime: 3–4 дня | Kotlin/C++ поверх `onnxruntime-android`: 1–2 недели | **2–3 недели** суммарно |
| C | **CTC prefix beam search + KenLM** (по типу pyctcdecode / flashlight-text) над CTC-логитами GigaAM v3/v4 CTC | n-best и hotwords (pyctcdecode умеет), а также дешёвые пословные альтернативы из top-k по кадрам в интервале слова | pyctcdecode: 1–2 дня | C++ декодер (flashlight-text, MIT) через JNI: ~1 неделя; в sherpa CTC-логиты наружу не выходят, нужен прямой ORT | **1–2 недели** |
| D | Whisper n-best патчем whisper.cpp | n-best для второго прохода | — | 2–3 дня | низкий приоритет (латентность) |

Рекомендованный порядок: **A на стенде сразу**, это дешёвый способ измерить, сколько n-best даёт top-5/oracle (ТЗ p.13). Если прирост есть, на Android идём в **B**: он даёт n-best и «повторное декодирование» (источник 02) за единицы миллисекунд, поскольку энкодер не перезапускается. Это единственный путь, на котором источник 02 укладывается в 100 мс на перекодирование по касанию [рассчёт: joiner/decoder на ~10–50 кадрах слова × beam 4–8 займут ≤10 мс].

---

## 6. Малая локальная модель регистра/ранжирования (ТЗ p.15 источник 04, Q7)

| Вариант | Размер | Латентность на 5 кандидатах [рассчёт] | Что решает | Лицензия |
|---|---|---|---|---|
| **Классический ранжировщик** (логрегрессия/GBDT по признакам: акустический log-prob слова, согласие источников, вес словаря, фонетическая близость, история правок, n-gram LM) | КБ | <1 мс | ранжирование барабана, калибровка порога автозамены (p.15) | своя |
| n-gram LM (KenLM, малая RU/EN модель или своя по пользовательской лексике) | 10–100 МБ | <1 мс на кандидата | контекстный признак для ранжировщика | KenLM — LGPL-2.1 (рантайм; проверить совместимость при статической линковке) |
| e2e-голова ASR (GigaAM v3/v4 e2e, Parakeet) | 0 | 0 | регистр и пунктуация уже в выходе | MIT / CC-BY-4.0 |
| **rubert-tiny2** (как классификатор «имя/не имя» по контексту для пар вроде «Роман/роман») | 29M | ~5–15 мс CPU int8 | омонимы-имена, регистр в двусмысленных местах | MIT ([HF](https://huggingface.co/cointegrated/rubert-tiny2)) |
| RUPunct small/medium (BERT, пунктуация + регистр RU) | ~30M / ~100M+ | ~10–40 мс | восстановление регистра и пунктуации для raw-моделей | MIT ([HF](https://huggingface.co/RUPunct/RUPunct_small)) |
| kontur-ai/sbert_punc_case_ru | ~ruBERT-base (~180M) | ~50–100 мс | то же | Apache-2.0 ([HF](https://huggingface.co/kontur-ai/sbert_punc_case_ru)) |
| 1-800-BAD-CODE/xlm-roberta_punctuation_fullstop_truecase (ONNX, 47 языков вкл. ru/en) | ~280M | ~100+ мс | регистр + пунктуация RU/EN одной моделью | Apache-2.0 ([HF](https://huggingface.co/1-800-BAD-CODE/xlm-roberta_punctuation_fullstop_truecase)) |
| sherpa-onnx punctuation (ct-transformer zh-en; online cnn-bilstm **en**) | — | — | **RU нет** | [src: `csrc/offline-punctuation-*`, пакет `sherpa-onnx-online-punct-en-2024-08-06`] |
| Qwen2.5-0.5B / Qwen3-0.6B (llama.cpp / MLC, Q4) как скорер кандидатов | ~0.4 ГБ | скоринг 5 кандидатов с контекстом ~100–200 токенов prefill: **~0.2–1 с** на CPU телефона [не проверено] | семантический реранк | Apache-2.0 ([Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)) |

**Рекомендация по Q7:** LLM сейчас не нужен. Если обходиться без LLM, источник 04 собирается так:
1. Ранжировщик на признаках. Обучаем его на журнале правок (p.14), до этого веса задаём руками.
2. Регистр и пунктуацию берём из e2e-голов. Отдельная модель пунктуации нужна только для raw-моделей.
3. Для омонимов-имён отдельный узкий классификатор на rubert-tiny2, если стенд покажет, что «Роман/роман» — заметный класс ошибок. Parakeet на смоуке уже ошибся (analysis §6).

Qwen 0.5B не помещается в бюджет 100 мс на касание, это рассчёт с пометкой «не проверено». Если LLM и понадобится, то только как фоновый префетч сразу после финализации для слов с низкой уверенностью (ТЗ p.15: «подготовить варианты до касания»). Сначала его нужно замерить на Xiaomi 17.

---

## 7. Рекомендация для стенда (Q6)

1. **Следующий бэкенд — `sherpa-onnx` (pip `sherpa-onnx==2.0.3`, ≥2.0.2 обязательно из-за фикса TDT-beam #4084).** Реализовать `OfflineRecognizer.from_transducer(..., model_type="nemo_transducer")` и `from_nemo_ctc`. Capability-флаги: `beam=modified_beam_search`, `hotwords` (если transducer и есть `bpe_vocab`), `timestamps`, `token_logprobs`. Флаг n-best — по факту сборки.
2. **Реестр, первая волна:**
   - `gigaam-v4-e2e-rnnt` (sherpa, int8) — **новый кандидат №1 для RU и RU/EN**;
   - `gigaam-v3-e2e-rnnt` / `-ctc` (sherpa) — паритет с текущими onnx-asr-замерами;
   - `parakeet-tdt-0.6b-v3` (sherpa-int8 и fp32 или MatMul-only int8 — §3.3);
   - `t-one` (sherpa streaming) — планка latency.

   Для каждой BPE-модели сгенерировать `bpe.vocab` (`scripts/export_bpe_vocab.py` из `e2e_tokenizer.model` / Parakeet tokenizer) и проверить hotwords на парах «гит хаб → GitHub», «инволта → Involta» (p.14).
3. **n-best:** собрать wheel из ветки PR #3859 как отдельный флейвор образа движка и прогнать top-5/oracle (p.13) в режимах greedy, beam и beam+n-best. Если прирост есть, на Android идти вариантом B (§5).
4. **GigaAM v4 streaming:** отдельная задача на стенде через родной `OnnxGigaAMStreaming` (Python). Проверить, даёт ли настоящий streaming с 320/640 мс «первый текст» лучше нашего псевдо-стриминга при сопоставимом WER. Это нужно до решения портировать раннер на Android.
5. onnx-asr оставить для быстрого скрининга новых экспортов. Цифры между onnx-asr и sherpa сверить на одном наборе: фронтенды фич отличаются, например n_fft у GigaAM [src: `offline-recognizer-transducer-nemo-impl.h:243–254`].

---

## 8. Что подтверждается только на реальном Xiaomi 17

1. RTF, «первый текст» и финализация для GigaAM v4/v3 и Parakeet v3 в sherpa-onnx AAR на CPU int8 при 2/4/6 потоках; троттлинг на 2–5 минутах речи (ТЗ p.12). Цифры с 8+ Gen 1 и M5 переносить нельзя.
2. Пиковая RSS и холодный и тёплый старт (загрузка энкодера: 4.6 с на SD 720G у Parakeet), а также выгрузка IME при нехватке памяти.
3. Время modified_beam_search (beam 4–8) плюс hotwords по сравнению с greedy на устройстве; деградация от больших списков hotwords.
4. Потеря точности sherpa-int8 против fp32 или MatMul-int8 на наших 20 записях с телефонного микрофона, в том числе для GigaAM.
5. Работоспособность QNN-пути: Parakeet v3 на HTP v81 (бинарь под SM8850, библиотеки QNN в APK, `ADSP_LIBRARY_PATH` в контексте IME-процесса, разрешения HyperOS). Реальный выигрыш по латентности и энергии.
6. XNNPACK против CPU EP в sherpa на Oryon V3.
7. Батарея и температура при непрерывной диктовке; поведение при уходе в фон и потере фокуса.
8. Латентность варианта B (beam по кэшированному `encoder_out`) для барабана — проверка цели ≤100 мс.
9. whisper.cpp small как второй проход: реальная задержка и галлюцинации на коротких отрезках.
10. Латентность tiny-BERT и, если дойдёт, Qwen 0.5B (llama.cpp) на CPU телефона.

---

## Ссылки

- sherpa-onnx: https://github.com/k2-fsa/sherpa-onnx (коммит `f5c335b`, v2.0.3); hotwords https://k2-fsa.github.io/sherpa/onnx/hotwords/index.html ; QNN https://k2-fsa.github.io/sherpa/onnx/qnn/index.html
- PR/issues: #3859 https://github.com/k2-fsa/sherpa-onnx/pull/3859 , #3953 https://github.com/k2-fsa/sherpa-onnx/pull/3953 , #3077 https://github.com/k2-fsa/sherpa-onnx/pull/3077 , #3895 https://github.com/k2-fsa/sherpa-onnx/pull/3895 , #4084 https://github.com/k2-fsa/sherpa-onnx/pull/4084 , #4164 https://github.com/k2-fsa/sherpa-onnx/issues/4164
- GigaAM: https://github.com/salute-developers/GigaAM (коммит `e9bbf2e`), HF https://huggingface.co/ai-sage/GigaAM-v4 ; пакеты sherpa https://huggingface.co/csukuangfj/sherpa-onnx-nemo-transducer-punct-giga-am-v4-ru-en-2026-11-28
- Parakeet: https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3 ; Android-замеры https://huggingface.co/fyychs/parakeet-tdt-0.6b-v3-nbits-sherpa-onnx , https://huggingface.co/Maximilian228/Geode-STT-parakeet-v3
- ONNX Runtime QNN EP: https://onnxruntime.ai/docs/execution-providers/QNN-ExecutionProvider.html ; NNAPI deprecation: https://developer.android.com/ndk/guides/neuralnetworks
- whisper.cpp: https://github.com/ggml-org/whisper.cpp (коммит `9f255e3`); whisper.rn bench https://github.com/mybigday/whisper.rn/pull/337 ; Qualcomm AI Hub https://huggingface.co/qualcomm/Whisper-Small , https://huggingface.co/qualcomm/Whisper-Large-V3-Turbo ; VoicePing https://voiceping.net/en/blog/research-offline-speech-transcription-benchmark/
- Xiaomi 17: https://m.gsmarena.com/xiaomi_17-ampp-14134.php , https://www.mi.com/in/product/xiaomi-17/specs/ , https://www.notebookcheck.net/Xiaomi-17-review-A-compact-Android-smartphone-heralding-a-new-era.1150243.0.html
