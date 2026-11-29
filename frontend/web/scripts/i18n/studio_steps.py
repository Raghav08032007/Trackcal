"""Phase 4b: the character studio in three steps (components/avatar-studio.tsx). Draft: native review needed.
Columns: hi, bn, mr, te, ta, es, pt, id, ar, kn, ml, gu, pa, ur, fr, de."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar', 'kn', 'ml', 'gu', 'pa', 'ur', 'fr', 'de']

T = {
 "1 · You": ["1 · आप", "1 · আপনি", "1 · तुम्ही", "1 · మీరు", "1 · நீங்கள்", "1 · Tú", "1 · Você", "1 · Kamu", "1 · أنت", "1 · ನೀವು", "1 · നിങ്ങൾ", "1 · તમે", "1 · ਤੁਸੀਂ", "1 · آپ", "1 · Toi", "1 · Du"],
 "2 · Clothes": ["2 · कपड़े", "2 · পোশাক", "2 · कपडे", "2 · దుస్తులు", "2 · உடைகள்", "2 · Ropa", "2 · Roupas", "2 · Pakaian", "2 · الملابس", "2 · ಬಟ್ಟೆ", "2 · വസ്ത്രം", "2 · કપડાં", "2 · ਕੱਪੜੇ", "2 · کپڑے", "2 · Tenue", "2 · Kleidung"],
 "3 · Extras": ["3 · अतिरिक्त", "3 · বাড়তি", "3 · अतिरिक्त", "3 · అదనపు", "3 · கூடுதல்", "3 · Extras", "3 · Extras", "3 · Tambahan", "3 · إضافات", "3 · ಹೆಚ್ಚುವರಿ", "3 · അധികം", "3 · વધારાનું", "3 · ਵਾਧੂ", "3 · اضافی", "3 · Extras", "3 · Extras"],
 "Woman": ["महिला", "মহিলা", "स्त्री", "మహిళ", "பெண்", "Mujer", "Mulher", "Perempuan", "امرأة", "ಮಹಿಳೆ", "സ്ത്രീ", "સ્ત્રી", "ਔਰਤ", "عورت", "Femme", "Frau"],
 "Man": ["पुरुष", "পুরুষ", "पुरुष", "పురుషుడు", "ஆண்", "Hombre", "Homem", "Laki-laki", "رجل", "ಪುರುಷ", "പുരുഷൻ", "પુરુષ", "ਮਰਦ", "مرد", "Homme", "Mann"],
 "Character steps": ["कैरेक्टर बनाने के चरण", "চরিত্র তৈরির ধাপ", "पात्र बनवण्याच्या पायऱ्या", "పాత్ర తయారీ దశలు", "கதாபாத்திர உருவாக்கப் படிகள்", "Pasos del personaje", "Etapas do personagem", "Langkah karakter", "خطوات الشخصية", "ಪಾತ್ರದ ಹಂತಗಳು", "കഥാപാത്ര ഘട്ടങ്ങൾ", "પાત્રનાં પગલાં", "ਕਿਰਦਾਰ ਦੇ ਪੜਾਅ", "کردار کے مراحل", "Étapes du personnage", "Schritte für deine Figur"],
}
