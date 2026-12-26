"""Browser-tab titles that the shared catalog (src/lib/i18n/messages) does not have yet in some languages, in their own small
files so the shared catalog can stay as it is:

    backend/.venv/Scripts/python frontend/web/scripts/i18n/screens/titles.py

writes src/lib/i18n/screens/titles/<code>.json for each language below. src/routes.tsx loads the file for the language in use
with loadScreenTexts() when a page sets its tab title. It stops if a title in the pages (their `metadata`) or src/routes.tsx is
missing from both the shared catalog and this table, a row here is no longer used, a row is already in that language's shared
catalog (then delete it here), or a row has the wrong number of languages. Rows are the part after "TrackCal — " unless the
title is written out in full. Titles made of a text the landing page already translates (FROM_LANDING) are taken from
its files (src/lib/i18n/screens/landing), in every language. Drafts, waiting for a native speaker's review (docs/LANGUAGES.md)."""
import json
import re
from pathlib import Path

LANGS = ['kn', 'ml', 'gu', 'pa', 'fr', 'de', 'ur']
ALL = ['hi', 'bn', 'mr', 'te', 'ta', 'kn', 'ml', 'gu', 'pa', 'es', 'pt', 'id', 'fr', 'de', 'ar', 'ur']

# The tab title of pages without their own (src/routes.tsx), the same words as the page header (index.html).
FROM_LANDING = {"TrackCal — Food · Movement · Sleep · Habits": "Food · Movement · Sleep · Habits"}

T = {
    "TrackCal Play — Quests, Move Games & Label Detective": [
        'TrackCal ಆಟ — ಕ್ವೆಸ್ಟ್\u200cಗಳು, ಚಲನೆಯ ಆಟಗಳು ಮತ್ತು ಲೇಬಲ್ ಪತ್ತೇದಾರ',
        'TrackCal കളി — ക്വസ്റ്റുകൾ, ചലന ഗെയിമുകൾ, ലേബൽ ഡിറ്റക്ടീവ്',
        'TrackCal રમત — ક્વેસ્ટ, હલનચલન રમતો અને લેબલ જાસૂસ',
        'TrackCal ਖੇਡ — ਕੁਐਸਟ, ਹਰਕਤ ਵਾਲੀਆਂ ਖੇਡਾਂ ਅਤੇ ਲੇਬਲ ਜਾਸੂਸ',
        'TrackCal Jeux — Quêtes, jeux de mouvement et Détective des étiquettes',
        'TrackCal Spiele — Quests, Bewegungsspiele & Etiketten-Detektiv',
        'TrackCal کھیل — مشن، حرکت کے کھیل اور لیبل جاسوس',
    ],
    "TrackCal — Accuracy": ['ನಿಖರತೆ', 'കൃത്യത', 'ચોકસાઈ', 'ਸ਼ੁੱਧਤਾ', 'Précision', 'Genauigkeit', 'درستی'],
    "TrackCal — Barcode": ['ಬಾರ್\u200cಕೋಡ್', 'ബാർകോഡ്', 'બારકોડ', 'ਬਾਰਕੋਡ', 'Code-barres', 'Barcode', 'بارکوڈ'],
    "TrackCal — Body preview": ['ದೇಹದ ಮುನ್ನೋಟ', 'ശരീര മുൻകാഴ്ച', 'શરીર પૂર્વાવલોકન', 'ਸਰੀਰ ਝਲਕ', 'Aperçu du corps', 'Körperansicht', 'جسم کا جائزہ'],
    "TrackCal — Check in": ['ಚೆಕ್ ಇನ್', 'ചെക്ക് ഇൻ', 'ચેક ઇન', 'ਚੈੱਕ ਇਨ', 'Enregistrement', 'Einchecken', 'چیک اِن'],
    "TrackCal — Describe": ['ವಿವರಿಸಿ', 'വിവരിക്കുക', 'વર્ણન કરો', 'ਵਰਣਨ ਕਰੋ', 'Décrire', 'Beschreiben', 'بیان کریں'],
    "TrackCal — Design system": ['ವಿನ್ಯಾಸ ವ್ಯವಸ್ಥೆ', 'ഡിസൈൻ സിസ്റ്റം', 'ડિઝાઇન સિસ્ટમ', 'ਡਿਜ਼ਾਈਨ ਸਿਸਟਮ', 'Système de design', 'Designsystem', 'ڈیزائن سسٹم'],
    "TrackCal — Fasting": ['ಉಪವಾಸ', 'ഉപവാസം', 'ઉપવાસ', 'ਵਰਤ', 'Jeûne', 'Fasten', 'روزہ'],
    "TrackCal — Food Library": ['ಆಹಾರ ಗ್ರಂಥಾಲಯ', 'ഭക്ഷണ ലൈബ്രറി', 'ખોરાક લાઇબ્રેરી', 'ਭੋਜਨ ਲਾਇਬ੍ਰੇਰੀ', "Bibliothèque d'aliments", 'Lebensmittel-Bibliothek', 'کھانوں کی لائبریری'],
    # Held exercises (planks and the like), not held-back posts.
    "TrackCal — Holds": ['ಹೋಲ್ಡ್\u200cಗಳು', 'ഹോൾഡുകൾ', 'હોલ્ડ', 'ਹੋਲਡ', 'Gainage', 'Halteübungen', 'ہولڈ ورزشیں'],
    "TrackCal — Me": ['ನಾನು', 'ഞാൻ', 'હું', 'ਮੈਂ', 'Moi', 'Ich', 'میں'],
    "TrackCal — Meal plans": ['ಊಟದ ಯೋಜನೆಗಳು', 'ഭക്ഷണ പദ്ധതികൾ', 'ભોજન યોજનાઓ', 'ਭੋਜਨ ਯੋਜਨਾਵਾਂ', 'Plans de repas', 'Essenspläne', 'کھانے کے منصوبے'],
    "TrackCal — Menu picker": ['ಮೆನು ಆಯ್ಕೆ', 'മെനു തിരഞ്ഞെടുപ്പ്', 'મેનૂ પસંદગી', 'ਮੀਨੂ ਚੋਣ', 'Choix au menu', 'Speisekarten-Auswahl', 'مینو چناؤ'],
    "TrackCal — Moderation": ['ಮಾಡರೇಶನ್', 'മോഡറേഷൻ', 'મોડરેશન', 'ਮਾਡਰੇਸ਼ਨ', 'Modération', 'Moderation', 'نگرانی'],
    "TrackCal — Move": ['ಚಲನೆ', 'ചലനം', 'હલનચલન', 'ਹਰਕਤ', 'Bouger', 'Bewegen', 'حرکت'],
    "TrackCal — Page not found": ['ಪುಟ ಸಿಗಲಿಲ್ಲ', 'പേജ് കണ്ടെത്തിയില്ല', 'પાનું મળ્યું નહીં', 'ਪੰਨਾ ਨਹੀਂ ਮਿਲਿਆ', 'Page introuvable', 'Seite nicht gefunden', 'صفحہ نہیں ملا'],
    "TrackCal — Photo credits": ['ಫೋಟೋ ಕೃಪೆ', 'ഫോട്ടോ കടപ്പാട്', 'ફોટો શ્રેય', 'ਫ਼ੋਟੋ ਸਿਹਰਾ', 'Crédits photo', 'Bildnachweise', 'تصویروں کا اعتراف'],
    "TrackCal — Private camera workouts": [
        'ಖಾಸಗಿ ಕ್ಯಾಮೆರಾ ವ್ಯಾಯಾಮಗಳು', 'സ്വകാര്യ ക്യാമറ വ്യായാമങ്ങൾ', 'ખાનગી કૅમેરા વર્કઆઉટ', 'ਨਿੱਜੀ ਕੈਮਰਾ ਵਰਕਆਊਟ',
        'Séances privées avec la caméra', 'Private Kamera-Workouts', 'نجی کیمرا ورزشیں',
    ],
    "TrackCal — Programs": ['ಕಾರ್ಯಕ್ರಮಗಳು', 'പ്രോഗ്രാമുകൾ', 'કાર્યક્રમો', 'ਪ੍ਰੋਗਰਾਮ', 'Programmes', 'Programme', 'پروگرام'],
    "TrackCal — Recipes": ['ಪಾಕವಿಧಾನಗಳು', 'പാചകക്കുറിപ്പുകൾ', 'રેસીપી', 'ਰੈਸਿਪੀਆਂ', 'Recettes', 'Rezepte', 'ترکیبیں'],
    "TrackCal — Recovery map": ['ಚೇತರಿಕೆ ನಕ್ಷೆ', 'വീണ്ടെടുപ്പ് മാപ്പ്', 'સુધારાનો નકશો', 'ਰਿਕਵਰੀ ਨਕਸ਼ਾ', 'Carte de récupération', 'Erholungskarte', 'بحالی کا نقشہ'],
    "TrackCal — Scanner": ['ಸ್ಕ್ಯಾನರ್', 'സ്കാനർ', 'સ્કેનર', 'ਸਕੈਨਰ', 'Scanner', 'Scanner', 'اسکینر'],
    "TrackCal — Smart tools": ['ಸ್ಮಾರ್ಟ್ ಉಪಕರಣಗಳು', 'സ്മാർട്ട് ടൂളുകൾ', 'સ્માર્ટ સાધનો', 'ਸਮਾਰਟ ਟੂਲ', 'Outils intelligents', 'Smarte Werkzeuge', 'اسمارٹ ٹولز'],
    "TrackCal — Train by muscle": [
        'ಸ್ನಾಯುವಿನಂತೆ ವ್ಯಾಯಾಮ', 'പേശി അനുസരിച്ച് പരിശീലനം', 'સ્નાયુ પ્રમાણે તાલીમ', 'ਮਾਸਪੇਸ਼ੀ ਅਨੁਸਾਰ ਕਸਰਤ',
        "S'entraîner par muscle", 'Nach Muskel trainieren', 'پٹھوں کے حساب سے ورزش',
    ],
    "TrackCal — Volunteer rep recording": [
        'ಸ್ವಯಂಸೇವಕ ರೆಪ್ ರೆಕಾರ್ಡಿಂಗ್', 'സന്നദ്ധ റെപ്പ് റെക്കോർഡിംഗ്', 'સ્વયંસેવક રેપ રેકોર્ડિંગ', 'ਵਲੰਟੀਅਰ ਰੈਪ ਰਿਕਾਰਡਿੰਗ',
        'Enregistrement bénévole de répétitions', 'Freiwillige Wiederholungs-Aufnahmen', 'رضاکارانہ ریپ ریکارڈنگ',
    ],
    "TrackCal — Walk or run": ['ನಡಿಗೆ ಅಥವಾ ಓಟ', 'നടത്തമോ ഓട്ടമോ', 'ચાલો કે દોડો', 'ਤੁਰੋ ਜਾਂ ਦੌੜੋ', 'Marche ou course', 'Gehen oder Laufen', 'چہل قدمی یا دوڑ'],
    "TrackCal — Your clients": ['ನಿಮ್ಮ ಕ್ಲೈಂಟ್\u200cಗಳು', 'നിങ്ങളുടെ ക്ലയന്റുകൾ', 'તમારા ક્લાયન્ટ', 'ਤੁਹਾਡੇ ਕਲਾਇੰਟ', 'Tes clients', 'Deine Klienten', 'آپ کے کلائنٹ'],
    "TrackCal — Your guided test drive": [
        'ನಿಮ್ಮ ಮಾರ್ಗದರ್ಶಿ ಪರಿಚಯ ಪ್ರವಾಸ', 'നിങ്ങളുടെ ഗൈഡഡ് പരിചയ യാത്ര', 'તમારો માર્ગદર્શિત પરિચય પ્રવાસ', 'ਤੁਹਾਡਾ ਗਾਈਡ ਕੀਤਾ ਜਾਣ-ਪਛਾਣ ਦੌਰਾ',
        'Ta visite guidée', 'Deine geführte Tour', 'آپ کا رہنمائی والا تعارفی دورہ',
    ],
    "TrackCal — Your personal plan": ['ನಿಮ್ಮ ವೈಯಕ್ತಿಕ ಯೋಜನೆ', 'നിങ്ങളുടെ വ്യക്തിഗത പ്ലാൻ', 'તમારી વ્યક્તિગત યોજના', 'ਤੁਹਾਡੀ ਨਿੱਜੀ ਯੋਜਨਾ', 'Ton plan personnel', 'Dein persönlicher Plan', 'آپ کا ذاتی منصوبہ'],
    "TrackCal — Your workouts": ['ನಿಮ್ಮ ವ್ಯಾಯಾಮಗಳು', 'നിങ്ങളുടെ വ്യായാമങ്ങൾ', 'તમારા વર્કઆઉટ', 'ਤੁਹਾਡੇ ਵਰਕਆਊਟ', 'Tes séances', 'Deine Workouts', 'آپ کی ورزشیں'],
}

WEB = Path(__file__).resolve().parents[3]
OUT = WEB / 'src/lib/i18n/screens/titles'
SHARED = WEB / 'src/lib/i18n/messages'
LANDING = WEB / 'src/lib/i18n/screens/landing'
TITLE = re.compile(r'(?:title:\s*(?:msg\()?|\b(?:t|msg)\()"(TrackCal(?: Play)? — [^"]*)"')


def titles():
    files = sorted((WEB / 'src/app').rglob('page.tsx')) + [WEB / 'src/routes.tsx']
    return {m for path in files for m in TITLE.findall(path.read_text(encoding='utf-8'))}


def full(key, value):
    return value if value.startswith('TrackCal') else f'TrackCal — {value}'


def main():
    used = titles()
    ours = set(T) | set(FROM_LANDING)
    assert not ours - used, f'not used any more: {sorted(ours - used)}'
    for code in ALL:
        shared = json.loads((SHARED / f'{code}.json').read_text(encoding='utf-8'))
        missing, here = used - set(shared), set(FROM_LANDING) | (set(T) if code in LANGS else set())
        assert missing <= here, f'{code}: not translated: {sorted(missing - here)}'
        assert not here - missing, f'{code}: already in the shared catalog, delete here: {sorted(here - missing)}'
    for key, row in T.items():
        assert len(row) == len(LANGS), f'"{key}" has {len(row)} translations for {len(LANGS)} languages'
        assert all(value.strip() for value in row), f'"{key}" has an empty translation'
    OUT.mkdir(parents=True, exist_ok=True)
    for code in ALL:
        landing = json.loads((LANDING / f'{code}.json').read_text(encoding='utf-8'))
        texts = {key: f'TrackCal — {landing[part]}' for key, part in FROM_LANDING.items()}
        if code in LANGS:
            texts |= {key: full(key, row[LANGS.index(code)]) for key, row in T.items()}
        (OUT / f'{code}.json').write_text(json.dumps(dict(sorted(texts.items())), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'titles: {len(T)} titles x {len(LANGS)} languages, {len(FROM_LANDING)} from the landing page x {len(ALL)} -> {OUT}')

if __name__ == '__main__':
    main()
