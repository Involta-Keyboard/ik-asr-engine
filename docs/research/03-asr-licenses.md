# RESEARCH-01: лицензии ASR-моделей и рантаймов

Дата: 2026-11-30. Охват: модели из `models.yaml` и рантаймы стенда и будущего APK. Технические возможности (стриминг, n-best, NPU) разобраны в отдельном отчёте.

## Сводка

1. **Ни одной NC- или research-only-лицензии в нашем реестре нет.** У всех весов (GigaAM v3, Parakeet v2/v3, Whisper, T-one, Vosk small ru) и всех рантаймов лицензии разрешительные: MIT, Apache-2.0 или CC-BY-4.0. Коммерческий закрытый APK допустим.
2. **GigaAM v3, все четыре варианта**: MIT и у исходных весов (`ai-sage/GigaAM-v3`, GitHub `salute-developers/GigaAM`), и у ONNX-конвертации `istupakov/gigaam-v3-onnx`. Это самая простая база для RU: достаточно copyright и текста MIT на экране лицензий.
3. **Parakeet TDT 0.6B v2 и v3**: CC-BY-4.0, NVIDIA прямо пишет «ready for commercial/non-commercial use». Обязанности такие: указать автора, дать ссылку на лицензию, отметить изменения (конвертация в ONNX и int8 считаются изменением) и не навешивать дополнительных ограничений или технических мер защиты (§2(a)(5)(C)). **Есть неоднозначность**: если веса внутри APK зашифровать или обфусцировать, это может считаться такой «мерой». Рекомендация: класть веса в открытом виде или отдельной загрузкой.
4. **Whisper**: код и веса под MIT. Конвертации CTranslate2 тоже MIT. Расхождение: у `openai/whisper-small` на HF в метаданных стоит `apache-2.0`, а в GitHub MIT. Обе лицензии разрешительные, указываем обе.
5. **T-one** (Apache-2.0) и **Vosk small ru** (Apache-2.0): разрешены. В APK нужны текст Apache-2.0 и отметка об изменениях. NOTICE-файлов в репозиториях не нашлось.
6. **Главный неюридический риск: телеметрия ONNX Runtime.** По `Privacy.md` в установленном у нас колесе `onnxruntime 1.32.0` телеметрия 1DS **включена по умолчанию** в официальных сборках для Linux, macOS, Android и iOS (по сторонним источникам, начиная с 1.29). На Android она использует платформенные идентификаторы устройства. Для офлайн-клавиатуры это неприемлемо. Варианты: сборка с `--no_telemetry`, `ORT_DISABLE_TELEMETRY=1` до инициализации или ORT ≤1.28 (sherpa-onnx, по сторонним данным, несёт 1.28.2). **Стенд сейчас на 1.32.0, переменную нужно выставить и там.**
7. **QNN EP (Qualcomm NPU)**: сами библиотеки ORT под MIT. Но `libQnnHtp.so` и Skel/Stub проприетарные, распространяются под лицензией Qualcomm (AI Hub Model License или AI Stack License, источники расходятся). Право распространять их в APK **не проверено по первоисточнику**. Это блокер для NPU-пути, пока юрист не прочтёт LICENSE внутри `com.qualcomm.qti:qnn-runtime`.

## Матрица

Обозначения: ✅ значит проверено по первоисточнику в этой сессии (HF API `cardData.license`, LICENSE-файл, METADATA установленного колеса). ⚠️ значит не проверено или источники противоречат.

### Веса моделей

| Модель | Точный id / ревизия | Лицензия (SPDX) | Источник | Коммерция | Обязанности в APK | Заметки |
|---|---|---|---|---|---|---|
| GigaAM v3 (ssl, ctc, rnnt, e2e_ctc, e2e_rnnt), оригинал | HF `ai-sage/GigaAM-v3` sha `ec1dc1f0…` (2025-11-19); GitHub `salute-developers/GigaAM` | MIT ✅ | https://huggingface.co/ai-sage/GigaAM-v3 , https://github.com/salute-developers/GigaAM/blob/main/LICENSE («Copyright (c) 2026 Giga») | да | copyright и текст MIT на экране лицензий | Данные: 700k ч русской речи на претрейн плюс «new internal datasets» (колл-центр, музыка, атипичная речь). Лицензии данных не раскрыты; на веса это не влияет, так как правообладатель выпустил их под MIT |
| GigaAM v3, ONNX-конвертация (все 4 варианта, которые тянет onnx-asr) | HF `istupakov/gigaam-v3-onnx` sha `322c3b29…` (2026-02-18), `base_model: ai-sage/GigaAM-v3` | MIT ✅ | https://huggingface.co/istupakov/gigaam-v3-onnx | да | атрибуция и Сберу (оригинал), и конвертеру | Конвертация сделана штатным `gigaam.load_model(...).to_onnx()`; int8 квантует onnx-asr на лету или поставляется в репо |
| Parakeet TDT 0.6B v3, оригинал | HF `nvidia/parakeet-tdt-0.6b-v3` sha `541d1f99…` (2026-08-05) | CC-BY-4.0 ✅ | https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3 , legalcode https://creativecommons.org/licenses/by/4.0/legalcode.en | да («ready for commercial/non-commercial use», ✅ в карточке) | см. раздел «CC-BY-4.0»: автор, ссылка на лицензию, отметка изменений, без доп. ограничений и ТСЗ | Данные: Granary (cc-by-4.0 по HF API ✅; источники YTC, MOSEL, YODAS; YODAS-granary размечен cc-by-3.0 ✅) и NeMo ASR Set 3.0 (LibriSpeech, **Fisher Corpus (LDC, лицензируемый)**, NSC, VCTK, Europarl-ASR, MLS, Common Voice 7, AMI). NC-ограничений на модель NVIDIA не переносит. Fisher и YouTube-источники упоминаем только как документированный факт |
| Parakeet TDT 0.6B v3, ONNX | HF `istupakov/parakeet-tdt-0.6b-v3-onnx` sha `8f23f0c0…` (2026-02-17) | CC-BY-4.0 ✅ | https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx | да | как у оригинала: конвертация остаётся «Adapted Material» и наследует CC-BY | Конвертер своей лицензии поверх не добавляет (и по CC-BY не может ужесточить) |
| Parakeet TDT 0.6B v3, int8 для sherpa-onnx | HF `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8` sha `ed5d7456…` (2026-11-07) | CC-BY-4.0 ✅ | https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8 | да | как у оригинала | В карточке готовая формула атрибуции: «weights are NVIDIA's … CC BY 4.0. This ONNX export was produced by the sherpa-onnx project … Apache-2.0. NVIDIA does not endorse this package.» Её можно брать за образец |
| Parakeet TDT 0.6B v2 (EN), оригинал и ONNX | `nvidia/parakeet-tdt-0.6b-v2` sha `c00e3877…`; `istupakov/parakeet-tdt-0.6b-v2-onnx` sha `0bbb45a3…` | CC-BY-4.0 ✅ | https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2 | да | как у v3 | — |
| Whisper (код и веса) | GitHub `openai/whisper` | MIT ✅ | https://github.com/openai/whisper/blob/main/LICENSE | да | copyright OpenAI и текст MIT | Состав обучающих данных (680k ч из интернета) не раскрыт; лицензионных NC-оговорок в карточке нет |
| Whisper small (HF-карточка) | `openai/whisper-small` sha `973afd24…` | **apache-2.0** в метаданных HF ✅ (против MIT в GitHub) | https://huggingface.co/openai/whisper-small | да | указываем MIT (GitHub); при поставке из HF-репо добавляем текст Apache-2.0 | ⚠️ расхождение метаданных; обе лицензии разрешительные |
| Whisper small, CTranslate2 | `Systran/faster-whisper-small` sha `536b0662…` (так его резолвит faster-whisper 1.2.1 для `small`) | MIT ✅ | https://huggingface.co/Systran/faster-whisper-small | да | MIT (OpenAI и SYSTRAN) | — |
| Whisper large-v3-turbo, оригинал | `openai/whisper-large-v3-turbo` sha `41f01f3f…` | MIT ✅ | https://huggingface.co/openai/whisper-large-v3-turbo | да | MIT | — |
| Whisper large-v3-turbo, CTranslate2 | faster-whisper 1.2.1 резолвит `large-v3-turbo` в `mobiuslabsgmbh/faster-whisper-large-v3-turbo`; HF **редиректит** на `dropbox-dash/faster-whisper-large-v3-turbo` sha `0a363e91…` (2025-11-05) | MIT ✅ | https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo | да | MIT | ⚠️ репозиторий сменил владельца. Пинить `revision` по sha или взять конвертацию `deepdml/faster-whisper-large-v3-turbo-ct2` (MIT ✅, sha `4df90f75…`) |
| whisper.cpp / ggml-веса | HF `ggerganov/whisper.cpp` | MIT ✅ | https://huggingface.co/ggerganov/whisper.cpp | да | MIT | Если Android-путь пойдёт через whisper.cpp |
| T-one (T-Bank) | HF `t-tech/T-one` sha `106f3b0b…` (2025-07-30); у onnx-asr id `t-tech/t-one` | Apache-2.0 ✅ (тег HF, раздел License в карточке, LICENSE в GitHub «Copyright 2025 T-Software DC») | https://huggingface.co/t-tech/T-one , https://github.com/voicekit-team/T-one | да | текст Apache-2.0, отметка изменений; NOTICE в репо нет (404) | Данные: 80k ч, из них 78.5k internal и 2.3k open-source, до 64% псевдоразметки. ⚠️ GitHub API определяет лицензию репозитория как «NOASSERTION» из-за шапки файла, но текст файла Apache-2.0. ⚠️ Штатный декодер с KenLM: сам KenLM под LGPL-2.1 (не проверено в этой сессии). onnx-asr использует greedy CTC без KenLM |
| Vosk small ru | HF `alphacep/vosk-model-small-ru` sha `4d68c401…` (2023-08-08) | Apache-2.0 ✅ | https://huggingface.co/alphacep/vosk-model-small-ru | да | текст Apache-2.0 | По карточке это «Small Zipformer2 model trained with k2-fsa/icefall on Russian data». Данные не раскрыты |

### Рантаймы

| Рантайм | Версия | Лицензия (SPDX) | Источник | Коммерция | Обязанности в APK | Заметки |
|---|---|---|---|---|---|---|
| onnx-asr | 0.12.0 (стенд) | MIT ✅ (METADATA и LICENSE «Copyright (c) 2025 Ilya Stupakov») | https://github.com/istupakov/onnx-asr | да | MIT | Python, только стенд. В APK не попадает |
| onnxruntime (CPU, Python) | 1.32.0 (стенд) | MIT ✅ | https://github.com/microsoft/onnxruntime | да | MIT плюс **ThirdPartyNotices.txt** (6325 строк в колесе: protobuf, Eigen, flatbuffers, re2, abseil, ggml и др.) | ⚠️ **Телеметрия ВКЛ по умолчанию**, см. раздел «Телеметрия ORT» |
| onnxruntime-android (Maven) | будущий APK | MIT (по проекту; AAR отдельно не проверялся ⚠️) | https://onnxruntime.ai | да | MIT и ThirdPartyNotices в экране лицензий | `onnxruntime-mobile` устарел и влит в `onnxruntime-android`. Телеметрия та же |
| ORT QNN EP | `com.qualcomm.qti:onnxruntime-android-qnn` и `com.qualcomm.qti:qnn-runtime` | код EP: MIT; **QNN-библиотеки проприетарные Qualcomm** ⚠️ | https://onnxruntime.ai/docs/execution-providers/QNN-ExecutionProvider.html , https://www.qualcomm.com/developer/software/qualcomm-ai-engine-direct-sdk | ⚠️ не проверено | Неизвестно. Сторонние разборы: POM объявляет «Qualcomm AI Hub Model License», а AAR несёт «AI Stack License»; разрешение распространять внутри приложения есть, но с доп. условиями | Публикация в Maven сама по себе не даёт права распространять. Нужно прочитать LICENSE внутри AAR и LICENSE.pdf SDK. Несовместимо с GPL (у нас GPL нет). Системные QNN-либы из `/vendor` приложению недоступны (не входят в public.libraries) |
| sherpa-onnx | ≥1.12 (extra `sherpa`) | Apache-2.0 ✅ | https://github.com/k2-fsa/sherpa-onnx/blob/master/LICENSE | да | текст Apache-2.0; NOTICE в корне нет (404) | По сторонним PR несёт свой onnxruntime 1.28.2 без 1DS-телеметрии ⚠️. При переходе на ORT ≥1.29 нужна сборка `--no_telemetry` |
| kaldi-native-fbank | (зависимость sherpa-onnx) | Apache-2.0 ✅ | https://github.com/csukuangfj/kaldi-native-fbank | да | текст Apache-2.0 | — |
| faster-whisper | 1.2.1 | MIT ✅ | https://github.com/SYSTRAN/faster-whisper | да | MIT | Python, стенд |
| CTranslate2 | 4.9.1 | MIT ✅ | https://github.com/OpenNMT/CTranslate2 | да | MIT; NOTICE нет | В колесе есть собранные сторонние либы (oneDNN и др.); для сервера это без последствий |
| PyAV (`av`) | 19.0.2 | BSD-3-Clause ✅ | METADATA | да | — (сервер) | ⚠️ Бинарные колёса включают FFmpeg (вероятно LGPL), не проверено. На сервере это ничего не требует; в APK не попадает |
| tokenizers, huggingface_hub | 0.23.3, 2.5.0 | Apache-2.0 (hub ✅ METADATA; tokenizers по проекту ⚠️) | PyPI | да | — (сервер) | — |
| whisper.cpp / ggml | — | MIT ✅ («Copyright (c) 2023-2026 The ggml authors») | https://github.com/ggml-org/whisper.cpp | да | MIT | ggml также входит в ThirdPartyNotices ORT |
| NVIDIA NeMo | только для экспорта (оффлайн) | Apache-2.0 ✅; NOTICE нет | https://github.com/NVIDIA/NeMo | да | не распространяем, в APK нет | — |
| Vosk API | — | Apache-2.0 ✅ (COPYING) | https://github.com/alphacep/vosk-api | да | Apache-2.0 | Не нужен: модель исполняет onnx-asr или sherpa-onnx |

## CC-BY-4.0 (Parakeet): что это значит для закрытого APK

Проверено по legalcode CC-BY-4.0 (§3(a), §2(a)(5)(C)). Это наше прочтение, а не юридическое заключение.

- **Атрибуция** «в любой разумной форме» (§3(a)(2)): имя автора (NVIDIA), copyright-уведомление, ссылка на лицензию, отказ от гарантий, ссылка на исходник (URI). Экран «Лицензии» в настройках клавиатуры подходит. Образец формулы есть в карточке `csukuangfj/...-int8`.
- **Отметка изменений** (§3(a)(1)(B)): конвертация в ONNX, int8-квантизация и fine-tune считаются адаптацией. Пишем: «converted to ONNX and quantized to int8 by …».
- **Нет дополнительных ограничений и ТСЗ** (§2(a)(5)(C)): нельзя запрещать получателю извлекать и использовать сами веса. ⚠️ Шифрование весов в APK или EULA «запрещено извлекать модели» спорны применительно к файлу весов. Рекомендация: веса Parakeet не шифровать, а в EULA сделать оговорку, что сторонние компоненты идут под своими лицензиями.
- Наш собственный код от CC-BY не «заражается»: копилефта нет.
- Патентной оговорки у CC-BY нет (§2(b)(2)). Патентная защита есть только у Apache-2.0.

## Обязанности по типам лицензий

| Лицензия | Закрытый коммерческий APK | Коммерческий сервер-стенд (без раздачи бинарей) |
|---|---|---|
| MIT | copyright и текст MIT «во всех копиях или существенных частях», то есть экран «Лицензии» или файл в assets | ничего (код не распространяется) |
| Apache-2.0 | копия лицензии; NOTICE, если он есть у компонента (в проверенных репо его нет); пометка в изменённых файлах; патентная лицензия прекращается при патентном иске к контрибуторам | ничего; патентный пункт действует |
| CC-BY-4.0 | см. раздел выше | при раздаче весов или их загрузке клиентам действует атрибуция. Если только ASR через API, веса не «шарятся» и атрибуция формально не требуется, но в UI стенда её лучше показать |
| ORT ThirdPartyNotices | включить текст в экран лицензий (Eigen под MPL-2.0 без модификаций, остальное BSD/MIT/Apache) | ничего |
| Qualcomm QNN | ⚠️ по тексту их лицензии, до проверки не распространять | при серверном использовании не применимо |

## Телеметрия ORT (не лицензия, но блокер для офлайн-клавиатуры)

Из `onnxruntime/Privacy.md` в колесе 1.32.0 стенда (✅ прочитано локально):

- «Telemetry is turned **ON** by default in the official builds»: Linux, macOS, **Android**, iOS через 1DS SDK по HTTPS. «Android and iOS retain the SDK's platform device IDs.»
- Отключение: `--no_telemetry` при сборке; `ORT_DISABLE_TELEMETRY=1` до инициализации; API отключает только неосновные события, и минимальное init-событие может уйти раньше.
- По сторонним источникам ⚠️: по умолчанию с 1.29; 1.28.x последняя версия без 1DS. В Python переменная читается при импорте. В C++ событие ProcessInfo уходит при создании `Ort::Env`, то есть до опт-аута через API.

Действия:
1. Стенд: прописать `ORT_DISABLE_TELEMETRY=1` в окружении контейнера `ik-engine`.
2. APK: собирать ORT с `--no_telemetry` или держать sherpa-onnx с его ORT 1.28.2. Дополнительно проверять отсутствие сетевых вызовов, лучше всего держать приложение без permission `INTERNET`.
3. Privacy.md также требует уведомлять пользователей, если телеметрия включена. Проще её не включать.

## Неоднозначности и рекомендации

| Что | Риск | Что делать / замена |
|---|---|---|
| Parakeet CC-BY и шифрование весов в APK | средний, юридический | не шифровать веса; атрибуция по образцу. Если нужна полная свобода, то для RU GigaAM (MIT), для EN Whisper (MIT) |
| QNN-библиотеки Qualcomm | высокий для NPU-пути | юристу прочитать LICENSE в `qnn-runtime` AAR; до этого держать CPU (XNNPACK) и GPU. NNAPI в Android 15 объявлен устаревшим (⚠️ из общих знаний) |
| Телеметрия ORT ≥1.29 | высокий (приватность клавиатуры) | `--no_telemetry` или ORT 1.28.x; на стенде сразу `ORT_DISABLE_TELEMETRY=1` |
| Whisper-small: apache-2.0 на HF против MIT в GitHub | низкий | указать обе лицензии |
| T-one: GitHub «NOASSERTION» | низкий (текст Apache-2.0) | ссылаться на LICENSE-файл и карточку HF |
| `mobiuslabsgmbh` → `dropbox-dash` | низкий (MIT), но риск цепочки поставки | пинить `revision` по sha или хранить свою копию весов |
| Данные обучения: Fisher (LDC) и YouTube-корпуса у Parakeet; внутренние датасеты у GigaAM и T-one; нераскрытые у Whisper | низкий: правообладатели выпускают веса без NC | фиксировать в реестре; NC-оговорок в карточках нет |
| KenLM (LGPL-2.1) в штатном декодере T-one | низкий, только если тащить его в APK | использовать greedy CTC или свой декодер; LGPL в APK требует динамической линковки и возможности замены |
| FUTO (вне этой матрицы) | высокий, см. ТЗ p.16: Source First License 1.1 | отдельная задача; в ASR-цепочке FUTO не участвует |

## Предложение для `models.yaml`

Добавить в каждую запись поля `license`, `license_url`, `upstream` и `revision` (sha из таблицы выше). Тогда экран «Лицензии» в APK и отчёты стенда будут собираться из реестра, а не вручную.
