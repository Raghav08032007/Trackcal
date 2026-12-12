"""Server translations, Phase 21 cycle tracking (routers/cycle.py, services/cycle.py, the gateway).
Draft: native review needed. Columns: hi, bn, mr, te, ta, es, pt, id, ar."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar']

T = {
 "Choose one of the options.": [
  "विकल्पों में से एक चुनें।", "বিকল্পগুলোর একটি বেছে নিন।", "पर्यायांपैकी एक निवडा.", "ఎంపికలలో ఒకదాన్ని ఎంచుకోండి.", "விருப்பங்களில் ஒன்றைத் தேர்ந்தெடுக்கவும்.",
  "Elige una de las opciones.", "Escolha uma das opções.", "Pilih salah satu opsi.", "اختر أحد الخيارات."],
 "A cycle is 15 to 90 days and a period 1 to 14 days.": [
  "चक्र 15 से 90 दिन का और माहवारी 1 से 14 दिन की होती है।", "চক্র ১৫ থেকে ৯০ দিনের এবং পিরিয়ড ১ থেকে ১৪ দিনের হয়।", "चक्र 15 ते 90 दिवसांचे आणि पाळी 1 ते 14 दिवसांची असते.",
  "చక్రం 15 నుండి 90 రోజులు, పీరియడ్ 1 నుండి 14 రోజులు ఉంటుంది.", "சுழற்சி 15 முதல் 90 நாட்கள், மாதவிடாய் 1 முதல் 14 நாட்கள்.",
  "Un ciclo dura de 15 a 90 días y una regla de 1 a 14 días.", "Um ciclo dura de 15 a 90 dias e uma menstruação de 1 a 14 dias.",
  "Siklus berlangsung 15 sampai 90 hari dan haid 1 sampai 14 hari.", "تتراوح الدورة بين 15 و90 يومًا والحيض بين يوم و14 يومًا."],
 "A resting temperature is between 35.0 and 38.5 °C.": [
  "आराम का तापमान 35.0 से 38.5 °C के बीच होता है।", "বিশ্রামের তাপমাত্রা ৩৫.০ থেকে ৩৮.৫ °C এর মধ্যে হয়।", "विश्रांतीचे तापमान 35.0 ते 38.5 °C दरम्यान असते.",
  "విశ్రాంతి ఉష్ణోగ్రత 35.0 నుండి 38.5 °C మధ్య ఉంటుంది.", "ஓய்வு வெப்பநிலை 35.0 முதல் 38.5 °C வரை இருக்கும்.",
  "La temperatura en reposo está entre 35,0 y 38,5 °C.", "A temperatura em repouso fica entre 35,0 e 38,5 °C.",
  "Suhu istirahat berada di antara 35,0 dan 38,5 °C.", "درجة حرارة الراحة بين 35.0 و38.5 °م."],
 "That day has not happened yet.": [
  "वह दिन अभी आया नहीं है।", "সেই দিনটি এখনো আসেনি।", "तो दिवस अजून आलेला नाही.", "ఆ రోజు ఇంకా రాలేదు.", "அந்த நாள் இன்னும் வரவில்லை.",
  "Ese día todavía no ha llegado.", "Esse dia ainda não chegou.", "Hari itu belum tiba.", "لم يأتِ ذلك اليوم بعد."],
 "Only the last two years can be changed.": [
  "केवल पिछले दो साल बदले जा सकते हैं।", "শুধু গত দুই বছর বদলানো যায়।", "फक्त मागील दोन वर्षे बदलता येतात.", "గత రెండు సంవత్సరాలను మాత్రమే మార్చవచ్చు.",
  "கடந்த இரண்டு ஆண்டுகளை மட்டுமே மாற்ற முடியும்.", "Solo se pueden cambiar los dos últimos años.", "Só é possível alterar os últimos dois anos.",
  "Hanya dua tahun terakhir yang bisa diubah.", "يمكن تغيير آخر سنتين فقط."],
 "Enter your cycle PIN first.": [
  "पहले अपना चक्र PIN डालें।", "আগে আপনার চক্রের PIN দিন।", "आधी तुमचा चक्र PIN टाका.", "ముందుగా మీ సైకిల్ PIN నమోదు చేయండి.", "முதலில் உங்கள் சுழற்சி PIN-ஐ உள்ளிடவும்.",
  "Primero escribe tu PIN del ciclo.", "Primeiro digite o PIN do ciclo.", "Masukkan PIN siklus Anda dulu.", "أدخل رمز PIN الخاص بالدورة أولًا."],
 "Choose a due date within the next 42 weeks.": [
  "अगले 42 हफ़्तों के भीतर की नियत तारीख चुनें।", "পরের ৪২ সপ্তাহের মধ্যে প্রসবের তারিখ বেছে নিন।", "पुढील 42 आठवड्यांतील अपेक्षित तारीख निवडा.",
  "రాబోయే 42 వారాలలో డెలివరీ తేదీని ఎంచుకోండి.", "அடுத்த 42 வாரங்களுக்குள் பிரசவ தேதியைத் தேர்ந்தெடுக்கவும்.",
  "Elige una fecha prevista de parto dentro de las próximas 42 semanas.", "Escolha uma data prevista do parto nas próximas 42 semanas.",
  "Pilih perkiraan tanggal lahir dalam 42 minggu ke depan.", "اختر موعد ولادة متوقعًا خلال الأسابيع الـ42 القادمة."],
 "Choose the birth date within the last two years.": [
  "पिछले दो साल के भीतर की जन्म तारीख चुनें।", "গত দুই বছরের মধ্যে জন্মের তারিখ বেছে নিন।", "मागील दोन वर्षांतील जन्मतारीख निवडा.",
  "గత రెండు సంవత్సరాలలోని పుట్టిన తేదీని ఎంచుకోండి.", "கடந்த இரண்டு ஆண்டுகளுக்குள் பிறந்த தேதியைத் தேர்ந்தெடுக்கவும்.",
  "Elige la fecha del parto dentro de los dos últimos años.", "Escolha a data do parto nos últimos dois anos.",
  "Pilih tanggal persalinan dalam dua tahun terakhir.", "اختر تاريخ الولادة خلال آخر سنتين."],
 "That password is not right.": [
  "वह पासवर्ड सही नहीं है।", "পাসওয়ার্ডটি সঠিক নয়।", "तो पासवर्ड बरोबर नाही.", "ఆ పాస్‌వర్డ్ సరైనది కాదు.", "அந்தக் கடவுச்சொல் சரியில்லை.",
  "Esa contraseña no es correcta.", "Essa senha não está certa.", "Kata sandi itu salah.", "كلمة المرور هذه غير صحيحة."],
 "To change the PIN, remove it first by erasing your cycle data, or set a password for your account.": [
  "PIN बदलने के लिए पहले अपना चक्र डेटा मिटाकर उसे हटाएँ, या अपने खाते के लिए पासवर्ड सेट करें।",
  "PIN বদলাতে আগে চক্রের ডেটা মুছে সেটি সরান, অথবা অ্যাকাউন্টের জন্য একটি পাসওয়ার্ড সেট করুন।",
  "PIN बदलण्यासाठी आधी चक्र डेटा पुसून तो काढा, किंवा खात्यासाठी पासवर्ड सेट करा.",
  "PIN మార్చడానికి ముందుగా మీ సైకిల్ డేటాను తొలగించి దాన్ని తీసేయండి, లేదా మీ ఖాతాకు పాస్‌వర్డ్ పెట్టండి.",
  "PIN-ஐ மாற்ற முதலில் சுழற்சி தரவை அழித்து அதை நீக்கவும், அல்லது உங்கள் கணக்கிற்குக் கடவுச்சொல் அமைக்கவும்.",
  "Para cambiar el PIN, quítalo primero borrando los datos del ciclo, o pon una contraseña a tu cuenta.",
  "Para trocar o PIN, remova-o primeiro apagando os dados do ciclo, ou defina uma senha para a conta.",
  "Untuk mengganti PIN, hapus dulu dengan menghapus data siklus, atau buat kata sandi untuk akun Anda.",
  "لتغيير رمز PIN، أزله أولًا بمسح بيانات الدورة، أو عيّن كلمة مرور لحسابك."],
 "Too many wrong PINs. Remove the PIN with your account password, or erase your cycle data.": [
  "बहुत बार गलत PIN। अपने खाते के पासवर्ड से PIN हटाएँ, या अपना चक्र डेटा मिटाएँ।",
  "অনেকবার ভুল PIN। অ্যাকাউন্টের পাসওয়ার্ড দিয়ে PIN সরান, অথবা চক্রের ডেটা মুছুন।",
  "खूप वेळा चुकीचा PIN. खात्याच्या पासवर्डने PIN काढा, किंवा चक्र डेटा पुसा.",
  "చాలాసార్లు తప్పు PIN. మీ ఖాతా పాస్‌వర్డ్‌తో PIN తీసేయండి, లేదా సైకిల్ డేటాను తొలగించండి.",
  "பலமுறை தவறான PIN. கணக்கு கடவுச்சொல்லுடன் PIN-ஐ நீக்கவும், அல்லது சுழற்சி தரவை அழிக்கவும்.",
  "Demasiados PIN incorrectos. Quita el PIN con la contraseña de tu cuenta o borra los datos del ciclo.",
  "PINs errados demais. Remova o PIN com a senha da conta ou apague os dados do ciclo.",
  "Terlalu banyak PIN salah. Hapus PIN dengan kata sandi akun, atau hapus data siklus Anda.",
  "رموز PIN خاطئة كثيرة. أزل الرمز بكلمة مرور حسابك، أو امسح بيانات الدورة."],
 "That PIN is not right. Tries left: {n}": [
  "वह PIN सही नहीं है। बचे प्रयास: {n}", "PIN সঠিক নয়। বাকি চেষ্টা: {n}", "तो PIN बरोबर नाही. उरलेले प्रयत्न: {n}", "ఆ PIN సరైనది కాదు. మిగిలిన ప్రయత్నాలు: {n}",
  "அந்த PIN சரியில்லை. மீதமுள்ள முயற்சிகள்: {n}", "Ese PIN no es correcto. Intentos restantes: {n}", "Esse PIN não está certo. Tentativas restantes: {n}",
  "PIN itu salah. Sisa percobaan: {n}", "رمز PIN غير صحيح. المحاولات المتبقية: {n}"],
 "Partner sharing is for adults.": [
  "पार्टनर के साथ साझा करना वयस्कों के लिए है।", "সঙ্গীর সঙ্গে শেয়ার করা প্রাপ্তবয়স্কদের জন্য।", "जोडीदारासोबत शेअर करणे प्रौढांसाठी आहे.",
  "భాగస్వామితో పంచుకోవడం పెద్దలకు మాత్రమే.", "துணையுடன் பகிர்வது பெரியவர்களுக்கு மட்டும்.", "Compartir con la pareja es para personas adultas.",
  "Compartilhar com parceiro é para adultos.", "Berbagi dengan pasangan hanya untuk orang dewasa.", "المشاركة مع الشريك للبالغين فقط."],
 "Set up cycle tracking first.": [
  "पहले चक्र ट्रैकिंग सेट करें।", "আগে চক্র ট্র্যাকিং চালু করুন।", "आधी चक्र ट्रॅकिंग सेट करा.", "ముందుగా సైకిల్ ట్రాకింగ్ సెటప్ చేయండి.", "முதலில் சுழற்சி கண்காணிப்பை அமைக்கவும்.",
  "Primero configura el seguimiento del ciclo.", "Configure primeiro o acompanhamento do ciclo.", "Atur pelacakan siklus terlebih dulu.", "أعدّ تتبع الدورة أولًا."],
 "You can share with up to 5 people.": [
  "आप अधिकतम 5 लोगों के साथ साझा कर सकते हैं।", "আপনি সর্বোচ্চ ৫ জনের সঙ্গে শেয়ার করতে পারেন।", "तुम्ही जास्तीत जास्त 5 लोकांसोबत शेअर करू शकता.",
  "మీరు గరిష్టంగా 5 మందితో పంచుకోవచ్చు.", "அதிகபட்சம் 5 பேருடன் பகிரலாம்.", "Puedes compartir con hasta 5 personas.", "Você pode compartilhar com até 5 pessoas.",
  "Anda bisa berbagi dengan maksimal 5 orang.", "يمكنك المشاركة مع 5 أشخاص كحد أقصى."],
 "That code is not valid or has expired.": [
  "वह कोड मान्य नहीं है या उसकी अवधि खत्म हो गई है।", "কোডটি বৈধ নয় বা মেয়াদ শেষ হয়ে গেছে।", "तो कोड वैध नाही किंवा त्याची मुदत संपली आहे.",
  "ఆ కోడ్ చెల్లదు లేదా గడువు ముగిసింది.", "அந்தக் குறியீடு செல்லாது அல்லது காலாவதியானது.", "Ese código no es válido o ha caducado.",
  "Esse código não é válido ou expirou.", "Kode itu tidak valid atau sudah kedaluwarsa.", "هذا الرمز غير صالح أو انتهت صلاحيته."],
 "This code is for your partner to enter.": [
  "यह कोड आपके पार्टनर को डालना है।", "এই কোডটি আপনার সঙ্গীর দেওয়ার জন্য।", "हा कोड तुमच्या जोडीदाराने टाकायचा आहे.", "ఈ కోడ్‌ను మీ భాగస్వామి నమోదు చేయాలి.",
  "இந்தக் குறியீட்டை உங்கள் துணை உள்ளிட வேண்டும்.", "Este código lo tiene que escribir tu pareja.", "Este código é para seu parceiro digitar.",
  "Kode ini untuk dimasukkan pasangan Anda.", "هذا الرمز ليدخله شريكك."],
 "You already see this person’s cycle.": [
  "आप पहले से इस व्यक्ति का चक्र देखते हैं।", "আপনি ইতিমধ্যে এই ব্যক্তির চক্র দেখছেন।", "तुम्ही आधीच या व्यक्तीचे चक्र पाहता.", "మీరు ఇప్పటికే ఈ వ్యక్తి సైకిల్ చూస్తున్నారు.",
  "இவரின் சுழற்சியை ஏற்கனவே பார்க்கிறீர்கள்.", "Ya ves el ciclo de esta persona.", "Você já vê o ciclo desta pessoa.", "Anda sudah melihat siklus orang ini.", "أنت ترى دورة هذا الشخص بالفعل."],
 "Cycle tracking is unavailable right now. Nothing was changed; retry in a moment.": [
  "चक्र ट्रैकिंग अभी उपलब्ध नहीं है। कुछ नहीं बदला; थोड़ी देर में फिर कोशिश करें।", "চক্র ট্র্যাকিং এখন পাওয়া যাচ্ছে না। কিছুই বদলায়নি; একটু পরে আবার চেষ্টা করুন।",
  "चक्र ट्रॅकिंग सध्या उपलब्ध नाही. काहीही बदलले नाही; थोड्या वेळाने पुन्हा प्रयत्न करा.", "సైకిల్ ట్రాకింగ్ ప్రస్తుతం అందుబాటులో లేదు. ఏమీ మారలేదు; కొద్దిసేపటి తర్వాత మళ్లీ ప్రయత్నించండి.",
  "சுழற்சி கண்காணிப்பு இப்போது கிடைக்கவில்லை. எதுவும் மாறவில்லை; சிறிது நேரம் கழித்து மீண்டும் முயலவும்.",
  "El seguimiento del ciclo no está disponible ahora. No se cambió nada; vuelve a intentarlo en un momento.",
  "O acompanhamento do ciclo está indisponível agora. Nada foi alterado; tente de novo em instantes.",
  "Pelacakan siklus sedang tidak tersedia. Tidak ada yang diubah; coba lagi sebentar lagi.", "تتبع الدورة غير متاح الآن. لم يتغير شيء؛ أعد المحاولة بعد قليل."],
}
