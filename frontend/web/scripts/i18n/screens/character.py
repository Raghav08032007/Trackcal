"""Newer texts of the character studio (src/components/avatar-studio.tsx and the outfit colours in src/lib/avatar-look.ts), in
their own small files so the shared catalog (src/lib/i18n/messages) can stay as it is:

    backend/.venv/Scripts/python frontend/web/scripts/i18n/screens/character.py

writes src/lib/i18n/screens/character/<code>.json. The studio loads them with loadScreenTexts(). It stops if a text on the screen
is in neither the shared catalog nor this table, a row here is no longer used (or has moved to the shared catalog), a row has the
wrong number of languages, or a {placeholder} was changed. Drafts, waiting for a native speaker's review (docs/LANGUAGES.md)."""
import json
import re
from pathlib import Path

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'kn', 'ml', 'gu', 'pa', 'es', 'pt', 'id', 'fr', 'de', 'ar', 'ur']

T = {
    "I couldn't find you clearly. Try a well-lit photo facing the camera, or pick the colours yourself.": [
        'मैं आपको साफ़ नहीं देख पाया। कैमरे की ओर मुँह करके अच्छी रोशनी वाली फ़ोटो आज़माएँ, या रंग खुद चुनें।',
        'আপনাকে স্পষ্ট দেখতে পাইনি। ক্যামেরার দিকে মুখ করে ভালো আলোয় তোলা ছবি দিন, অথবা নিজেই রং বেছে নিন।',
        'तुम्ही स्पष्ट दिसला नाहीत. कॅमेऱ्याकडे पाहत, चांगल्या प्रकाशातील फोटो वापरून पाहा, किंवा रंग स्वतः निवडा.',
        'మిమ్మల్ని స్పష్టంగా గుర్తించలేకపోయాను. కెమెరా వైపు చూస్తూ మంచి వెలుతురులో తీసిన ఫోటో ప్రయత్నించండి, లేదా రంగులను మీరే ఎంచుకోండి.',
        'உங்களைத் தெளிவாகக் கண்டறிய முடியவில்லை. கேமராவை நோக்கிய, நல்ல வெளிச்சத்தில் எடுத்த புகைப்படத்தை முயற்சிக்கவும், அல்லது நிறங்களை நீங்களே தேர்ந்தெடுக்கவும்.',
        'ನಿಮ್ಮನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. ಕ್ಯಾಮೆರಾದತ್ತ ಮುಖ ಮಾಡಿದ, ಉತ್ತಮ ಬೆಳಕಿನ ಫೋಟೋ ಪ್ರಯತ್ನಿಸಿ, ಅಥವಾ ಬಣ್ಣಗಳನ್ನು ನೀವೇ ಆರಿಸಿ.',
        'നിങ്ങളെ വ്യക്തമായി കണ്ടെത്താനായില്ല. ക്യാമറയ്ക്ക് നേരെ നോക്കുന്ന, നല്ല വെളിച്ചമുള്ള ഫോട്ടോ പരീക്ഷിക്കൂ, അല്ലെങ്കിൽ നിറങ്ങൾ സ്വയം തിരഞ്ഞെടുക്കൂ.',
        'હું તમને સ્પષ્ટ રીતે શોધી શક્યો નહીં. કૅમેરા તરફ જોતો, સારા પ્રકાશવાળો ફોટો અજમાવો, અથવા રંગો જાતે પસંદ કરો.',
        'ਮੈਂ ਤੁਹਾਨੂੰ ਸਾਫ਼ ਨਹੀਂ ਲੱਭ ਸਕਿਆ। ਕੈਮਰੇ ਵੱਲ ਮੂੰਹ ਕਰਕੇ ਚੰਗੀ ਰੋਸ਼ਨੀ ਵਾਲੀ ਫੋਟੋ ਅਜ਼ਮਾਓ, ਜਾਂ ਰੰਗ ਆਪ ਚੁਣੋ।',
        'No pude verte con claridad. Prueba con una foto bien iluminada mirando a la cámara, o elige los colores tú mismo.',
        'Não consegui ver você com clareza. Tente uma foto bem iluminada, de frente para a câmera, ou escolha as cores você mesmo.',
        'Saya tidak bisa melihat Anda dengan jelas. Coba foto dengan cahaya yang baik dan menghadap kamera, atau pilih warnanya sendiri.',
        "Je n'ai pas pu bien vous voir. Essayez une photo bien éclairée, face à l'appareil, ou choisissez les couleurs vous-même.",
        'Ich konnte dich nicht gut erkennen. Versuch ein gut beleuchtetes Foto mit Blick in die Kamera oder wähl die Farben selbst.',
        'لم أتمكن من رؤيتك بوضوح. جرّب صورة جيدة الإضاءة وأنت تنظر إلى الكاميرا، أو اختر الألوان بنفسك.',
        'میں آپ کو صاف نہیں دیکھ سکا۔ کیمرے کی طرف رخ کر کے اچھی روشنی والی تصویر آزمائیں، یا رنگ خود چنیں۔',
    ],
    'Picked from your photo: {parts}. The photo was not kept.': [
        'आपकी फ़ोटो से चुना गया: {parts}। फ़ोटो रखी नहीं गई।',
        'আপনার ছবি থেকে বেছে নেওয়া হয়েছে: {parts}। ছবিটি রাখা হয়নি।',
        'तुमच्या फोटोतून निवडले: {parts}. फोटो ठेवलेला नाही.',
        'మీ ఫోటో నుండి ఎంచుకున్నవి: {parts}. ఫోటోను ఉంచలేదు.',
        'உங்கள் புகைப்படத்திலிருந்து தேர்ந்தெடுத்தவை: {parts}. புகைப்படம் வைத்துக்கொள்ளப்படவில்லை.',
        'ನಿಮ್ಮ ಫೋಟೋದಿಂದ ಆರಿಸಲಾಗಿದೆ: {parts}. ಫೋಟೋವನ್ನು ಇಟ್ಟುಕೊಂಡಿಲ್ಲ.',
        'നിങ്ങളുടെ ഫോട്ടോയിൽ നിന്ന് തിരഞ്ഞെടുത്തത്: {parts}. ഫോട്ടോ സൂക്ഷിച്ചിട്ടില്ല.',
        'તમારા ફોટામાંથી પસંદ કર્યું: {parts}. ફોટો રાખવામાં આવ્યો નથી.',
        'ਤੁਹਾਡੀ ਫੋਟੋ ਤੋਂ ਚੁਣਿਆ: {parts}। ਫੋਟੋ ਰੱਖੀ ਨਹੀਂ ਗਈ।',
        'Tomado de tu foto: {parts}. La foto no se guardó.',
        'Escolhido a partir da sua foto: {parts}. A foto não foi guardada.',
        'Diambil dari foto Anda: {parts}. Foto tidak disimpan.',
        "Repris de votre photo : {parts}. La photo n'a pas été conservée.",
        'Aus deinem Foto übernommen: {parts}. Das Foto wurde nicht behalten.',
        'اختير من صورتك: {parts}. لم يتم الاحتفاظ بالصورة.',
        'آپ کی تصویر سے چنا گیا: {parts}۔ تصویر رکھی نہیں گئی۔',
    ],
    'Some clothes use the nearest colour you have unlocked; closer ones unlock as you train.': [
        'कुछ कपड़ों में आपका अनलॉक किया सबसे नज़दीकी रंग लगा है; ज़्यादा मिलते रंग व्यायाम करते हुए अनलॉक होंगे।',
        'কিছু পোশাকে আপনার আনলক করা সবচেয়ে কাছের রং দেওয়া হয়েছে; আরও মিলে যাওয়া রং ব্যায়াম করতে করতে আনলক হবে।',
        'काही कपड्यांना तुम्ही अनलॉक केलेला सर्वात जवळचा रंग दिला आहे; अधिक जुळणारे रंग व्यायाम करताना अनलॉक होतील.',
        'కొన్ని దుస్తులకు మీరు అన్‌లాక్ చేసిన దగ్గరి రంగు వాడాం; మరింత దగ్గరి రంగులు వ్యాయామం చేస్తున్న కొద్దీ అన్‌లాక్ అవుతాయి.',
        'சில உடைகளுக்கு நீங்கள் திறந்த மிக நெருக்கமான நிறம் பயன்படுத்தப்பட்டுள்ளது; இன்னும் பொருத்தமான நிறங்கள் பயிற்சி செய்யச் செய்யத் திறக்கும்.',
        'ಕೆಲವು ಉಡುಪುಗಳಿಗೆ ನೀವು ಅನ್‌ಲಾಕ್ ಮಾಡಿದ ಹತ್ತಿರದ ಬಣ್ಣ ಬಳಸಲಾಗಿದೆ; ಇನ್ನಷ್ಟು ಹೊಂದುವ ಬಣ್ಣಗಳು ವ್ಯಾಯಾಮ ಮಾಡಿದಂತೆ ಅನ್‌ಲಾಕ್ ಆಗುತ್ತವೆ.',
        'ചില വസ്ത്രങ്ങൾക്ക് നിങ്ങൾ അൺലോക്ക് ചെയ്ത ഏറ്റവും അടുത്ത നിറമാണ് നൽകിയത്; കൂടുതൽ ചേരുന്ന നിറങ്ങൾ പരിശീലിക്കുന്തോറും അൺലോക്ക് ആകും.',
        'કેટલાંક કપડાંમાં તમે અનલૉક કરેલો સૌથી નજીકનો રંગ વપરાયો છે; વધુ મળતા રંગો કસરત કરતાં અનલૉક થશે.',
        'ਕੁਝ ਕੱਪੜਿਆਂ ਵਿੱਚ ਤੁਹਾਡਾ ਅਨਲੌਕ ਕੀਤਾ ਸਭ ਤੋਂ ਨੇੜਲਾ ਰੰਗ ਵਰਤਿਆ ਗਿਆ ਹੈ; ਹੋਰ ਮਿਲਦੇ ਰੰਗ ਕਸਰਤ ਕਰਦਿਆਂ ਅਨਲੌਕ ਹੋਣਗੇ।',
        'Algunas prendas usan el color más parecido que ya desbloqueaste; los más cercanos se desbloquean al entrenar.',
        'Algumas roupas usam a cor mais próxima que você já desbloqueou; as mais parecidas são desbloqueadas conforme você treina.',
        'Beberapa pakaian memakai warna terdekat yang sudah Anda buka; warna yang lebih mirip terbuka seiring Anda berlatih.',
        'Certains vêtements prennent la couleur la plus proche déjà débloquée ; des couleurs plus fidèles se débloquent en vous entraînant.',
        'Manche Kleidungsstücke haben die nächste Farbe, die du schon freigeschaltet hast; passendere schaltest du beim Training frei.',
        'بعض الملابس تستخدم أقرب لون فتحته؛ والألوان الأقرب تُفتح كلما تدرّبت.',
        'کچھ کپڑوں میں آپ کا اَن لاک کیا ہوا قریب ترین رنگ لگا ہے؛ زیادہ ملتے رنگ ورزش کے ساتھ اَن لاک ہوں گے۔',
    ],
    'Read on this device, then discarded: never uploaded or saved. A photo from head to toe gives your clothes too.': [
        'इसी डिवाइस पर पढ़ी जाती है, फिर हटा दी जाती है: न अपलोड होती है, न सहेजी जाती है। सिर से पाँव तक की फ़ोटो से आपके कपड़े भी मिलते हैं।',
        'এই ডিভাইসেই পড়া হয়, তারপর মুছে ফেলা হয়: কখনো আপলোড বা সংরক্ষণ হয় না। মাথা থেকে পা পর্যন্ত ছবি দিলে আপনার পোশাকও পাওয়া যায়।',
        'याच डिव्हाइसवर वाचला जातो, मग टाकून दिला जातो: कधीही अपलोड किंवा जतन होत नाही. डोक्यापासून पायापर्यंतच्या फोटोतून तुमचे कपडेही मिळतात.',
        'ఈ పరికరంలోనే చదివి, ఆ తర్వాత తొలగిస్తాం: ఎప్పుడూ అప్‌లోడ్ లేదా సేవ్ చేయం. తల నుండి కాళ్ల వరకు ఉన్న ఫోటో మీ దుస్తులను కూడా ఇస్తుంది.',
        'இந்தச் சாதனத்திலேயே படிக்கப்பட்டு, பிறகு நீக்கப்படும்: ஒருபோதும் பதிவேற்றப்படவோ சேமிக்கப்படவோ இல்லை. தலை முதல் கால் வரையிலான புகைப்படம் உங்கள் உடைகளையும் தரும்.',
        'ಈ ಸಾಧನದಲ್ಲೇ ಓದಿ, ನಂತರ ಅಳಿಸಲಾಗುತ್ತದೆ: ಎಂದಿಗೂ ಅಪ್‌ಲೋಡ್ ಅಥವಾ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ. ತಲೆಯಿಂದ ಕಾಲಿನವರೆಗಿನ ಫೋಟೋ ನಿಮ್ಮ ಉಡುಪುಗಳನ್ನೂ ನೀಡುತ್ತದೆ.',
        'ഈ ഉപകരണത്തിൽ തന്നെ വായിച്ച് പിന്നീട് ഒഴിവാക്കും: ഒരിക്കലും അപ്‌ലോഡ് ചെയ്യുകയോ സൂക്ഷിക്കുകയോ ഇല്ല. തല മുതൽ കാൽ വരെയുള്ള ഫോട്ടോയിൽ നിന്ന് നിങ്ങളുടെ വസ്ത്രങ്ങളും കിട്ടും.',
        'આ જ ડિવાઇસ પર વાંચીને પછી કાઢી નખાય છે: ક્યારેય અપલોડ કે સાચવવામાં આવતો નથી. માથાથી પગ સુધીના ફોટામાંથી તમારાં કપડાં પણ મળે છે.',
        "ਇਸੇ ਡਿਵਾਈਸ 'ਤੇ ਪੜ੍ਹੀ ਜਾਂਦੀ ਹੈ, ਫਿਰ ਹਟਾ ਦਿੱਤੀ ਜਾਂਦੀ ਹੈ: ਕਦੇ ਅੱਪਲੋਡ ਜਾਂ ਸੰਭਾਲੀ ਨਹੀਂ ਜਾਂਦੀ। ਸਿਰ ਤੋਂ ਪੈਰਾਂ ਤੱਕ ਦੀ ਫੋਟੋ ਨਾਲ ਤੁਹਾਡੇ ਕੱਪੜੇ ਵੀ ਮਿਲਦੇ ਹਨ।",
        'Se lee en este dispositivo y luego se descarta: nunca se sube ni se guarda. Una foto de cuerpo entero también da tu ropa.',
        'É lida neste dispositivo e depois descartada: nunca é enviada nem salva. Uma foto de corpo inteiro também traz suas roupas.',
        'Dibaca di perangkat ini, lalu dibuang: tidak pernah diunggah atau disimpan. Foto dari kepala sampai kaki juga memberi warna pakaian Anda.',
        'Lue sur cet appareil, puis effacée : jamais envoyée ni enregistrée. Une photo de la tête aux pieds donne aussi vos vêtements.',
        'Wird auf diesem Gerät gelesen und dann verworfen: nie hochgeladen oder gespeichert. Ein Foto von Kopf bis Fuß liefert auch deine Kleidung.',
        'تُقرأ على هذا الجهاز ثم تُحذف: لا تُرفع ولا تُحفظ أبدًا. صورة من الرأس إلى القدمين تعطي ملابسك أيضًا.',
        'اسی ڈیوائس پر پڑھی جاتی ہے، پھر ہٹا دی جاتی ہے: کبھی اپ لوڈ یا محفوظ نہیں ہوتی۔ سر سے پاؤں تک کی تصویر سے آپ کے کپڑے بھی ملتے ہیں۔',
    ],
    'Navy': ['नेवी', 'নেভি', 'नेव्ही', 'నేవీ', 'கடற்படை நீலம்', 'ನೇವಿ', 'നേവി', 'નેવી', 'ਨੇਵੀ', 'Azul marino', 'Azul-marinho', 'Biru dongker', 'Bleu marine', 'Marineblau', 'كحلي', 'نیوی'],
    'Charcoal': ['गहरा स्लेटी', 'গাঢ় ধূসর', 'गडद राखाडी', 'ముదురు బూడిద', 'அடர் சாம்பல்', 'ಗಾಢ ಬೂದು', 'കടും ചാരനിറം', 'ઘેરો રાખોડી', 'ਗੂੜ੍ਹਾ ਸਲੇਟੀ', 'Gris marengo', 'Cinza-chumbo', 'Abu-abu arang', 'Anthracite', 'Anthrazit', 'رمادي فحمي', 'گہرا سلیٹی'],
    'Light grey': ['हल्का स्लेटी', 'হালকা ধূসর', 'फिकट राखाडी', 'లేత బూడిద', 'வெளிர் சாம்பல்', 'ತಿಳಿ ಬೂದು', 'ഇളം ചാരനിറം', 'આછો રાખોડી', 'ਹਲਕਾ ਸਲੇਟੀ', 'Gris claro', 'Cinza-claro', 'Abu-abu muda', 'Gris clair', 'Hellgrau', 'رمادي فاتح', 'ہلکا سلیٹی'],
    'Grey': ['स्लेटी', 'ধূসর', 'राखाडी', 'బూడిద', 'சாம்பல்', 'ಬೂದು', 'ചാരനിറം', 'રાખોડી', 'ਸਲੇਟੀ', 'Gris', 'Cinza', 'Abu-abu', 'Gris', 'Grau', 'رمادي', 'سلیٹی'],
    'Beige': ['बेज', 'বেইজ', 'बेज', 'లేత గోధుమ', 'வெளிர் பழுப்பு', 'ತಿಳಿ ಕಂದು', 'ബീജ്', 'બેજ', 'ਬੇਜ', 'Beige', 'Bege', 'Krem', 'Beige', 'Beige', 'بيج', 'بیج'],
    'Brown': ['भूरा', 'বাদামি', 'तपकिरी', 'గోధుమ', 'பழுப்பு', 'ಕಂದು', 'തവിട്ട്', 'કથ્થઈ', 'ਭੂਰਾ', 'Marrón', 'Marrom', 'Cokelat', 'Marron', 'Braun', 'بني', 'بھورا'],
    'Maroon': ['मैरून', 'মেরুন', 'मरून', 'మెరూన్', 'மரூன்', 'ಮರೂನ್', 'മെറൂൺ', 'મરૂન', 'ਮੈਰੂਨ', 'Granate', 'Bordô', 'Merah marun', 'Bordeaux', 'Weinrot', 'عنابي', 'میرون'],
}

HERE = Path(__file__).resolve().parent
WEB = HERE.parents[2]
FILES = [WEB / 'src' / 'components' / 'avatar-studio.tsx', WEB / 'src' / 'lib' / 'avatar-look.ts']
SHARED = WEB / 'src' / 'lib' / 'i18n' / 'messages' / 'hi.json'
OUT = WEB / 'src' / 'lib' / 'i18n' / 'screens' / 'character'


def screen_texts():
    found = set()
    for path in FILES:
        source = path.read_text(encoding='utf-8')
        found |= {json.loads(f'"{m}"') for m in re.findall(r'\b(?:t|msg)\(\s*"((?:[^"\\]|\\.)*)"', source)}
        found |= {m.replace("\\'", "'") for m in re.findall(r"\b(?:t|msg)\(\s*'((?:[^'\\]|\\.)*)'", source)}
    shared = set(json.loads(SHARED.read_text(encoding='utf-8')))
    return found - shared, shared


def main():
    needed, shared = screen_texts()
    assert needed == set(T), f'not translated: {sorted(needed - set(T))}; not needed here: {sorted(set(T) - needed)}'
    assert not set(T) & shared, f'already in the shared catalog: {sorted(set(T) & shared)}'
    for key, row in T.items():
        assert len(row) == len(LANGS), f'"{key}" has {len(row)} translations for {len(LANGS)} languages'
        wanted = sorted(re.findall(r'\{\w+\}', key))
        for code, value in zip(LANGS, row):
            assert value.strip() and sorted(re.findall(r'\{\w+\}', value)) == wanted, f'{code}: "{key}" lost or changed a placeholder'
    OUT.mkdir(parents=True, exist_ok=True)
    for i, code in enumerate(LANGS):
        catalog = {key: row[i] for key, row in sorted(T.items())}
        (OUT / f'{code}.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'character: {len(T)} texts x {len(LANGS)} languages -> {OUT}')


if __name__ == '__main__':
    main()
