# Panduan Kontribusi - SIKS-NG Bot

Terima kasih mau kerja sama! Proyek open source DesaAI.

## Alur

1. **Fork** repo `DesaAI/siks-ng-bot` -> `git clone` -> `git checkout -b feature/nama-fitur` atau `fix/selector-xxx`
2. **Edit** `selectors.yaml` jika web berubah (jangan hardcode di `.py`), test `python main_new.py --test3` (3 row NIK 16 digit)
3. **Commit** `feat:` `fix(selector):` `docs:` - update `PRD_SIKSNG_BOT_V2.md` `CHANGELOG.md` jika perlu
4. **Push** `git push origin feature/nama-fitur` -> **Pull Request** ke `dev` -> `main` (butuh 1 review + CI `py_compile` + `grep 320729` anti-PII)
5. **Issue**: Label `bug` `selector-update` `enhancement` - template minta `inspector.py` `logs/dialog_sample.html` `png` + `selectors.yaml` versi

## Aturan

- Jangan push `output/*` `logs/*` `*.xlsx` `*.csv` `venv/` `__pycache__` (sudah `.gitignore`)
- Jangan push NIK asli - sanitize `320729****`
- Branch `main` protected - tidak boleh direct push

## Rilis

`git tag v2.2.0` `CHANGELOG.md` dari PRD `§12` `GitHub Release` ZIP `windows.zip` tanpa `venv/output`.

## Kode Etik

Hormati `CODE_OF_CONDUCT.md` - privasi, legal, no bypass login.
