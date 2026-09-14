# Authorization — Colab runner notebook for the online bridge (tracked provenance record)

**Recorded:** 2026-08-01. This document is the verbatim authorization under which
[`../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`](../notebooks/swm_online_random_walk_bridge_v1_colab.ipynb)
was created, statically validated, and committed, and under which §14 was appended to
[`V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md`](V0_2_ONLINE_RANDOM_WALK_IMPLEMENTATION_PLAN.md).

It is a **provenance record**, not a design document. It authorized the creation of a notebook
only. **No notebook was executed, no formal run was started, no Colab session was opened, and
no confirmatory payload was inspected.** No scientific decision was changed.

Two findings are recorded against it, both reported rather than repaired:

1. The reference notebook's stated SHA-256 (`515fb03b…e3701`) does **not** match any committed
   revision of `experiment/colab/swm_v01_predictor.ipynb`; the version at `HEAD` hashes to
   `5e19c406…ac196`. The file was therefore used only for the operational idioms the prompt
   itself enumerates, never as an authority.
2. At the pinned commit the runner's `formal` subcommand cannot start a formal run — it refuses
   unconditionally after the guard and accepts no `--arm`/`--replicate`. See implementation plan
   §14.4.

It does not modify — and must not be read as modifying — the earlier frozen execution prompts
([Stage B](CLAUDE_CODE_STAGE_B_EXECUTION_PROMPT.md),
[Stage B v2](CLAUDE_CODE_STAGE_B_FIRST_LOOK_V2_EXECUTION_PROMPT.md),
[adaptation-efficiency docs](CLAUDE_CODE_V0_2_ADAPTATION_EFFICIENCY_DOCS.md),
[bridge design](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_DESIGN_PROMPT.md),
[bridge freeze + implementation](CLAUDE_CODE_V0_2_ONLINE_RANDOM_WALK_FREEZE_PROMPT.md)).

Placed in `docs/` to follow the repository's established convention for `CLAUDE_CODE_*`
provenance prompts.

---

Vamos a crear el notebook de Google Colab para ejecutar el experimento formal del puente online v0.1-derived vs v0.2-binocular.

Adjunto `swm_v01_predictor.ipynb`. Úsalo como referencia operativa para:

* autenticación mediante `GITHUB_TOKEN` guardado en los secretos de Colab;
* clonación segura del repositorio;
* retiro del token de la URL remota después del clon;
* preparación de dependencias;
* montaje de Google Drive;
* creación de carpetas fechadas sin sobrescritura;
* comprobación de Git, manifests, hashes y encoder;
* inventario final de artefactos.

El SHA-256 esperado del notebook de referencia es:

`515fb03b6b766ca5a754a3aa2719d5ffe3f70912ec664c09e8bfe49de26e3701`

Verifícalo antes de usarlo como base.

## 1. Alcance

Crea un notebook Colab limpio y ejecutable para:

1. ejecutar primero el smoke test de ingeniería en GPU;
2. verificar sus resultados técnicos;
3. permitir posteriormente una corrida formal individual, correspondiente a un único brazo y una única réplica;
4. escribir todos los resultados y registros directamente en Google Drive;
5. impedir que una ejecución ordinaria inicie accidentalmente las diez corridas formales;
6. no abrir ni evaluar datos confirmatorios.

No ejecutes el notebook ni ninguna corrida formal durante esta tarea. Solo créalo, valídalo estáticamente, incorpóralo al repositorio y súbelo a `origin/main`.

## 2. Autoridad científica y ejecutable

Antes de escribir el notebook, inspecciona como mínimo:

* `docs/results/v0_02/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md`
* `v0_2/experiments/online_random_walk_bridge_v1/online_protocol_registry.json`
* el plan de implementación vigente;
* `docs/results/v0_02/V0_2_SCOPE.md`
* `tools/run_online_bridge.py`
* los módulos `online_*.py`;
* las configuraciones y schemas del puente;
* las pruebas del runner, formal guard, artefactos, seeds, selección y smoke;
* el notebook adjunto.

Autoridades vigentes conocidas:

* protocolo: `swm-orw-1.0`;
* protocol SHA-256:
  `44f83b0f39f0284501b2f8aebbc7d8f3436958d36204035dd3f70f836f5f5f21`;
* implementación validada: commit iniciado por `66f4e15`;
* encoder DINOv2-small esperado, `param_sha256`:
  `00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4`.

Resuelve y registra el SHA completo de `66f4e15`. Confirma que contiene el runner y el protocolo congelado. El notebook debe clonar y ejecutar ese commit exacto, salvo que encuentres evidencia ejecutable de que un commit posterior es necesario para corregir un defecto material. En ese caso, detente y repórtalo antes de cambiar el pin.

Usa las interfaces y comandos existentes. Ejecuta `python tools/run_online_bridge.py --help` y examina las pruebas para determinar los argumentos reales. No inventes flags ni dupliques en el notebook la lógica del runner.

## 3. Qué reutilizar y qué no reutilizar del notebook antiguo

Reutiliza conceptualmente:

* `REPO_DIR = "/content/seed-world-model"`;
* repositorio `https://github.com/patriciomvera/seed-world-model.git`;
* secreto `GITHUB_TOKEN`;
* clonación sin imprimir el token;
* sustitución posterior del remote por la URL pública;
* ejecución desde la raíz del repositorio;
* montaje de `/content/drive`;
* carpeta única por ejecución;
* comprobaciones explícitas de integridad;
* inventario final de artefactos.

No copies la lógica científica antigua. En particular, no debes trasladar:

* el replay de 280.000 transiciones;
* `N_PER_LAYOUT = 10000`;
* entrenamiento de 100.000 pasos;
* plateau o early stopping;
* los manifests históricos `a977...` y `e2b...`;
* `freeze_commit="5b0961b"`;
* la clase DINOv2 implementada dentro del notebook;
* la generación histórica de train/validation;
* `TP.run_training`;
* la evaluación bloqueada de v0.1;
* la visualización sobre un layout de test;
* `prediction_error_sequence.json`;
* ningún acceso al split test o confirmatorio.

El notebook antiguo es infraestructura de referencia, no autoridad para el experimento nuevo.

## 4. Archivo que se debe crear

Usa el directorio de notebooks establecido por el repositorio. Si no existe una convención, crea:

`notebooks/swm_online_random_walk_bridge_v1_colab.ipynb`

El notebook comprometido debe quedar:

* sin outputs;
* sin execution counts;
* sin widget state heredado;
* con metadata mínima de Colab;
* configurado para GPU;
* dividido en celdas cortas y ejecutables en orden;
* con títulos y explicaciones suficientes para evitar errores humanos.

No incluyas secretos, tokens, credenciales ni URLs autenticadas en outputs o artefactos.

## 5. Estructura del notebook

### A. Encabezado y límites

Explica claramente:

* ejecuta automovimiento online en un mundo estático;
* las dos pérdidas no son conmensurables;
* no existe un competence coordinate común;
* el notebook no debe producir un score agregado entre versiones;
* smoke data es no científico;
* el contenido confirmatorio permanece sellado;
* una corrida formal fallida no se reanuda ni repara silenciosamente.

### B. Configuración central

Incluye una sola celda de configuración, idealmente con parámetros Colab:

* `RUN_MODE`, con default `"gpu_smoke"`;
* opciones permitidas: `"gpu_smoke"` y `"formal"`;
* `FORMAL_AUTHORIZED = False`;
* `ARM`, limitado a `v01_derived` o `v02_binocular`;
* `REPLICATE_ID`, limitado a `[0,1,2,3,4]`;
* `PROTOCOL_VERSION = "swm-orw-1.0"`;
* `PROTOCOL_SHA256` con el hash congelado;
* `REQUIRED_RUN_COMMIT` con el SHA completo validado;
* `DRIVE_ROOT`.

Usa como raíz predeterminada:

`/content/drive/MyDrive/SeedModel/online_random_walk_bridge_v1`

Una ejecución formal debe corresponder solamente a un brazo y una réplica. No agregues un botón o una celda que lance automáticamente los cinco seeds y ambos brazos.

### C. Google Drive

Monta Drive y crea una carpeta irrepetible con una estructura equivalente a:

`{DRIVE_ROOT}/{smoke|formal}/{timestamp}_{arm}_replicate-{id}_{commit-corto}/`

Debe usar `exist_ok=False`. Nunca sobrescribas ni reutilices una carpeta previa.

Todos los outputs del runner deben apuntar directamente a esa carpeta de Drive, incluyendo:

* logs;
* configuraciones resueltas;
* manifests;
* curvas completas;
* métricas de exposición fija;
* selection records;
* checkpoints autorizados;
* hashes;
* figuras;
* timings;
* registros de memoria;
* estado final o invalidación.

Los caches de Hugging Face pueden permanecer en `/content`; no son resultados científicos.

### D. Clonación e integridad de Git

Reproduce el patrón seguro del notebook antiguo:

* obtener `GITHUB_TOKEN` desde `google.colab.userdata`;
* no imprimirlo;
* clonar el repositorio;
* retirar el token del remote inmediatamente;
* hacer `fetch`;
* hacer checkout detached del commit formal fijado;
* verificar el SHA exacto;
* verificar working tree limpio;
* registrar commit, remote público y timestamp.

Si ya existe `REPO_DIR`, confirma primero que sea el repositorio correcto. No destruyas silenciosamente trabajo local. En un estado inesperado, detente con un mensaje claro.

No hagas commits ni pushes desde Colab.

### E. Dependencias y GPU

Usa las dependencias declaradas por el repositorio. Instala solamente lo necesario para Colab. No actualices Torch, CUDA o Transformers arbitrariamente.

Registra en Drive:

* Python;
* plataforma;
* `pip freeze`;
* Torch;
* CUDA;
* nombre de GPU;
* `nvidia-smi`;
* memoria GPU;
* NumPy;
* Transformers;
* commit de Git.

La corrida debe detenerse si `torch.cuda.is_available()` es falso. No debe caer silenciosamente a CPU.

### F. Verificaciones antes de ejecutar

Antes del smoke o formal run, verifica:

* commit exacto;
* protocolo y SHA-256;
* registry del protocolo;
* configuración resuelta;
* encoder real;
* `param_sha256` del encoder;
* frozen parameters;
* batch encoder equivalence en el stack GPU actual;
* CUDA activa;
* output directory nuevo;
* formal guard disponible;
* confirmatory data todavía sellada.

Usa las funciones de verificación ya implementadas. No recrees validadores paralelos dentro del notebook.

### G. GPU smoke test

El modo predeterminado debe ser `gpu_smoke`.

Ejecuta el smoke real con DINOv2 mediante el entry point existente y escribe sus artefactos en:

`RUN_DIR/smoke/`

Debe comprobar al menos:

* encoder real y hash correcto;
* equivalencia batch en GPU;
* pérdidas y gradientes finitos;
* ambos entry points;
* streams persistentes;
* comandos intentados emparejados;
* divergencia point-versus-disc;
* contabilidad sin replay;
* selección y figuras;
* tiempos y memoria.

Toda salida smoke debe conservar la marca:

`NON-SCIENTIFIC ENGINEERING SMOKE TEST — DO NOT AGGREGATE`

La verificación exitosa debe establecer una variable de sesión como `GPU_SMOKE_OK = True`. La celda formal debe negarse a correr si el smoke no terminó satisfactoriamente dentro del runtime actual.

No compares desempeño predictivo entre brazos a partir del smoke.

### H. Corrida formal

La ejecución formal requiere simultáneamente:

* `RUN_MODE == "formal"`;
* `FORMAL_AUTHORIZED is True`;
* GPU smoke aprobado en el mismo runtime;
* brazo válido;
* replicate válido;
* commit correcto;
* protocol hash correcto;
* flag formal explícito requerido por el runner;
* hash congelado suministrado al formal guard.

Construye el comando desde una lista de argumentos y ejecútalo con `subprocess`, sin `shell=True`.

Muestra stdout en vivo y escríbelo simultáneamente en un log de Drive. Guarda también el comando sanitizado, sin credenciales.

No alteres desde el notebook:

* 1.000 optimizer updates;
* 256 streams;
* batch 256;
* 32 training layouts;
* 8 streams por layout;
* 256.000 transiciones frescas;
* replay cero;
* validation cada 25 pasos;
* selección posterior a la corrida;
* reglas de tie-break;
* configuración del brazo;
* seeds registrados.

El notebook solamente debe escoger brazo y replicate. Todo lo demás debe provenir de la configuración congelada.

### I. Fallos y durabilidad

Al comenzar, escribe un `run_status.json` con estado `running`.

Si ocurre un fallo:

* registra timestamp;
* exit code;
* etapa;
* error;
* traceback o log;
* estado `invalid_or_incomplete`;
* no crees `RUN_COMPLETE.json`;
* no reanudes;
* no resetees streams;
* no reutilices el directorio.

Una nueva tentativa debe usar un nuevo `RUN_DIR`.

Después de terminar, usa los validadores existentes para comprobar artefactos, hashes, exposición y selection record. Solo entonces crea `RUN_COMPLETE.json`.

### J. Resumen final

La última celda debe mostrar:

* ruta exacta de Drive;
* arm y replicate;
* modo;
* commit;
* protocolo y hash;
* encoder hash;
* estado;
* optimizer steps;
* examples presented;
* generated transitions;
* distinct transitions;
* replay ratio;
* checkpoint seleccionado;
* boundary censoring;
* duración;
* peak host memory;
* peak GPU memory;
* lista de figuras y artefactos.

Puede mostrar las figuras generadas por el runner y las métricas propias de ese brazo. No construyas una curva compartida de pérdidas ni un score agregado v0.1/v0.2.

Incluye una confirmación visible de que ningún payload confirmatorio fue abierto.

## 6. No modificar la infraestructura científica

Este trabajo es para producir el notebook, no para rediseñar el experimento.

No cambies:

* protocolo;
* arms;
* geometría;
* movimiento;
* encoder;
* predictor;
* loss;
* métricas;
* selección;
* seed derivation;
* layouts;
* streams;
* validación;
* formal guard.

Si construir el notebook revela una contradicción material entre el protocolo, la configuración y el runner, detente y repórtala. No la repares ni cambies la decisión científica dentro de esta tarea.

## 7. Validación local

Antes de comprometer:

* inspecciona el notebook completo;
* valida su schema con `nbformat`;
* compila o valida estáticamente todas las celdas Python;
* confirma que no contiene outputs ni execution counts;
* confirma que no contiene secretos;
* confirma que no contiene los hashes históricos de v0.1 como autoridad;
* confirma que no contiene lógica de replay, plateau o early stopping;
* confirma que no abre test ni confirmatory;
* confirma que default es smoke;
* confirma que formal requiere autorización explícita;
* confirma que una celda ordinaria no puede lanzar las diez corridas;
* ejecuta las pruebas focalizadas del online runner, formal guard, hashes y artefactos;
* ejecuta `git diff --check`.

No ejecutes Colab, smoke GPU ni formal training durante esta tarea.

## 8. Documentación, commit y push

Guarda una copia de este prompt siguiendo la convención `CLAUDE_CODE_*` existente.

Actualiza solamente el índice o documentación mínima necesaria para localizar el notebook. No reabras el protocolo ni conviertas la documentación en otra fase de diseño.

Haz un commit focalizado, por ejemplo:

`feat: add Colab runner for online bridge`

Push directo a `origin/main`, sin force push.

## 9. Informe final

Reporta:

* estado inicial;
* archivos autoritativos inspeccionados;
* SHA del notebook base;
* ruta del notebook nuevo;
* SHA-256 del notebook nuevo;
* commit de ejecución fijado;
* protocolo y hash verificados;
* encoder hash esperado;
* ruta de Drive;
* estructura exacta de celdas;
* comando real utilizado para smoke;
* comando real utilizado para formal;
* guardas contra ejecución accidental;
* manejo de fallos;
* artefactos que quedarán en Drive;
* validaciones realizadas;
* pruebas y resultados;
* archivos creados o modificados;
* commit;
* push;
* estado final de Git.

Confirma expresamente:

* no se ejecutó ninguna corrida formal;
* no se ejecutó el notebook;
* no se abrió ningún dato confirmatorio;
* no se modificó ninguna decisión científica.

Después detente.
