# gente-shell-gpui-addons

Add-ons for [Gentle Shell Desktop](https://github.com/Gentleman-Programming/gentle-shell-gpui): two typing effects that replace the kisses that float up from the composer caret.

![typing effects](https://img.shields.io/badge/gentle%20shell%20desktop-add--on-blue)

![Sparks](assets/sparks.gif?v=2)
![Lightning](assets/lightning.gif?v=2)

## What it adds

| Effect | Look |
| --- | --- |
| **Sparks** | Short orange and gold embers that jump from the caret with a streak trail, white-hot at first and cooling, pulled back down by gravity, plus a small four-point star flare when a burst leaves. |
| **Lightning** | A jagged blue bolt with one branch, blue-white core and glow, flickering and fading fast, with a couple of orange embers riding along. |

The GIFs above and the stills in `assets/` are rendered from the effects' own math by `tools/render_effects.py`: it ports `crates/core/src/composer_particles.rs` and the painting in `composer.rs` (`paint_sparks`, `paint_lightning`), so what you see is what the app draws, frame by frame, over a plain composer. A screenshot cannot catch a bolt that lives 0.34 s.

Kisses stay as a third choice and `Off` turns them all off. You pick the effect in **Configuration › Appearance › Typing effect**.

The add-on is a source patch, not a theme: the effects are drawn by the app, so they need a build that contains them. Nothing is sent anywhere and no theme file is replaced.

## Install

Requirements: `git` and a Rust toolchain ([rustup.rs](https://rustup.rs)). The first build takes about 5 minutes.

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

The script clones Gentle Shell Desktop into `%LOCALAPPDATA%\gentle-shell-gpui-addons` (Windows) or `~/.local/share/gentle-shell-gpui-addons` (macOS, Linux), applies `patches/composer-effects.patch` and builds the shipping profile (`--profile dist`: LTO, one codegen unit, static CRT on Windows) for the app **and** `gentle-shell-server`, which the app runs its agents in and expects beside it. The pair lands in `target/dist/`: run `gentle-shell-gpui` from there instead of the installed app; it uses the same workspaces, settings and sign-ins.

Building with a plain `cargo build --release` is not enough: without LTO the animated theme scenes come out choppy, because a frame misses the app's 2 ms budget and the scene is drawn less often.

Set `GSG_ADDON_DIR` to build somewhere else, or `GSG_UPSTREAM` to build from another fork.

## Updating

Every official release moves `main`, so the patch is applied to whatever `main` is today; when upstream changes conflict with it, the script builds on the pinned base commit it was tested on instead and says so.

**Do not install app updates from Configuration › App.** An official update swaps this binary for one without the effects. To move to a newer Gentle Shell, run the installer again after the update.

## How it works

`patches/composer-effects.patch` is a plain `git diff` against Gentle Shell Desktop:

- `crates/core/src/composer_particles.rs` — the two effects as pure motion math (`spark_embers`, `spark_flare`, `bolt_strokes`, `bolt_alpha`), with their tests; replaces `typing_kisses.rs`.
- `crates/app/src/shared/particles.rs` — reads and writes the `composerParticles` choice in `settings.json`; replaces `kisses.rs`.
- `crates/app/src/features/session/view/composer.rs` — paints the three effects on the live layer.
- `crates/app/src/features/settings/` and `crates/core/locales/` — the selector and its English and Spanish labels.
- `tools/render_effects.py` — regenerates `assets/sparks.gif`, `assets/lightning.gif` and their stills (needs Python and Pillow).

If the maintainers ever want it in the app itself, the patch is the whole change.

## License

MIT — see [LICENSE](LICENSE).
