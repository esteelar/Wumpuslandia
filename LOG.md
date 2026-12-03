# Log del proyecto: agente que juega a Geometry Dash

## 0. Cómo usar este documento (leer primero)

Este archivo es la fuente de verdad del proyecto. Lo leen las personas del equipo y sus asistentes de IA, junto con `SETUP.md`.

**Instrucciones para cualquier IA que lea esto:**
- Responde en español. Los mensajes de commit se escriben en inglés (convención propuesta por Daniel, pendiente de confirmar por el grupo).
- Trata como acordado solo lo que aparece en la sección 3. Todo lo de la sección 4 es propuesta y lo de la sección 6 está abierto: puedes sugerirlo y explicarlo, pero no lo presentes como decidido ni lo cambies sin que la persona lo confirme con el grupo.
- Ayuda a la persona solo con los archivos de su parte (sección 2). No propongas editar archivos de otra persona: si hace falta un cambio ahí, díselo para que lo hable con su responsable.
- Si la persona toma una decisión o cambia algo, recuérdale apuntarlo en este log (decisiones, cambios en el código o experimentos).
- Si algo no está claro en este documento, dilo y pregunta, en lugar de inventarlo.

## 1. Resumen del proyecto

- **Objetivo:** un agente autónomo que supera niveles de Geometry Dash sin intervención humana, decidiendo cuándo saltar a partir del estado interno del juego.
- **Método (README inicial, prioritario sobre la propuesta):** aprendizaje por refuerzo con SARSA(λ), es decir, SARSA con trazas de elegibilidad. Encaja en "Interaction-Based Learning" del temario.
- **Propuesta de trabajo (PDF):** habla de visión por computador, aprendizaje no supervisado con redes neuronales, clustering y búsqueda. El README concretó el método. Se cubre la parte no supervisada con clustering de estados y se descartan de momento redes neuronales y visión (ver sección 3).
- **Juego base:** clon en Python de Ansh Singh (licencia MIT, https://github.com/AnshSingh16/Geometry_dash_clone_game), en `GD_Clon/`. Su código está en `GD_Clon/src/`.
- **Entregables:** un ejecutable y una memoria con metodología, datos y resultados.
- **Objetivos de la propuesta que hay que cumplir:** (1) un agente que decida cuándo saltar, (2) entrenar y comparar estrategias para maximizar el progreso, con niveles de dificultad creciente, (3) evaluar la generalización a disposiciones de obstáculos nuevas. Objetivo mínimo: completar al menos un nivel sin intervención humana.

## 2. Equipo y reparto (sorteo al azar)

| Persona | Parte | Archivos |
|---|---|---|
| Estel | 1. Entorno | `env.py` |
| Under | 2. Agente SARSA(λ) | `agent.py` |
| Daniel | 3. Discretización y clustering del estado | `state.py` |
| Jaime | 4. Niveles, entrenamiento, evaluación y entrega | `train.py`, `evaluate.py`, `demo.py`, `levels/train/`, `levels/test/`, ejecutable, README |

Reglas del reparto:
- Cada archivo tiene un solo responsable, y solo él lo edita. Los conflictos de Git aparecen cuando dos personas editan el mismo archivo.
- `LOG.md` lo editan todos: cada uno añade filas al final de las tablas que le toquen, con commits pequeños y haciendo antes `git pull`.
- Cada uno escribe en la memoria la sección sobre su parte. Quién ensambla la memoria y escribe introducción y conclusiones está por decidir (sección 6).

Dependencias: el agente (2) y el entrenamiento (4) necesitan el entorno (1) y la discretización (3) para funcionar de punta a punta, pero cada uno puede empezar antes con datos de mentira (secciones 4 y 5).

## 3. Decisiones tomadas (confirmadas)

| Fecha | Quién | Decisión | Motivo |
|---|---|---|---|

| 2026-11-21 | Grupo | Juego base: clon de Ansh Singh (MIT) en `GD_Clon/` | Acceso al estado interno, simple, niveles en `.json` |
| 2026-11-21 | Daniel | `pygame-ce` en lugar de `pygame` | `pygame` 2.6.1 no compila en Python reciente |
| 2026-11-21 | Daniel | Incluir clustering de estados (aprendizaje no supervisado) | Cubrir el apartado no supervisado de la propuesta; método concreto por decidir; se comparará con la discretización simple |
| 2026-11-21 | Grupo | Descartar de momento redes neuronales y visión por computador | El estado interno ya está disponible, el estado es pequeño y las redes aún no están en el temario; se retomarán solo si sobra tiempo |
| 2026-11-29 | Grupo | Reparto por sorteo: Estel (entorno), Under (agente), Daniel (discretización y clustering), Jaime (niveles, entrenamiento, evaluación y entrega) | Un responsable por archivo, trabajo en paralelo y pocos conflictos de Git |
| 2026-12-03 | Daniel | K-means implementado a mano con numpy, sin scikit-learn; clustering gerárquico descartado  | Evitar una dependencia nueva |


## 4. Contrato entre piezas (PROPUESTA, pendiente de confirmar por el grupo)

Esta sección describe cómo encajan las cuatro partes. Hasta que el grupo la confirme, es el supuesto de trabajo por defecto. Al confirmar o cambiar algo, pasarlo a la sección 3.

### 4.1 Estructura de carpetas

```
GD_Clon/
  src/          juego original + env.py, state.py, agent.py, train.py, evaluate.py, demo.py
  levels/       los 2 niveles originales (main.py carga todos los .json de esta carpeta)
  levels/train/ niveles nuevos de entrenamiento (main.py no los ve)
  levels/test/  niveles nuevos de prueba para la generalización
  results/      tablas aprendidas, CSV de entrenamientos y gráficas
```

Los módulos nuevos van en `src/` porque el juego importa `settings`, `player`, `level`, etc. desde su misma carpeta. Las rutas a niveles y resultados deben construirse a partir de __file__ (como hace state.py con RESULTS_DIR), no de la carpeta desde la que se lance el script

### 4.2 Flujo de un entrenamiento

```python
env = GDEnv("../levels/train/nivel_a.json", seed=0)
agent = SarsaLambdaAgent(alpha=..., gamma=..., lam=..., epsilon=...)
discretize = Discretizer("bins")    # o "kmeans" tras discretize.fit(datos, k)
for episodio in range(N):
    raw = env.reset()
    s = discretize(raw)
    a = agent.choose(s)
    agent.start_episode()           # pone las trazas a cero
    terminado = False
    while not terminado:
        raw2, r, terminado, info = env.step(a)
        s2 = discretize(raw2)
        a2 = agent.choose(s2)
        agent.update(s, a, r, s2, a2, terminado)
        s, a = s2, a2
```

### 4.3 Entorno (`env.py`, Estel)

- `GDEnv(level_path, seed=None, infinite=False, max_frames=5000)`, con `reset()` que devuelve el estado en bruto y `step(action)` que devuelve `(estado_en_bruto, recompensa, terminado, info)`.
- Acciones: 0 = no hacer nada, 1 = saltar. Un salto en el aire no tiene efecto (así funciona `Player.jump()`).
- `info` incluye al menos: `completed` (bool), `died` (bool), `progress` (0 a 1) y `frame`.
- Método opcional `render(screen)` que dibuja nivel y jugador con sus `draw()`, para la demo de Jaime. El entorno nunca crea ventana ni carga sonidos por sí mismo.
- Cada `step` avanza un frame, en el mismo orden que `main.py`: aplicar la acción (`player.jump()` si es 1), `player.update()`, `level.update(SPEED_START)` y comprobar colisiones con `player.rect.colliderect(ob.rect)` sobre `level.ob_manager.items`.

### 4.4 Estado en bruto (propuesta)

Vector de 5 números calculado por el entorno:
1. `dx`: distancia horizontal entre el borde derecho del jugador y el borde izquierdo del siguiente obstáculo (el primero cuyo `rect.right` aún está a la derecha del borde izquierdo del jugador).
2. `w`: ancho de ese obstáculo.
3. `h`: alto de ese obstáculo.
4. `y`: altura del jugador sobre el suelo (0 en el suelo): `GROUND_Y - (player.y + player.size)`.
5. `vy`: velocidad vertical del jugador.

Si no hay ningún obstáculo por delante, `dx = 800`, `w = 0`, `h = 0`.

### 4.5 Recompensa y fin de episodio (propuesta)

- Recompensa: +1 por cada frame sobrevivido, −100 al morir, +100 al completar el nivel.
- El episodio termina al morir, al completar el nivel o al llegar a `max_frames`.
- Nivel completado: el último obstáculo del `.json` queda completamente a la izquierda del jugador, es decir `level.camera_x > ultimo["x"] + ultimo["w"] - PLAYER_START_X`.
- Progreso: `min(1, camera_x / camera_x_de_completar)`.
- Aleatoriedad: tras agotar los obstáculos del `.json`, `Level` genera obstáculos aleatorios con `random` sin semilla. En el modo `infinite=False` (por defecto) el entorno lo desactiva poniendo `level.last_infinite_spawn_x = float("inf")` justo después de `level.prepare(...)`. Con `infinite=True` se fija la semilla con `random.seed(seed)`.

### 4.6 Discretización (`state.py`, Daniel)

- Clase `Discretizer` (en `state.py`) que se usa como una función: `disc = Discretizer(modo)` y `disc(raw)` devuelve una clave hashable: una tupla de 5 enteros en el modo `bins` y un entero entre 0 y k−1 en el modo `kmeans`. El modo `kmeans` se ajusta antes con `disc.fit(datos, k)` o se carga con `disc.load(nombre)`.
- Funciones: `collect_states(env, n_episodes)` (recoge estados con una política aleatoria), `synthetic_states(n)` (estados inventados para pruebas), `quality` (trazas de SW y SB), `save` y `load` (en `results/`).

### 4.7 Agente (`agent.py`, Under)

- `SarsaLambdaAgent` con `choose(s)` (ε-greedy), `start_episode()`, `update(s, a, r, s2, a2, terminado)`, `save(path)` y `load(path)`.
- La tabla Q es un diccionario indexado por la clave hashable de `discretize`, para que valga con cualquier representación discreta. Trazas configurables (acumulativas o de reemplazo). Modo greedy (ε = 0) para evaluar.

## 5. Tareas por persona

### Estel: entorno (`env.py`)
**Qué hay que hacer**
1. Crear `GDEnv` según 4.3, reutilizando `Player`, `Level` y `ObstacleManager` del juego sin duplicar su lógica.
2. Calcular estado, recompensa y fin de episodio según 4.4 y 4.5 (o como acuerde el grupo).
3. Hacer que sea reproducible: la misma semilla y las mismas acciones dan el mismo episodio.
4. Que simule miles de episodios por minuto: sin ventana, sin sonido y sin `clock.tick`.
5. Añadir `render(screen)` para la demo.

**Cuidado con**
- `Level.update` usa `WIDTH = 800` fijo, no el 1000 de `settings.py`.
- `Level.prepare()` reinicia `last_infinite_spawn_x`, así que desactivar la generación aleatoria tiene que ir después de `prepare()`.
- Los obstáculos solo existen una vez aparecen en pantalla (a ≤ 800 px).

**Puede empezar ya** con el nivel 1 y un jugador que nunca salta: debe morir en el primer obstáculo.
**Hecho cuando:** un jugador con una regla fija sencilla (saltar cuando `dx` baje de un umbral) completa el nivel 1, y los resultados se repiten con la misma semilla.
**Memoria:** sección sobre el entorno (cómo se obtiene el estado, acciones, recompensa y fin de episodio).

### Under: agente (`agent.py`)
**Qué hay que hacer**
1. Implementar SARSA(λ) según 4.7: política ε-greedy, trazas de elegibilidad (puesta a cero al empezar cada episodio), actualización de todos los pares con traza no nula, decaimiento γλ, y objetivo sin término futuro cuando el episodio termina.
2. Hacer configurables α, γ, λ, ε (y su decaimiento) y el tipo de traza.
3. Guardar y cargar lo aprendido.

**Puede empezar ya** probando el agente con un entorno de juguete propio (por ejemplo un pasillo con una recompensa al final), sin esperar al juego.
**Hecho cuando:** aprende el entorno de juguete y funciona con claves de estado enteras y tuplas.
**Memoria:** sección sobre el algoritmo SARSA(λ) y sus hiperparámetros. Para la teoría, el temario no lo desarrolla: la referencia estándar es Sutton y Barto, *Reinforcement Learning: An Introduction*.

### Daniel: discretización y clustering (`state.py`)
**Qué hay que hacer**
1. Función `discretize` con el modo de intervalos simples y el modo de clustering (4.6).
2. Recoger datos de partidas (con un agente aleatorio o una regla fija sencilla) y ajustar el clustering. K-means está en el temario (tema 3). Número de clusters por decidir.
3. Evaluar la calidad del agrupamiento, por ejemplo con las matrices de dispersión SW y SB del temario (tema 2), y comparar los dos modos. La comparación del rendimiento del agente con cada modo la ejecuta Jaime; Daniel aporta los dos modos y la métrica SW/SB.
4. Guardar y cargar el clustering ajustado.

**Puede empezar ya** con estados de ejemplo inventados dentro de los rangos reales (dx entre -120 y 640, w y h entre 20 y 80, y entre 0 y 153) y con el modo de intervalos.
**Hecho cuando:** `discretize` devuelve una clave estable para cualquier estado en bruto y se puede cambiar de modo sin tocar el resto del código.
**Memoria:** sección sobre la representación del estado y el clustering, con la comparación de ambos modos.

**Estado** (2026-11-30): hecho el modo bins, el k-means con numpy, la métrica SW/SB, guardar/cargar, collect_states y synthetic_states. Pendiente: probar con el entorno real, elegir k y probar con y sin reescalar. Valores provisionales de bins: dx cada 40 px, y cada 20 px, vy cada 6, w y h en decenas.

### Jaime: niveles, entrenamiento, evaluación y entrega
**Qué hay que hacer**
1. **Niveles:** crear `.json` nuevos con la misma estructura que los originales (`name`, `music`, `bg_color`, `spawns` con `x`, `w`, `h`, `kind`) en `levels/train/` y `levels/test/`, con dificultad creciente y niveles de prueba distintos de los de entrenamiento. `Obstacle` limita `w` y `h` a 20–80. Comprobar que cada nivel es superable.
2. **`train.py`:** el bucle de 4.2, con los hiperparámetros configurables, semillas, y registro de cada entrenamiento en un CSV en `results/`.
3. **`evaluate.py`:** evaluar con ε = 0 en niveles de entrenamiento y de prueba, comparar configuraciones, y generar las gráficas (curvas de aprendizaje, % de nivel completado, tasa de éxito). Incluir agentes de referencia (aleatorio y regla fija) para tener con qué comparar.
Incluir la comparación entre los modos de discretización bins y kmeans: mismos α, γ, λ, ε, episodios, semillas y niveles, cambiando solo la representación del estado, y con varios valores de k y de tamaño de intervalo. Medir % medio de nivel completado, tasa de éxito y episodios hasta completar el nivel, tanto en niveles de entrenamiento como de prueba (para ver cuál generaliza mejor). Flujo: Daniel recoge estados con collect_states y ajusta y guarda el clustering con fit y save, y Jaime lo carga con load en train.py (modo kmeans).
4. **`demo.py` y ejecutable:** demo con ventana que carga lo aprendido y muestra al agente jugando; empaquetarla con PyInstaller (los recursos de `assets` y `levels` hay que incluirlos con `--add-data` y leerlos con rutas que funcionen empaquetado) y probar el `.exe` fuera de la carpeta del proyecto. Incluir LICENSE.txt junto al ejecutable (exige la licencia MIT).
5. **README y `LOG.md`:** mantenerlos al día y recordar al resto que anoten sus decisiones y experimentos.

**Notas sobre los niveles (cálculos a mano a partir de `settings.py`; conviene confirmarlos con una prueba):**
- Un salto dura ≈35 frames, cubre ≈175 px y alcanza ≈153 px de altura.
- Margen de timing para saltar un obstáculo: ≈14 frames si es de 40×40, ≈8 si es de 60×60 y casi ninguno si es de 80×80.
- El nivel 1 tiene obstáculos separados 300–400 px. Separaciones por debajo de ≈200 px obligan a encadenar saltos con mucha precisión.

**Puede empezar ya** con los niveles, la prueba de PyInstaller con el juego original y el esqueleto de `evaluate.py` con un agente aleatorio.
**Hecho cuando:** hay un `.exe` de demo que arranca en otro ordenador y muestra al agente completando al menos un nivel.
**Memoria:** secciones de experimentos y resultados.

## 6. Decisiones abiertas (el grupo debe decidir)

| Nº | Decisión | Opciones / propuesta | Estado |
|---|---|---|---|
| 1 | Variante de SARSA(λ): tabular o con aproximación de función | La tabla es lo más simple; la aproximación es una posible extensión | Abierta |
| 2 | Variables del estado en bruto | Propuesta en 4.4 | Abierta |
| 3 | Recompensa | Propuesta en 4.5 | Abierta |
| 4 | Condición de nivel completado | Propuesta en 4.5 | Abierta |
| 5 | Una decisión por frame o solo cuando está en el suelo | Por frame es lo más simple (propuesta base) | Abierta |
| 6 | Método de clustering| K-means o jerárquico | Cerrada (Daniel) |
| 7 | Tratamiento de las escalas de las variables antes del clustering | Por decidir (en k-means la distancia depende de la escala) | Abierta (Daniel) |
| 8 | Tipo de traza de elegibilidad | Acumulativa o de reemplazo | Abierta (Under) |
| 9 | Qué niveles se usan para entrenar y cuáles para probar, y si se usa la generación aleatoria con semilla | Por decidir | Abierta (Jaime) |
| 10 | Método de trabajo con Git | Ramas por persona con pull requests, ramas por persona con unión por una sola persona, o todos en `main` | Abierta |
| 11 | Quién ensambla la memoria y escribe introducción y conclusiones | Por decidir | Abierta |
| 12 | Estructura de carpetas y convención de commits en inglés | Propuesta en 4.1 y en la sección 0 | Abierta |
| 13 | Qué estrategias se comparan en los experimentos | Valores de λ, α y ε; intervalos frente a clustering; valores de k; agentes de referencia (aleatorio y regla fija) | Abierta |
| 14 | Número de clusters (k) | Probar varios valores y comparar con la métrica SW/SB y con el rendimiento del agente | Abierta (Daniel) |

## 7. Datos del entorno (juego original)

- Ventana 1000×520, 60 FPS, suelo en y=420. Jugador de 40×40 en x=120.
- Gravedad 1.0 y velocidad de salto −18. Velocidad del nivel fija: 5 px/frame (`SPEED_INCREASE_RATE` está definida pero no se usa).
- Solo hay una acción útil (saltar) y solo funciona con el jugador en el suelo.
- Bloques y pinchos colisionan igual (rectángulo completo); no se puede aterrizar sobre un bloque. Todos los obstáculos están sobre el suelo.
- Nivel 1: 10 obstáculos de 40×40 separados 300–400 px, ≈800 frames (≈13 s). Hay 2 niveles, muy parecidos. `main.py` carga todos los `.json` de `levels/` sin orden garantizado.
- Tras el último obstáculo del `.json`, el juego genera obstáculos aleatorios (separados 400–600 px, de tamaño y tipo al azar) con `random` sin semilla. En el mismo frame en que se agota la lista aparece ya uno aleatorio.
- No existe condición de victoria en el código original. La puntuación del juego es `distancia // 30`.
- El récord se guarda en `highscore.txt`, que está en el `.gitignore`.
- Obstáculos: `Obstacle` limita ancho y alto a 20–80 px. En los niveles los obstáculos miden 40×40 y los aleatorios, 40/50/60 en cada dimensión.
- Salto (calculado a mano a partir de `settings.py`): altura máxima 153 px, ≈35 frames en el aire, ≈175 px recorridos. Cada salto dura ≈35 frames.
- Velocidad vertical: −18 solo existe en el instante de saltar, antes de actualizar. Tras cada frame se observa entre −17 y +16, y vale 0 en el suelo.
- Altura del jugador sobre el suelo (`y` del estado): de 0 a 153 px.
- Aparición de obstáculos: `Level.update` usa `WIDTH = 800` fijo (no el 1000 de `settings.py`), así que un obstáculo aparece a ≈795 px del borde izquierdo de la pantalla.
- Rango real de `dx` (borde derecho del jugador al borde izquierdo del siguiente obstáculo): de ≈−(w+40), es decir ≈−120 como mínimo, mientras se solapan, hasta ≈630–640 cuando el obstáculo acaba de aparecer. El valor 800 solo se usa como marcador cuando no hay ningún obstáculo por delante.
- Un salto en el aire no tiene efecto: solo se puede saltar con `on_ground`.

## 8. Reglas de trabajo

- Instalación y arranque del juego: ver `SETUP.md` (el juego se ejecuta desde `GD_Clon/src`).
- Cada archivo, un responsable (sección 2).
- Hacer `git pull` antes de empezar a trabajar y avisar al grupo cuando se suba algo que afecte a otros.
- No subir `.venv`, `highscore.txt` ni los archivos de `build/` y `dist/` (ya están en el `.gitignore`).
- Método de Git y convención de commits: pendientes de confirmar (sección 6).

## 9. Cambios en el código

| Fecha | Quién | Archivo | Cambio |
|---|---|---|---|
| Fecha | Quién | Archivo | Cambio |
|---|---|---|---|
| 2026-11-21 | Daniel | `.gitignore` | Añadido: `.venv/`, `__pycache__/`, `*.pyc`, `.vscode/`, `build/`, `dist/`, `*.spec`, `highscore.txt` |
| 2026-11-21 | Daniel | `GD_Clon/LICENSE.txt` | Añadido: licencia MIT del juego base (el repo original no la traía) |
| 2026-11-22 | Daniel | `GD_Clon/requirements.txt` | `pygame-ce`, `numpy`, `matplotlib` |
| 2026-11-22 | Daniel | `SETUP.md` | Añadido: instrucciones de puesta en marcha |
| 2026-11-22 | Daniel | `LOG.md` | Creado para guardar decisiones y cambios |
| 2026-11-30 | Daniel | `LOG.md` | Ampliado con tareas, contrato y decisiones abiertas |
| 2026-12-03 | Daniel | `GD_Clon/src/state.py` | Archivo nuevo: `Discretizer` (modos bins y kmeans), `collect_states`, `synthetic_states` |
| 2026-12-03 | Daniel | `LOG.md` | Actualizado |

## 10. Experimentos

- En 'Representación del estado' anotar el modo y sus parámetros (p. ej. bins dx=40 y=20 vy=6 o kmeans k=16). En 'Resultado', el % medio de nivel completado y si se completó.
- Para comparar bins y kmeans, repetir el mismo entrenamiento (mismos α, γ, λ, ε, episodios, semilla y nivel) cambiando solo la columna "Representación del estado".

| Fecha | Quién | Nivel | α | γ | λ | ε | Episodios | Semilla | Representación del estado | Resultado |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |

## 11. Problemas y soluciones

| Problema | Solución |
|---|---|
| PowerShell bloquea `activate` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pip install pygame` falla al compilar | Usar `pygame-ce` |
| El repo dentro de OneDrive ralentiza la instalación del `.venv` | Mover el repo fuera de OneDrive o pausar la sincronización mientras se instala |