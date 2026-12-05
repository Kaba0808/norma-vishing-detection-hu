# H-X független szerzős holdout – elkészítési útmutató (24-es doksi, 2.2–2.3)

**Ezt a mappát a fejlesztés során senki nem nyitja meg, és nem tanít vele.** A tanítószkriptek programozottan elutasítják (`HUVISH_FINAL_HOLDOUT=1` nélkül).

## Lépések

1. **Generálás egy MÁSIK LLM-mel** (ajánlott: ChatGPT vagy Gemini), **új beszélgetésben.**
   - Másold be a `BRIEF.md` teljes tartalmát.
   - Utána kérd sorban: „Írd meg a HX-001 – HX-020 hívásokat”, majd 021–040, …, 101–120.
   - Minden választ ments el változtatás nélkül: `raw_dsl\hx_01.txt` … `raw_dsl\hx_06.txt`.
   - Ne szerkeszd a szöveget, és ne küldd el Claude-nak.
2. **Átalakítás és ellenőrzés:**
   ```
   py scripts\dsl_to_jsonl.py holdout\HX\raw_dsl\hx_01.txt holdout\HX\raw\hx_01.jsonl
   (… hx_06-ig)
   py scripts\validate_dialogs.py holdout\HX\raw\*.jsonl
   ```
   - Ha hibát jelez, azt a blokkot a másik LLM-mel javíttasd (másold be neki a hibaüzenetet).
   - Claude-nak csak az „Érvényes / Hibás” sort és a hibaüzeneteket (azonosító + turn-szám) küldd. A „Rövidítés-audit” részt NE, mert abban szövegrészletek vannak.
3. **Hang és átirat** (a `data` mappán kívülre):
   ```
   py scripts\make_audio.py holdout\HX\raw\*.jsonl --out holdout\HX\audio
   py scripts\run_asr.py --meta holdout\HX\audio\meta.jsonl --dialogs "holdout\HX\raw\*.jsonl" --out-dir holdout\HX\asr
   ```
4. **Pecsét:**
   ```
   py scripts\seal_holdout.py HX
   ```
   Az „ÖSSZESÍTŐ KIVONAT” sort küldd el. Ez kerül a projektdokumentumba.

A kiértékelés egyszer történik, a befagyasztás után (`HUVISH_FINAL_HOLDOUT=1`, naplózva).
