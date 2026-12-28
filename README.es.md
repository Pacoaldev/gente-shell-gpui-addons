# gente-shell-gpui-addons

Complementos para [Gentle Shell Desktop](https://github.com/Gentleman-Programming/gentle-shell-gpui): dos efectos de tipeo que sustituyen a los besos que suben desde el cursor del composer.

![Sparks](assets/sparks.gif?v=2)
![Lightning](assets/lightning.gif?v=2)

## Qué añade

| Efecto | Aspecto |
| --- | --- |
| **Sparks** (Chispas) | Brasas cortas naranjas y doradas que saltan desde el cursor con estela, blancas al principio y enfriándose, atraídas por la gravedad, más un pequeño destello de estrella de cuatro puntas al salir una ráfaga. |
| **Lightning** (Relámpagos) | Un rayo azul en zigzag con una rama, núcleo y brillo azul blanco, parpadeando y apagándose rápido, con un par de brasas naranjas a su lado. |

Los GIF de arriba y las imágenes fijas de `assets/` están generados con la matemática de los propios efectos por `tools/render_effects.py`: porta `crates/core/src/composer_particles.rs` y el pintado de `composer.rs` (`paint_sparks`, `paint_lightning`), así que muestran lo que dibuja la app, fotograma a fotograma, sobre un composer liso. Una captura no atrapa un rayo que vive 0,34 s.

Los besos siguen como tercera opción y `Off` los apaga todos. El efecto se elige en **Configuration › Appearance › Typing effect**.

El complemento es un parche de código fuente, no un tema: los efectos los dibuja la app, así que necesita una compilación que los contenga. No se envía nada a ninguna parte y no se reemplaza ningún archivo de tema.

## Instalar

Requisitos: `git` y Rust ([rustup.rs](https://rustup.rs)). La primera compilación tarda unos 5 minutos.

**Windows (PowerShell)**

```powershell
git clone https://github.com/Pacoaldev/gente-shell-gpui-addons
cd gente-shell-gpui-addons
.\install.ps1
```

**macOS / Linux**

```bash
git clone https://github.com/Pacoaldev/gente-shell-gpui-addons
cd gente-shell-gpui-addons
./install.sh
```

El script clona Gentle Shell Desktop en `%LOCALAPPDATA%\gentle-shell-gpui-addons` (Windows) o `~/.local/share/gentle-shell-gpui-addons` (macOS, Linux), aplica `patches/composer-effects.patch` y compila el perfil de distribución (`--profile dist`: LTO, una unidad de compilación, CRT estática en Windows) para la app **y** `gentle-shell-server`, donde la app ejecuta sus agentes y que espera a su lado. La pareja queda en `target/dist/`: ejecuta `gentle-shell-gpui` desde ahí en lugar de la app instalada; usa los mismos espacios de trabajo, ajustes e inicios de sesión.

Compilar con un `cargo build --release` normal no basta: sin LTO las escenas animadas del tema salen a tirones, porque un fotograma no cabe en el presupuesto de 2 ms de la app y la escena se dibuja menos veces.

Define `GSG_ADDON_DIR` para compilar en otra carpeta, o `GSG_UPSTREAM` para compilar desde otro fork.

## Actualizar

Cada release oficial mueve `main`, así que el parche se aplica a lo que sea `main` hoy; cuando los cambios de upstream chocan con él, el script compila sobre el commit base fijado donde se probó y lo avisa.

**No instales actualizaciones de la app desde Configuration › App.** Una actualización oficial sustituye este binario por otro sin los efectos. Para pasar a una versión más nueva de Gentle Shell, ejecuta el instalador otra vez después de actualizar.

## Cómo funciona

`patches/composer-effects.patch` es un `git diff` normal contra Gentle Shell Desktop:

- `crates/core/src/composer_particles.rs` — los dos efectos como matemática pura de movimiento (`spark_embers`, `spark_flare`, `bolt_strokes`, `bolt_alpha`), con sus tests; sustituye a `typing_kisses.rs`.
- `crates/app/src/shared/particles.rs` — lee y escribe la elección `composerParticles` en `settings.json`; sustituye a `kisses.rs`.
- `crates/app/src/features/session/view/composer.rs` — pinta los tres efectos en la capa viva.
- `crates/app/src/features/settings/` y `crates/core/locales/` — el selector y sus textos en inglés y español.
- `tools/render_effects.py` — regenera `assets/sparks.gif`, `assets/lightning.gif` y sus imágenes fijas (necesita Python y Pillow).

Si algún día los mantenedores lo quieren dentro de la app, el parche es el cambio completo.

## Licencia

MIT — ver [LICENSE](LICENSE).
