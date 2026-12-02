# ik-asr-engine — ASR-движок Involta Keyboard

Часть Involta Keyboard — голосовой Android-клавиатуры с распознаванием речи на устройстве.
Здесь живёт серверный движок для сравнения моделей: реестр локальных ASR-моделей
(CPU/GPU), HTTP API в диалекте OpenAI `verbose_json`, WS-псевдостриминг, барабан
подсказок, плейграунд на `/` и CLI бенчмарка `ik-bench`.

| Путь | Что |
|---|---|
| `ik_engine/` | пакет движка (`ik-engine` — сервер, `ik-bench` — бенчмарк) |
| `models.yaml` | реестр моделей — данные; id здесь = `model` в API = провайдер `ik-<id>` на стенде |
| `bench/datasets/` | манифесты наборов (`smoke-tts` — синтетика, только проверка конвейера) |
| `bench/reports/` | отчёты `ik-bench run` (JSON/CSV/MD), генерируются, руками не правятся |
| `docs/research/` | разборы лицензий, основ IME, возможностей ASR, словарей и приватности |

## Запуск

```bash
uv venv -p 3.12 .venv && VIRTUAL_ENV=.venv uv pip install -e '.[cpu,whisper,sherpa,whispercpp,bench,test]'
.venv/bin/pytest -q            # live-тесты (-m live) идут только для весов, уже лежащих в кэше
IK_ENABLED_MODELS=gigaam-v4-e2e-rnnt,gigaam-v3-e2e-rnnt,parakeet-tdt-0.6b-v3,whisper-small \
  .venv/bin/ik-engine          # → http://127.0.0.1:8090/
.venv/bin/ik-bench run --manifest bench/datasets/smoke-tts/manifest.jsonl \
  --models gigaam-v4-e2e-rnnt --out bench/reports
```

- GPU: установить `'.[gpu,whisper]'` и задать `IK_DEVICE=cuda`.
- Веса: кэш Hugging Face (`$HF_HOME`) на закреплённой `revision`; загрузки по URL (FUTO ggml)
  и сгенерированный `bpe.vocab` — в `$IK_CACHE_DIR` (по умолчанию `~/.cache/ik-engine`,
  в образе `/models/ik`).
- Hotwords: поле формы `hotwords=GitHub,Involta` переключает sherpa-трансдьюсеры на
  `modified_beam_search` для этого запроса; что реально отработало, пишет `x_ik.decoding`.
- Docker: `docker build -t ik-engine .` (GPU — см. шапку `Dockerfile`).

## Связанные репозитории

- `ik-android` — сама клавиатура (форк Simple Keyboard, sherpa-onnx + GigaAM v4 на устройстве).
- `ik-stand` — веб-стенд сравнения ASR (Stapel-монолит); собирает этот движок из соседнего
  чекаута `../ik-asr-engine` и ходит к нему по внутренней сети compose.

## Лицензия

Apache-2.0, см. `LICENSE` и `NOTICE`. Модели скачиваются во время работы и в репозиторий
не входят; лицензия каждой записана в `models.yaml`.
