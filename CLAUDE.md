# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`web_taller4` is an Odoo 16 website module for **Taller4**, a Chilean multi-brand marketplace. It adds a dedicated `website` record ("Taller4"), a home page at `/taller4`, reusable drag-and-drop snippets, extra pages, and a visual override of `website_sale`. It lives inside the Odoo server tree at `addons/web_taller4` and has its own git repo.

## Commands

Run from the Odoo server root (`c:\Program Files\Odoo 16\server`), using the server's venv and config:

```bash
# Upgrade the module after changing XML/Python/manifest
python odoo-bin -c <odoo.conf> -d <db> -u web_taller4 --stop-after-init

# Install on a fresh database
python odoo-bin -c <odoo.conf> -d <db> -i web_taller4 --stop-after-init
```

- SCSS/JS changes only need a browser reload with `?debug=assets` (asset bundles are rebuilt on demand); new files must also be listed in `__manifest__.py` `assets`.
- New XML files must be added to `data` in `__manifest__.py`, in dependency order (snippet templates before `snippets.xml`, which references them).
- There are no tests and no lint config in this module.

## Architecture

**Multi-website scoping.** The module shares the Odoo instance with other websites. Anything injected into global templates (`website.layout`, `website_sale.*`) must be guarded so it only affects Taller4 — the existing convention is `t-if="website and website.name == 'Taller4'"` (see `views/layout/t4_header.xml`) plus the `t4-body` class on `#wrapwrap`, which SCSS uses as the scoping root. Keep new global overrides behind the same guard.

**Site bootstrap.** `data/website_data.xml` creates the `website_taller4` record (`noupdate="1"`). `hooks.py` `post_init_hook` (runs on install only, not on `-u`) sets `homepage_url = /taller4`, forces es_CL as language, and creates the Marcas / Cambios y Devoluciones / Contacto menu entries. Changes to that setup on an existing database must be applied manually or via a migration, not by editing the hook.

**Hidden dependency on `method_minori`.** Brand data comes from the `method_minori.marcas` model and the `product.template.marca_id` field, both defined in the `method_minori` addon, which is **not** declared in `depends`. It is used by:
- `controllers/main.py` — `/marcas` page and the `WebsiteSaleMarca` override of `WebsiteSale` that adds `?marca_id=` filtering to `/shop` (domain, result filtering, pager URL kwargs, and `t4_marca` in qcontext).
- `views/snippets/s_t4_brands.xml`, `views/pages/marcas.xml`, `views/pages/coleccion_nuevo.xml` — query brands directly from QWeb via `request.env[...]`.

The module will fail at runtime on a database without `method_minori`.

**`product.ribbon` extension.** `models/product_ribbon.py` adds `tipo` (venta/agotado/fuera_stock/nuevo) and `imagen`. `/coleccion/nuevo` lists published products whose ribbon has `tipo = 'nuevo'`.

**Snippets.** Each snippet `s_t4_<name>` has three parts: `views/snippets/s_t4_<name>.xml` (template), `static/src/scss/snippets/s_t4_<name>.scss`, and an entry in `views/snippets/snippets.xml` that registers it in a "Taller4" panel of the website editor with a thumbnail from `static/src/img/thumb_*.svg`. Only the hero has JS: a `publicWidget` (`static/src/js/snippets/s_t4_hero/000.js`) for the carousel autoplay.

**Styling.** `primary_variables.scss` is prepended to `web.assets_frontend` (Bootstrap/Odoo variables). `t4_tokens.scss` defines the design system as CSS custom properties (`--t4-*`), mapped from the static mockup's `colors_and_type.css`. Fonts (Lato, Oswald, IBM Plex Mono) are loaded from Google Fonts in `t4_header.xml`.

**`PaginaTaller4/`** is the original static React/HTML design mockup (React via CDN, `index.html` + `*.jsx`). It is the visual reference for the Odoo templates, not part of the module at runtime. Note `.gitignore` lists `Pagina Taller4/` (with a space), so this folder is in fact tracked.

## Conventions

- UI copy, comments and identifiers in templates are in Spanish (es_CL); keep extending in Spanish.
- CSS classes use the `t4-` prefix; snippet root classes are `s_t4_<name>`.
