"""Server translations, Phase 24 partners and work (routers/rewards.py, routers/work.py, the gateway).
Draft: native review needed. Columns: hi, bn, mr, te, ta, es, pt, id, ar."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar']

T = {
 "Rewards are not available yet.": [
  "रिवॉर्ड्स अभी उपलब्ध नहीं हैं।", "রিওয়ার্ড এখনও চালু হয়নি।", "रिवॉर्ड्स अजून उपलब्ध नाहीत.", "రివార్డ్‌లు ఇంకా అందుబాటులో లేవు.", "வெகுமதிகள் இன்னும் கிடைக்கவில்லை.",
  "Las recompensas aún no están disponibles.", "As recompensas ainda não estão disponíveis.", "Hadiah belum tersedia.", "المكافآت غير متاحة بعد."],
 "Rewards are unavailable right now. Nothing was changed; retry in a moment.": [
  "रिवॉर्ड्स अभी उपलब्ध नहीं हैं। कुछ नहीं बदला; थोड़ी देर में फिर कोशिश करें।", "রিওয়ার্ড এখন পাওয়া যাচ্ছে না। কিছুই বদলায়নি; একটু পরে আবার চেষ্টা করুন।",
  "रिवॉर्ड्स आत्ता उपलब्ध नाहीत. काहीही बदलले नाही; थोड्या वेळाने पुन्हा प्रयत्न करा.", "రివార్డ్‌లు ఇప్పుడు అందుబాటులో లేవు. ఏమీ మారలేదు; కాసేపట్లో మళ్లీ ప్రయత్నించండి.",
  "வெகுமதிகள் இப்போது கிடைக்கவில்லை. எதுவும் மாற்றப்படவில்லை; சிறிது நேரத்தில் மீண்டும் முயலுங்கள்.",
  "Las recompensas no están disponibles ahora. No se cambió nada; inténtalo de nuevo en un momento.", "As recompensas estão indisponíveis agora. Nada foi alterado; tente de novo daqui a pouco.",
  "Hadiah sedang tidak tersedia. Tidak ada yang berubah; coba lagi sebentar lagi.", "المكافآت غير متاحة الآن. لم يتغير شيء؛ حاول مرة أخرى بعد قليل."],
 "Turn on rewards first.": [
  "पहले रिवॉर्ड्स चालू करें।", "আগে রিওয়ার্ড চালু করুন।", "आधी रिवॉर्ड्स सुरू करा.", "ముందు రివార్డ్‌లను ఆన్ చేయండి.", "முதலில் வெகுமதிகளை இயக்குங்கள்.",
  "Activa primero las recompensas.", "Ative as recompensas primeiro.", "Aktifkan hadiah terlebih dahulu.", "فعّل المكافآت أولًا."],
 "That offer has ended.": [
  "यह ऑफ़र समाप्त हो गया है।", "এই অফারটি শেষ হয়ে গেছে।", "ही ऑफर संपली आहे.", "ఈ ఆఫర్ ముగిసింది.", "இந்தச் சலுகை முடிந்துவிட்டது.",
  "Esta oferta ha terminado.", "Esta oferta terminou.", "Penawaran ini sudah berakhir.", "انتهى هذا العرض."],
 "You already have a code for this offer. You can get another after 30 days.": [
  "इस ऑफ़र का कोड आपके पास पहले से है। 30 दिन बाद आप दूसरा ले सकते हैं।", "এই অফারের কোড আপনার কাছে আগেই আছে। ৩০ দিন পরে আরেকটি নিতে পারবেন।",
  "या ऑफरचा कोड तुमच्याकडे आधीच आहे. 30 दिवसांनंतर तुम्ही दुसरा घेऊ शकता.", "ఈ ఆఫర్ కోడ్ మీ దగ్గర ఇప్పటికే ఉంది. 30 రోజుల తర్వాత మరొకటి తీసుకోవచ్చు.",
  "இந்தச் சலுகைக்கான குறியீடு ஏற்கனவே உங்களிடம் உள்ளது. 30 நாட்களுக்குப் பிறகு இன்னொன்றைப் பெறலாம்.",
  "Ya tienes un código de esta oferta. Podrás conseguir otro dentro de 30 días.", "Você já tem um código desta oferta. Poderá pegar outro depois de 30 dias.",
  "Anda sudah punya kode untuk penawaran ini. Anda bisa mendapat yang lain setelah 30 hari.", "لديك بالفعل رمز لهذا العرض. يمكنك الحصول على آخر بعد 30 يومًا."],
 "You need more points for this reward.": [
  "इस रिवॉर्ड के लिए आपको और पॉइंट चाहिए।", "এই রিওয়ার্ডের জন্য আপনার আরও পয়েন্ট দরকার।", "या रिवॉर्डसाठी तुम्हाला आणखी पॉइंट्स हवेत.", "ఈ రివార్డ్‌కు మీకు ఇంకా పాయింట్లు కావాలి.",
  "இந்த வெகுமதிக்கு உங்களுக்கு இன்னும் புள்ளிகள் தேவை.", "Necesitas más puntos para esta recompensa.", "Você precisa de mais pontos para esta recompensa.",
  "Anda butuh lebih banyak poin untuk hadiah ini.", "تحتاج إلى نقاط أكثر لهذه المكافأة."],
 "All the codes for this reward have gone. Try again later.": [
  "इस रिवॉर्ड के सभी कोड ख़त्म हो गए हैं। बाद में फिर कोशिश करें।", "এই রিওয়ার্ডের সব কোড শেষ হয়ে গেছে। পরে আবার চেষ্টা করুন।",
  "या रिवॉर्डचे सर्व कोड संपले आहेत. नंतर पुन्हा प्रयत्न करा.", "ఈ రివార్డ్ కోడ్‌లన్నీ అయిపోయాయి. తర్వాత మళ్లీ ప్రయత్నించండి.",
  "இந்த வெகுமதிக்கான எல்லாக் குறியீடுகளும் தீர்ந்துவிட்டன. பின்னர் மீண்டும் முயலுங்கள்.",
  "Se han acabado los códigos de esta recompensa. Inténtalo más tarde.", "Os códigos desta recompensa acabaram. Tente mais tarde.",
  "Semua kode untuk hadiah ini sudah habis. Coba lagi nanti.", "نفدت كل رموز هذه المكافأة. حاول لاحقًا."],
 "Offer not found.": [
  "ऑफ़र नहीं मिला।", "অফার পাওয়া যায়নি।", "ऑफर सापडली नाही.", "ఆఫర్ కనబడలేదు.", "சலுகை கிடைக்கவில்லை.",
  "No se encontró la oferta.", "Oferta não encontrada.", "Penawaran tidak ditemukan.", "لم يُعثر على العرض."],
 "A reward needs a cost in points.": [
  "रिवॉर्ड के लिए पॉइंट में कीमत चाहिए।", "রিওয়ার্ডের জন্য পয়েন্টে দাম দিতে হবে।", "रिवॉर्डसाठी पॉइंट्समध्ये किंमत हवी.", "రివార్డ్‌కు పాయింట్లలో ధర ఉండాలి.",
  "வெகுமதிக்குப் புள்ளிகளில் விலை தேவை.", "Una recompensa necesita un coste en puntos.", "Uma recompensa precisa de um custo em pontos.",
  "Hadiah perlu harga dalam poin.", "تحتاج المكافأة إلى سعر بالنقاط."],
 "A partner link needs its https:// address.": [
  "पार्टनर लिंक के लिए उसका https:// पता चाहिए।", "পার্টনার লিঙ্কের জন্য তার https:// ঠিকানা দিতে হবে।", "पार्टनर लिंकसाठी त्याचा https:// पत्ता हवा.",
  "పార్ట్‌నర్ లింక్‌కు దాని https:// చిరునామా ఉండాలి.", "கூட்டாளர் இணைப்புக்கு அதன் https:// முகவரி தேவை.",
  "Un enlace de socio necesita su dirección https://.", "Um link de parceiro precisa do endereço https://.",
  "Tautan mitra perlu alamat https://-nya.", "يحتاج رابط الشريك إلى عنوان https:// الخاص به."],
 "Use a full https:// address.": [
  "पूरा https:// पता लिखें।", "পুরো https:// ঠিকানা দিন।", "पूर्ण https:// पत्ता द्या.", "పూర్తి https:// చిరునామా ఇవ్వండి.", "முழு https:// முகவரியைப் பயன்படுத்துங்கள்.",
  "Usa una dirección https:// completa.", "Use um endereço https:// completo.", "Gunakan alamat https:// lengkap.", "استخدم عنوان https:// كاملًا."],
 "Only public challenges can have a sponsor.": [
  "केवल सार्वजनिक चुनौतियों का स्पॉन्सर हो सकता है।", "শুধু পাবলিক চ্যালেঞ্জেরই স্পনসর থাকতে পারে।", "फक्त सार्वजनिक आव्हानांनाच स्पॉन्सर असू शकतो.",
  "పబ్లిక్ ఛాలెంజ్‌లకు మాత్రమే స్పాన్సర్ ఉండవచ్చు.", "பொது சவால்களுக்கு மட்டுமே ஸ்பான்சர் இருக்கலாம்.",
  "Solo los retos públicos pueden tener patrocinador.", "Só desafios públicos podem ter patrocinador.",
  "Hanya tantangan publik yang bisa punya sponsor.", "التحديات العامة فقط يمكن أن يكون لها راعٍ."],
 "TrackCal at work is not available yet.": [
  "TrackCal at work अभी उपलब्ध नहीं है।", "TrackCal at work এখনও চালু হয়নি।", "TrackCal at work अजून उपलब्ध नाही.", "TrackCal at work ఇంకా అందుబాటులో లేదు.",
  "TrackCal at work இன்னும் கிடைக்கவில்லை.", "TrackCal at work aún no está disponible.", "O TrackCal at work ainda não está disponível.",
  "TrackCal at work belum tersedia.", "TrackCal at work غير متاح بعد."],
 "TrackCal at work is unavailable right now. Nothing was changed; retry in a moment.": [
  "TrackCal at work अभी उपलब्ध नहीं है। कुछ नहीं बदला; थोड़ी देर में फिर कोशिश करें।", "TrackCal at work এখন পাওয়া যাচ্ছে না। কিছুই বদলায়নি; একটু পরে আবার চেষ্টা করুন।",
  "TrackCal at work आत्ता उपलब्ध नाही. काहीही बदलले नाही; थोड्या वेळाने पुन्हा प्रयत्न करा.", "TrackCal at work ఇప్పుడు అందుబాటులో లేదు. ఏమీ మారలేదు; కాసేపట్లో మళ్లీ ప్రయత్నించండి.",
  "TrackCal at work இப்போது கிடைக்கவில்லை. எதுவும் மாற்றப்படவில்லை; சிறிது நேரத்தில் மீண்டும் முயலுங்கள்.",
  "TrackCal at work no está disponible ahora. No se cambió nada; inténtalo de nuevo en un momento.", "O TrackCal at work está indisponível agora. Nada foi alterado; tente de novo daqui a pouco.",
  "TrackCal at work sedang tidak tersedia. Tidak ada yang berubah; coba lagi sebentar lagi.", "TrackCal at work غير متاح الآن. لم يتغير شيء؛ حاول مرة أخرى بعد قليل."],
 "TrackCal at work is for adults.": [
  "TrackCal at work वयस्कों के लिए है।", "TrackCal at work প্রাপ্তবয়স্কদের জন্য।", "TrackCal at work प्रौढांसाठी आहे.", "TrackCal at work పెద్దల కోసం.", "TrackCal at work பெரியவர்களுக்கானது.",
  "TrackCal at work es para adultos.", "O TrackCal at work é para adultos.", "TrackCal at work untuk orang dewasa.", "TrackCal at work مخصص للبالغين."],
 "You are already in a company on TrackCal. Leave it first.": [
  "आप TrackCal पर पहले से एक कंपनी में हैं। पहले उसे छोड़ें।", "আপনি TrackCal-এ আগেই একটি কোম্পানিতে আছেন। আগে সেটি ছাড়ুন।", "तुम्ही TrackCal वर आधीच एका कंपनीत आहात. आधी ती सोडा.",
  "మీరు TrackCal లో ఇప్పటికే ఒక కంపెనీలో ఉన్నారు. ముందు దాన్ని వదిలేయండి.", "நீங்கள் ஏற்கனவே TrackCal இல் ஒரு நிறுவனத்தில் உள்ளீர்கள். முதலில் அதிலிருந்து விலகுங்கள்.",
  "Ya estás en una empresa en TrackCal. Sal de ella primero.", "Você já está em uma empresa no TrackCal. Saia dela primeiro.",
  "Anda sudah berada di sebuah perusahaan di TrackCal. Keluar dulu dari sana.", "أنت بالفعل في شركة على TrackCal. غادرها أولًا."],
 "You are not in a company on TrackCal.": [
  "आप TrackCal पर किसी कंपनी में नहीं हैं।", "আপনি TrackCal-এ কোনো কোম্পানিতে নেই।", "तुम्ही TrackCal वर कोणत्याही कंपनीत नाही.", "మీరు TrackCal లో ఏ కంపెనీలోనూ లేరు.",
  "நீங்கள் TrackCal இல் எந்த நிறுவனத்திலும் இல்லை.", "No estás en ninguna empresa en TrackCal.", "Você não está em nenhuma empresa no TrackCal.",
  "Anda tidak berada di perusahaan mana pun di TrackCal.", "أنت لست في أي شركة على TrackCal."],
 "That code did not work. Check it with the person who sent it.": [
  "यह कोड काम नहीं किया। भेजने वाले से जाँच लें।", "কোডটি কাজ করেনি। যিনি পাঠিয়েছেন তাঁর সঙ্গে মিলিয়ে নিন।", "हा कोड चालला नाही. पाठवणाऱ्याकडून तपासून घ्या.",
  "ఈ కోడ్ పనిచేయలేదు. పంపిన వారితో సరిచూసుకోండి.", "இந்தக் குறியீடு வேலை செய்யவில்லை. அனுப்பியவரிடம் சரிபாருங்கள்.",
  "Ese código no funcionó. Compruébalo con quien te lo envió.", "Esse código não funcionou. Confira com quem enviou.",
  "Kode itu tidak berhasil. Periksa dengan orang yang mengirimnya.", "لم يعمل هذا الرمز. تحقق منه مع من أرسله."],
 "This company has used all its seats. Ask the person who runs it.": [
  "इस कंपनी की सभी सीटें भर गई हैं। इसे चलाने वाले से पूछें।", "এই কোম্পানির সব আসন ভরে গেছে। যিনি চালান তাঁকে জিজ্ঞেস করুন।", "या कंपनीच्या सर्व जागा भरल्या आहेत. ती चालवणाऱ्यांना विचारा.",
  "ఈ కంపెనీ సీట్లన్నీ నిండిపోయాయి. దాన్ని నడిపే వారిని అడగండి.", "இந்த நிறுவனத்தின் இடங்கள் அனைத்தும் நிரம்பிவிட்டன. அதை நடத்துபவரிடம் கேளுங்கள்.",
  "Esta empresa ha usado todas sus plazas. Pregunta a quien la gestiona.", "Esta empresa usou todas as vagas. Pergunte a quem a administra.",
  "Perusahaan ini sudah memakai semua kursinya. Tanyakan kepada pengelolanya.", "استخدمت هذه الشركة كل مقاعدها. اسأل من يديرها."],
 "Choose one of this company's teams.": [
  "इस कंपनी की कोई एक टीम चुनें।", "এই কোম্পানির একটি দল বেছে নিন।", "या कंपनीची एक टीम निवडा.", "ఈ కంపెనీలోని ఒక టీమ్‌ను ఎంచుకోండి.", "இந்த நிறுவனத்தின் அணிகளில் ஒன்றைத் தேர்ந்தெடுங்கள்.",
  "Elige uno de los equipos de esta empresa.", "Escolha uma das equipes desta empresa.", "Pilih salah satu tim perusahaan ini.", "اختر أحد فرق هذه الشركة."],
 "Make someone else an admin first, or close the company.": [
  "पहले किसी और को एडमिन बनाएँ, या कंपनी बंद करें।", "আগে অন্য কাউকে অ্যাডমিন করুন, অথবা কোম্পানি বন্ধ করুন।", "आधी दुसऱ्या कोणाला ॲडमिन करा, किंवा कंपनी बंद करा.",
  "ముందు వేరొకరిని అడ్మిన్‌గా చేయండి, లేదా కంపెనీని మూసివేయండి.", "முதலில் வேறொருவரை நிர்வாகியாக்குங்கள், அல்லது நிறுவனத்தை மூடுங்கள்.",
  "Haz administrador a otra persona primero, o cierra la empresa.", "Torne outra pessoa administradora primeiro, ou feche a empresa.",
  "Jadikan orang lain admin terlebih dahulu, atau tutup perusahaannya.", "اجعل شخصًا آخر مشرفًا أولًا، أو أغلق الشركة."],
 "Only the people who run this company on TrackCal can do this.": [
  "यह केवल वही लोग कर सकते हैं जो TrackCal पर यह कंपनी चलाते हैं।", "TrackCal-এ যাঁরা এই কোম্পানি চালান শুধু তাঁরাই এটি করতে পারেন।", "हे फक्त TrackCal वर ही कंपनी चालवणारेच करू शकतात.",
  "TrackCal లో ఈ కంపెనీని నడిపేవారు మాత్రమే దీన్ని చేయగలరు.", "TrackCal இல் இந்த நிறுவனத்தை நடத்துபவர்கள் மட்டுமே இதைச் செய்ய முடியும்.",
  "Solo quienes gestionan esta empresa en TrackCal pueden hacer esto.", "Só quem administra esta empresa no TrackCal pode fazer isso.",
  "Hanya pengelola perusahaan ini di TrackCal yang bisa melakukan ini.", "لا يستطيع ذلك إلا من يديرون هذه الشركة على TrackCal."],
 "A company can have up to 20 teams.": [
  "एक कंपनी में अधिकतम 20 टीमें हो सकती हैं।", "একটি কোম্পানিতে সর্বোচ্চ ২০টি দল থাকতে পারে।", "एका कंपनीत जास्तीत जास्त 20 टीम असू शकतात.", "ఒక కంపెనీలో గరిష్ఠంగా 20 టీమ్‌లు ఉండవచ్చు.",
  "ஒரு நிறுவனத்தில் அதிகபட்சம் 20 அணிகள் இருக்கலாம்.", "Una empresa puede tener hasta 20 equipos.", "Uma empresa pode ter até 20 equipes.",
  "Satu perusahaan bisa punya hingga 20 tim.", "يمكن أن يكون للشركة حتى 20 فريقًا."],
 "There is already a team with that name.": [
  "इस नाम की टीम पहले से है।", "এই নামে একটি দল আগেই আছে।", "या नावाची टीम आधीच आहे.", "ఈ పేరుతో ఇప్పటికే ఒక టీమ్ ఉంది.", "இந்தப் பெயரில் ஏற்கனவே ஒரு அணி உள்ளது.",
  "Ya hay un equipo con ese nombre.", "Já existe uma equipe com esse nome.", "Sudah ada tim dengan nama itu.", "يوجد فريق بهذا الاسم بالفعل."],
 "Team not found.": [
  "टीम नहीं मिली।", "দল পাওয়া যায়নি।", "टीम सापडली नाही.", "టీమ్ కనబడలేదు.", "அணி கிடைக்கவில்லை.", "No se encontró el equipo.", "Equipe não encontrada.", "Tim tidak ditemukan.", "لم يُعثر على الفريق."],
 "That person is not in this company.": [
  "यह व्यक्ति इस कंपनी में नहीं है।", "এই ব্যক্তি এই কোম্পানিতে নেই।", "ही व्यक्ती या कंपनीत नाही.", "ఈ వ్యక్తి ఈ కంపెనీలో లేరు.", "இந்த நபர் இந்த நிறுவனத்தில் இல்லை.",
  "Esa persona no está en esta empresa.", "Essa pessoa não está nesta empresa.", "Orang itu tidak berada di perusahaan ini.", "هذا الشخص ليس في هذه الشركة."],
 "A company needs at least one admin.": [
  "कंपनी में कम से कम एक एडमिन होना चाहिए।", "কোম্পানিতে অন্তত একজন অ্যাডমিন থাকতে হবে।", "कंपनीत किमान एक ॲडमिन हवा.", "కంపెనీకి కనీసం ఒక అడ్మిన్ ఉండాలి.", "நிறுவனத்துக்குக் குறைந்தது ஒரு நிர்வாகி தேவை.",
  "Una empresa necesita al menos un administrador.", "Uma empresa precisa de pelo menos um administrador.", "Perusahaan perlu setidaknya satu admin.", "تحتاج الشركة إلى مشرف واحد على الأقل."],
 "To leave, use \"Leave the company\".": [
  "छोड़ने के लिए \"कंपनी छोड़ें\" इस्तेमाल करें।", "ছাড়তে \"কোম্পানি ছাড়ুন\" ব্যবহার করুন।", "सोडण्यासाठी \"कंपनी सोडा\" वापरा.", "వదిలేయడానికి \"కంపెనీని వదిలేయండి\" ఉపయోగించండి.",
  "விலக, \"நிறுவனத்திலிருந்து விலகு\" என்பதைப் பயன்படுத்துங்கள்.", "Para salir, usa \"Salir de la empresa\".", "Para sair, use \"Sair da empresa\".",
  "Untuk keluar, gunakan \"Keluar dari perusahaan\".", "للمغادرة، استخدم \"مغادرة الشركة\"."],
 "A company can run up to 5 team challenges at a time.": [
  "एक कंपनी एक साथ अधिकतम 5 टीम चुनौतियाँ चला सकती है।", "একটি কোম্পানি একসঙ্গে সর্বোচ্চ ৫টি দলগত চ্যালেঞ্জ চালাতে পারে।", "एक कंपनी एका वेळी जास्तीत जास्त 5 टीम आव्हाने चालवू शकते.",
  "ఒక కంపెనీ ఒకేసారి గరిష్ఠంగా 5 టీమ్ ఛాలెంజ్‌లు నడపగలదు.", "ஒரு நிறுவனம் ஒரே நேரத்தில் அதிகபட்சம் 5 அணிச் சவால்களை நடத்தலாம்.",
  "Una empresa puede tener hasta 5 retos de equipo a la vez.", "Uma empresa pode ter até 5 desafios de equipe ao mesmo tempo.",
  "Satu perusahaan bisa menjalankan hingga 5 tantangan tim sekaligus.", "يمكن للشركة إدارة حتى 5 تحديات فرق في الوقت نفسه."],
 "Team challenges start within the last week or the next 90 days.": [
  "टीम चुनौतियाँ पिछले एक हफ़्ते में या अगले 90 दिनों में शुरू होती हैं।", "দলগত চ্যালেঞ্জ গত এক সপ্তাহে বা আগামী ৯০ দিনের মধ্যে শুরু হয়।", "टीम आव्हाने मागील आठवड्यात किंवा पुढील 90 दिवसांत सुरू होतात.",
  "టీమ్ ఛాలెంజ్‌లు గత వారంలో లేదా రాబోయే 90 రోజుల్లో మొదలవుతాయి.", "அணிச் சவால்கள் கடந்த ஒரு வாரத்திலோ அடுத்த 90 நாட்களிலோ தொடங்கும்.",
  "Los retos de equipo empiezan en la última semana o en los próximos 90 días.", "Desafios de equipe começam na última semana ou nos próximos 90 dias.",
  "Tantangan tim dimulai dalam seminggu terakhir atau 90 hari ke depan.", "تبدأ تحديات الفرق خلال الأسبوع الماضي أو الأيام التسعين القادمة."],
 "Team challenges last 3 to 60 days.": [
  "टीम चुनौतियाँ 3 से 60 दिन चलती हैं।", "দলগত চ্যালেঞ্জ ৩ থেকে ৬০ দিন চলে।", "टीम आव्हाने 3 ते 60 दिवस चालतात.", "టీమ్ ఛాలెంజ్‌లు 3 నుంచి 60 రోజులు ఉంటాయి.", "அணிச் சவால்கள் 3 முதல் 60 நாட்கள் நடக்கும்.",
  "Los retos de equipo duran de 3 a 60 días.", "Desafios de equipe duram de 3 a 60 dias.", "Tantangan tim berlangsung 3 hingga 60 hari.", "تستمر تحديات الفرق من 3 إلى 60 يومًا."],
 "Add at least one team.": [
  "कम से कम एक टीम जोड़ें।", "অন্তত একটি দল যোগ করুন।", "किमान एक टीम जोडा.", "కనీసం ఒక టీమ్ జోడించండి.", "குறைந்தது ஒரு அணியைச் சேருங்கள்.",
  "Añade al menos un equipo.", "Adicione pelo menos uma equipe.", "Tambahkan setidaknya satu tim.", "أضف فريقًا واحدًا على الأقل."],
 "Give the team a name.": [
  "टीम को एक नाम दें।", "দলের একটি নাম দিন।", "टीमला एक नाव द्या.", "టీమ్‌కు ఒక పేరు పెట్టండి.", "அணிக்கு ஒரு பெயர் கொடுங்கள்.",
  "Ponle un nombre al equipo.", "Dê um nome à equipe.", "Beri nama tim.", "أعطِ الفريق اسمًا."],
}
