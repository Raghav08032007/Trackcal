"""Server translations, Phase 23 rings, streaks and the recap (routers/rings.py, the gateway).
Draft: native review needed. Columns: hi, bn, mr, te, ta, es, pt, id, ar."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar']

T = {
 "A day counts when you close 2 of your 3 rings. Every 7 days in a row earn a freeze (you can hold 2), and a freeze covers a missed day by itself. Rest days keep your streak going.": [
  "जिस दिन आप अपनी 3 में से 2 रिंग पूरी करते हैं, वह दिन गिना जाता है। लगातार हर 7 दिन पर एक फ़्रीज़ मिलता है (आप 2 रख सकते हैं), और फ़्रीज़ छूटे हुए दिन को अपने-आप बचा लेता है। आराम के दिन आपकी स्ट्रीक जारी रखते हैं।",
  "যেদিন আপনি ৩টির মধ্যে ২টি রিং পূরণ করেন, সেই দিনটি গোনা হয়। টানা প্রতি ৭ দিনে একটি ফ্রিজ পাবেন (২টি রাখা যায়), আর ফ্রিজ বাদ পড়া দিনটি নিজে থেকেই রক্ষা করে। বিশ্রামের দিনে আপনার স্ট্রিক চলতে থাকে।",
  "ज्या दिवशी तुम्ही 3 पैकी 2 रिंग पूर्ण करता, तो दिवस मोजला जातो. सलग प्रत्येक 7 दिवसांनी एक फ्रीझ मिळतो (तुम्ही 2 ठेवू शकता), आणि फ्रीझ चुकलेला दिवस आपोआप वाचवतो. विश्रांतीच्या दिवशी तुमची स्ट्रीक चालू राहते.",
  "మీ 3 రింగ్‌లలో 2 పూర్తి చేసిన రోజు లెక్కలోకి వస్తుంది. వరుసగా ప్రతి 7 రోజులకు ఒక ఫ్రీజ్ వస్తుంది (2 వరకు ఉంచుకోవచ్చు), తప్పిన రోజును ఫ్రీజ్ దానంతట అదే కాపాడుతుంది. విశ్రాంతి రోజులు మీ స్ట్రీక్‌ను కొనసాగిస్తాయి.",
  "உங்கள் 3 வளையங்களில் 2-ஐ நிறைவு செய்யும் நாள் கணக்கில் சேரும். தொடர்ந்து ஒவ்வொரு 7 நாட்களுக்கும் ஒரு ஃப்ரீஸ் கிடைக்கும் (2 வரை வைத்திருக்கலாம்), தவறிய நாளை ஃப்ரீஸ் தானாகவே காக்கும். ஓய்வு நாட்கள் உங்கள் தொடரைத் தொடரச் செய்கின்றன.",
  "Un día cuenta cuando cierras 2 de tus 3 anillos. Cada 7 días seguidos ganas un congelador de racha (puedes tener 2), que cubre un día perdido por sí solo. Los días de descanso mantienen tu racha.",
  "Um dia conta quando você fecha 2 dos seus 3 anéis. A cada 7 dias seguidos você ganha um congelamento (pode guardar 2), que cobre sozinho um dia perdido. Dias de descanso mantêm sua sequência.",
  "Satu hari dihitung saat kamu menutup 2 dari 3 cincinmu. Setiap 7 hari berturut-turut memberi satu pembeku (bisa simpan 2), dan pembeku melindungi hari yang terlewat dengan sendirinya. Hari istirahat menjaga runtutanmu.",
  "يُحتسب اليوم عندما تُغلق حلقتين من حلقاتك الثلاث. كل 7 أيام متتالية تمنحك تجميدًا (يمكنك الاحتفاظ باثنين)، ويغطي التجميد يومًا فائتًا تلقائيًا. أيام الراحة تُبقي سلسلتك مستمرة."],
 "You've used this week's 2 rest days. Your streak can still use a freeze.": [
  "आपने इस हफ़्ते के 2 आराम के दिन इस्तेमाल कर लिए हैं। आपकी स्ट्रीक अब भी फ़्रीज़ का इस्तेमाल कर सकती है।",
  "আপনি এই সপ্তাহের ২টি বিশ্রামের দিন ব্যবহার করেছেন। আপনার স্ট্রিক এখনও একটি ফ্রিজ ব্যবহার করতে পারে।",
  "तुम्ही या आठवड्याचे 2 विश्रांतीचे दिवस वापरले आहेत. तुमची स्ट्रीक अजूनही फ्रीझ वापरू शकते.",
  "ఈ వారం 2 విశ్రాంతి రోజులు వాడేశారు. మీ స్ట్రీక్ ఇంకా ఒక ఫ్రీజ్‌ను వాడుకోగలదు.",
  "இந்த வாரத்தின் 2 ஓய்வு நாட்களைப் பயன்படுத்திவிட்டீர்கள். உங்கள் தொடர் இன்னும் ஒரு ஃப்ரீஸைப் பயன்படுத்தலாம்.",
  "Ya usaste los 2 días de descanso de esta semana. Tu racha aún puede usar un congelador.",
  "Você já usou os 2 dias de descanso desta semana. Sua sequência ainda pode usar um congelamento.",
  "Kamu sudah memakai 2 hari istirahat minggu ini. Runtutanmu masih bisa memakai pembeku.",
  "استخدمت يومَي الراحة لهذا الأسبوع. لا يزال بإمكان سلسلتك استخدام تجميد."],
 "Choose a year.": ["एक साल चुनें।", "একটি বছর বেছে নিন।", "एक वर्ष निवडा.", "ఒక సంవత్సరం ఎంచుకోండి.", "ஒரு ஆண்டைத் தேர்ந்தெடுங்கள்.", "Elige un año.", "Escolha um ano.", "Pilih satu tahun.", "اختر سنة."],
 "Choose a month.": ["एक महीना चुनें।", "একটি মাস বেছে নিন।", "एक महिना निवडा.", "ఒక నెల ఎంచుకోండి.", "ஒரு மாதத்தைத் தேர்ந்தெடுங்கள்.", "Elige un mes.", "Escolha um mês.", "Pilih satu bulan.", "اختر شهرًا."],
 "Each ring gives up to 100 points a day, so closing it is the most it can earn: going far past your goal never wins. Weeks start on Monday. Only your points and rings closed are shown.": [
  "हर रिंग से दिन में ज़्यादा से ज़्यादा 100 अंक मिलते हैं, यानी रिंग पूरी करना ही सबसे ज़्यादा कमाई है: लक्ष्य से बहुत आगे जाने से कोई नहीं जीतता। हफ़्ता सोमवार से शुरू होता है। सिर्फ़ आपके अंक और पूरी हुई रिंग दिखती हैं।",
  "প্রতিটি রিং দিনে সর্বোচ্চ ১০০ পয়েন্ট দেয়, তাই রিং পূরণ করাই সবচেয়ে বেশি: লক্ষ্যের অনেক বেশি করে কেউ জেতে না। সপ্তাহ শুরু হয় সোমবার। শুধু আপনার পয়েন্ট আর পূরণ হওয়া রিং দেখানো হয়।",
  "प्रत्येक रिंग दिवसाला जास्तीत जास्त 100 गुण देते, म्हणजे रिंग पूर्ण करणे हीच सर्वाधिक कमाई: ध्येयापेक्षा खूप पुढे जाऊन कोणी जिंकत नाही. आठवडा सोमवारपासून सुरू होतो. फक्त तुमचे गुण आणि पूर्ण झालेल्या रिंग दिसतात.",
  "ప్రతి రింగ్ రోజుకు గరిష్ఠంగా 100 పాయింట్లు ఇస్తుంది, అంటే రింగ్ పూర్తి చేయడమే అత్యధికం: లక్ష్యం కంటే చాలా ఎక్కువ చేసి ఎవరూ గెలవరు. వారం సోమవారం మొదలవుతుంది. మీ పాయింట్లు, పూర్తయిన రింగ్‌లు మాత్రమే కనిపిస్తాయి.",
  "ஒவ்வொரு வளையமும் நாளுக்கு அதிகபட்சம் 100 புள்ளிகள் தரும், அதனால் வளையத்தை நிறைவு செய்வதே அதிகபட்சம்: இலக்கைத் தாண்டி அதிகம் செய்வதால் யாரும் வெல்வதில்லை. வாரம் திங்கள்கிழமை தொடங்கும். உங்கள் புள்ளிகளும் நிறைவான வளையங்களும் மட்டுமே காட்டப்படும்.",
  "Cada anillo da hasta 100 puntos al día, así que cerrarlo es lo máximo que puede sumar: pasarse mucho de tu meta nunca gana. Las semanas empiezan el lunes. Solo se muestran tus puntos y los anillos cerrados.",
  "Cada anel dá até 100 pontos por dia, então fechá-lo é o máximo que ele rende: passar muito da meta nunca vence. As semanas começam na segunda-feira. Só aparecem seus pontos e os anéis fechados.",
  "Setiap cincin memberi paling banyak 100 poin sehari, jadi menutupnya adalah hasil tertinggi: jauh melewati targetmu tidak pernah menang. Minggu dimulai hari Senin. Hanya poinmu dan cincin yang tertutup yang ditampilkan.",
  "تمنح كل حلقة 100 نقطة على الأكثر في اليوم، فإغلاقها هو أقصى ما تكسبه: تجاوز هدفك كثيرًا لا يفوز أبدًا. يبدأ الأسبوع يوم الاثنين. تظهر نقاطك والحلقات المغلقة فقط."],
 "Join the club first.": ["पहले क्लब से जुड़ें।", "আগে ক্লাবে যোগ দিন।", "आधी क्लबमध्ये सामील व्हा.", "ముందు క్లబ్‌లో చేరండి.", "முதலில் கிளப்பில் சேருங்கள்.", "Únete primero al club.", "Entre no clube primeiro.", "Gabung ke klub dulu.", "انضم إلى النادي أولًا."],
 "Rings are unavailable right now. Nothing was changed; retry in a moment.": [
  "रिंग अभी उपलब्ध नहीं हैं। कुछ नहीं बदला; थोड़ी देर में फिर कोशिश करें।", "রিং এখন পাওয়া যাচ্ছে না। কিছুই বদলায়নি; একটু পরে আবার চেষ্টা করুন।",
  "रिंग सध्या उपलब्ध नाहीत. काहीही बदलले नाही; थोड्या वेळाने पुन्हा प्रयत्न करा.", "రింగ్‌లు ఇప్పుడు అందుబాటులో లేవు. ఏదీ మారలేదు; కాసేపట్లో మళ్లీ ప్రయత్నించండి.",
  "வளையங்கள் இப்போது கிடைக்கவில்லை. எதுவும் மாற்றப்படவில்லை; சிறிது நேரத்தில் மீண்டும் முயலுங்கள்.", "Los anillos no están disponibles ahora. No se cambió nada; inténtalo en un momento.",
  "Os anéis não estão disponíveis agora. Nada foi alterado; tente de novo em instantes.", "Cincin sedang tidak tersedia. Tidak ada yang diubah; coba lagi sebentar lagi.",
  "الحلقات غير متاحة الآن. لم يتغير شيء؛ أعد المحاولة بعد قليل."],
}
