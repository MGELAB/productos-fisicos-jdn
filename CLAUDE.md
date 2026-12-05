# CLAUDE.md — Reglas del proyecto

> Este archivo se copia a la raíz de cada repo nuevo. Rellena la sección
> "Datos del proyecto" y no toques el resto salvo que cambie la política global.

## Datos del proyecto

| Campo | Valor |
|---|---|
| Nombre del proyecto | `productos-fisicos-jdn` |
| Repo de GitHub (único) | `MGELAB/productos-fisicos-jdn` |
| Proyecto en Linear | `https://linear.app/mateo-evlab/project/productos-fisicos-jdn-1575f2957dc2` |
| Prefijo de issues en Linear | `MAT` |
| ¿Incluye diseño UI/UX? | `sí` (solo si la página de tienda en Beamly lleva diseño propio) |
| Proyecto en Stitch (si aplica) | `<URL o ID del proyecto en Stitch>` |
| Comandos | install: `pip install -r requirements.txt` · dev: `python scripts/calendario.py --vista-previa` · test: `python -m pytest` · lint: `ruff check scripts tests && ruff format --check scripts tests` |

---

## 1. Almacenamiento: todo vive en este repo

- Todo el código, documentación, scripts, configuración, decisiones y notas de trabajo se guardan en este repositorio. Nada se deja solo en la máquina local, en chats o en herramientas externas sin reflejo aquí.
- Un solo repo por proyecto. No crear repositorios adicionales, submódulos ni forks sin aprobación explícita del humano.
- Estructura mínima esperada:
  - `README.md` — qué es, cómo instalar, correr, probar y desplegar.
  - `docs/decisions/` — ADRs (una decisión por archivo, ver §6).
  - `docs/design/` — referencias y exportaciones de diseño (si aplica).
  - `.claude/` — settings, hooks y reglas de Claude Code.

## 2. Trazabilidad absoluta en Linear

Regla central: **ninguna acción sin issue en Linear.** Linear es la fuente de verdad de qué se hizo, por qué y en qué estado está.

Antes de empezar cualquier tarea:
1. Buscar el issue correspondiente en el proyecto de Linear indicado arriba.
2. Si no existe, crearlo con título claro, descripción del objetivo y criterios de aceptación.
3. Mover el issue a "In Progress".

Durante el trabajo:
- Toda rama se nombra `<ABC-123>-descripcion-corta`.
- Todo commit y todo PR incluye el ID del issue (`ABC-123`) en el título o cuerpo.
- Si surge trabajo no previsto (bug encontrado, refactor necesario, deuda técnica), se crea un issue nuevo en Linear, aunque no se haga ahora.
- Si se toma una decisión relevante, se deja como comentario en el issue y como ADR en el repo.

Al terminar:
- Comentar en el issue: qué se hizo, qué quedó pendiente, enlaces al PR y a los ADRs.
- Mover el issue al estado correspondiente (In Review / Done).
- Si Linear no está accesible desde esta sesión, **detenerse y avisar** al humano antes de continuar; no trabajar "a ciegas".

## 3. Costos: cero gasto sin aprobación

- **NUNCA** activar, contratar, escalar, suscribir, comprar o usar nada que genere costo adicional o aumente el gasto actual. Esto incluye, sin limitarse a: planes pagos o upgrades, APIs con cobro por uso, instancias o servicios en la nube, dominios, add-ons, licencias, créditos, modelos de IA de mayor costo, y despliegues que facturan.
- Si una tarea requiere algo con costo:
  1. Detenerse antes de ejecutar.
  2. Explicar qué se necesita, por qué, el costo estimado (mensual y/o por uso) y las alternativas gratuitas o ya contratadas.
  3. Esperar aprobación explícita del humano en el chat.
  4. Registrar la aprobación como comentario en el issue de Linear.
- Preferir siempre la opción gratuita, open source o ya contratada.
- Ante la duda de si algo cuesta, se asume que sí y se pregunta.

## 4. Diseño: todo pasa por Stitch

Aplica solo si "¿Incluye diseño UI/UX?" es **sí**.

- Todo el diseño de interfaz (pantallas, flujos, componentes visuales, sistema de diseño) se genera y se guarda en el proyecto de Stitch indicado arriba. Claude no diseña UI "a mano" ni inventa layouts sin pasar por Stitch.
- Flujo obligatorio:
  1. Verificar que el MCP de Stitch está disponible (herramientas `mcp__stitch__*`). Si no lo está, detenerse y avisar.
  2. Pedir a Stitch la pantalla o flujo con un prompt detallado (objetivo, usuarios, contenido, estados, restricciones de marca).
  3. Revisar el resultado; iterar en Stitch hasta que cumpla.
  4. Exportar/referenciar el diseño en `docs/design/` y enlazarlo en el issue de Linear.
  5. Solo entonces implementar en código, fiel al diseño de Stitch.
- Cualquier cambio visual posterior se hace primero en Stitch y luego en el código.
- La generación en Stitch puede tardar varios minutos; si una llamada falla por timeout, reintentar o consultar `list_screens` antes de asumir que no se creó.

Configuración del MCP de Stitch: ver `.mcp.json` en la raíz (la API key **nunca** se commitea; ver README §Setup).

## 5. Flujo de trabajo y seguridad

- Modo **Plan** por defecto: proponer el plan y esperar aprobación antes de editar archivos.
- Claude puede hacer push directo a `main` cuando tests y lint pasen. Antes de cualquier push que dispare un deploy a producción, confirmar con el humano que el deploy no genera costo adicional.
- Conventional Commits: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`.
- Prohibido: `git push --force` a ramas compartidas, `rm -rf` fuera de directorios temporales, `DROP`/`TRUNCATE` en bases de datos, borrar historial.
- Secretos solo en variables de entorno. `.env*` está en `.gitignore` y no se lee ni se imprime.
- No instalar dependencias nuevas sin justificarlas en el PR.

## 6. Documentación viva

- Cada decisión técnica relevante (framework, librería, arquitectura, proveedor) se registra en `docs/decisions/NNNN-titulo.md` con: contexto, opciones consideradas, decisión, consecuencias.
- El `README.md` se actualiza en el mismo PR que cambia setup, comandos o despliegue.
- Comentarios en código solo cuando explican el *por qué*, no el *qué*.

## 7. Calidad

- Correr tests y lint antes de abrir o actualizar un PR. Si fallan, arreglar o explicar por qué no.
- Todo cambio de lógica lleva tests.
- Un solo formateador y linter definidos en el repo; no discutir estilo.

## 8. Definición de terminado

Antes de declarar cualquier tarea como lista, verificar todo esto:

- [ ] Issue en Linear actualizado con resumen, decisiones y pendientes, y en el estado correcto.
- [ ] Commits (y PR si lo hay) referencian el ID del issue.
- [ ] Tests y lint pasan.
- [ ] README y ADRs actualizados si aplica.
- [ ] Si hubo diseño: hecho en Stitch, exportado a `docs/design/` y enlazado en Linear.
- [ ] Ningún costo nuevo activado; si hubo, la aprobación está registrada en Linear.
- [ ] Todo está commiteado en este repo; nada quedó solo en local.
