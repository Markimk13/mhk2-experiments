"""The patcher of tools/patch_200cc.py, one module per part.

    version.py      PATCH_RELEASE, patch_version()
    consts/         every constant, one module per area (tuning, challenges, presets, extras, game, menu)
    texts.py        the patch's texts (German, English)
    game_texts.py   the game's own texts (German, English), the language files text-de.csv, text-en.csv ...
    lang/           both of them in the other languages, one module per language
    font_letters.py what the letters with accents are put together of, made by sandbox/tools/font_accents.py
    model.py        what the game computes, in Python (Am Limit, top speed, challenge draw, medals)
    asm.py          the assembler (Asm) the new code is written with
    payload/        the new code of the section .mod200, one module per feature; build_payload
                    (the list of the modules: payload/__init__.py)
    geo_driver.py, hide_faces.py, seam_normal.py   code tables made by sandbox/tools/asm2py.py
    logo_word.py    the pixels of the word EXPERIMENTS, made by sandbox/tools/logo_word.py
    sites.py        the changes of the exe's own bytes (calls and jumps into the new code)
    pe.py           the exe file, patch_exe
    settings.py     the commands that change a settings.dat

Pure Python, no dependencies. tools/patch_200cc.py is the command line and gives every name of
these modules (the sandbox tools use them as P.NAME).
"""
