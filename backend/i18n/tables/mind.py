"""Server translations, Phase 22 calm mind (routers/mind.py, services/mind.py, services/mind_companion.py, the gateway).
Draft: native review needed (the crisis reply above all). Columns: hi, bn, mr, te, ta, es, pt, id, ar."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar']

T = {
 "Choose how you feel, from 1 to 5.": [
  "1 से 5 तक चुनें कि आप कैसा महसूस कर रहे हैं।", "১ থেকে ৫-এর মধ্যে বেছে নিন আপনি কেমন বোধ করছেন।", "1 ते 5 मधून तुम्हाला कसे वाटते ते निवडा.",
  "1 నుండి 5 వరకు మీరు ఎలా ఉన్నారో ఎంచుకోండి.", "1 முதல் 5 வரை நீங்கள் எப்படி உணர்கிறீர்கள் என்பதைத் தேர்ந்தெடுங்கள்.",
  "Elige cómo te sientes, del 1 al 5.", "Escolha como você se sente, de 1 a 5.", "Pilih perasaanmu, dari 1 sampai 5.", "اختر شعورك من 1 إلى 5."],
 "Your mood has been low for a while. That is worth talking about: with someone you trust, a doctor, or a helpline. You don’t have to wait until it gets worse.": [
  "कुछ समय से आपका मूड उदास है। इस बारे में बात करना ज़रूरी है: किसी भरोसेमंद व्यक्ति, डॉक्टर या हेल्पलाइन से। हालात बिगड़ने का इंतज़ार न करें।",
  "কিছুদিন ধরে আপনার মন খারাপ। এ নিয়ে কথা বলা দরকার: বিশ্বস্ত কারও সঙ্গে, ডাক্তারের সঙ্গে বা হেল্পলাইনে। আরও খারাপ হওয়া পর্যন্ত অপেক্ষা করবেন না।",
  "काही काळापासून तुमचा मूड उदास आहे. याबद्दल बोलणे महत्त्वाचे आहे: विश्वासू व्यक्तीशी, डॉक्टरांशी किंवा हेल्पलाइनवर. परिस्थिती बिघडेपर्यंत थांबू नका.",
  "కొంతకాలంగా మీ మూడ్ తక్కువగా ఉంది. దీని గురించి మాట్లాడటం మంచిది: మీరు నమ్మే వ్యక్తితో, డాక్టర్‌తో లేదా హెల్ప్‌లైన్‌తో. ఇంకా ఎక్కువయ్యే వరకు ఆగాల్సిన అవసరం లేదు.",
  "சில நாட்களாக உங்கள் மனநிலை தாழ்வாக உள்ளது. இதைப் பற்றிப் பேசுவது நல்லது: நம்பிக்கையான ஒருவரிடம், மருத்துவரிடம் அல்லது உதவி எண்ணில். மோசமாகும் வரை காத்திருக்க வேண்டாம்.",
  "Tu ánimo lleva un tiempo bajo. Vale la pena hablarlo: con alguien de confianza, un médico o una línea de ayuda. No tienes que esperar a que empeore.",
  "Seu humor está baixo há um tempo. Vale a pena conversar sobre isso: com alguém de confiança, um médico ou uma linha de apoio. Você não precisa esperar piorar.",
  "Suasana hatimu sudah lama sedang turun. Itu layak dibicarakan: dengan orang yang kamu percaya, dokter, atau layanan bantuan. Tidak perlu menunggu sampai lebih buruk.",
  "مزاجك منخفض منذ فترة. هذا أمر يستحق الحديث عنه: مع شخص تثق به أو طبيب أو خط مساعدة. لا داعي للانتظار حتى يسوء."],
 "That session is not in TrackCal.": [
  "यह सत्र TrackCal में नहीं है।", "এই সেশনটি TrackCal-এ নেই।", "हे सत्र TrackCal मध्ये नाही.", "ఈ సెషన్ TrackCalలో లేదు.", "இந்த அமர்வு TrackCal-இல் இல்லை.",
  "Esa sesión no está en TrackCal.", "Essa sessão não está no TrackCal.", "Sesi itu tidak ada di TrackCal.", "هذه الجلسة غير موجودة في TrackCal."],
 "Finish the day before first.": [
  "पहले पिछला दिन पूरा करें।", "আগে আগের দিনটি শেষ করুন।", "आधी आधीचा दिवस पूर्ण करा.", "ముందు అంతకుముందు రోజును పూర్తి చేయండి.", "முதலில் முந்தைய நாளை முடியுங்கள்.",
  "Termina primero el día anterior.", "Termine primeiro o dia anterior.", "Selesaikan hari sebelumnya dulu.", "أكمل اليوم السابق أولًا."],
 "Calm mind is unavailable right now. Nothing was changed; retry in a moment.": [
  "शांत मन अभी उपलब्ध नहीं है। कुछ नहीं बदला; थोड़ी देर में फिर कोशिश करें।", "শান্ত মন এখন পাওয়া যাচ্ছে না। কিছুই বদলায়নি; একটু পরে আবার চেষ্টা করুন।",
  "शांत मन सध्या उपलब्ध नाही. काहीही बदलले नाही; थोड्या वेळाने पुन्हा प्रयत्न करा.", "ప్రశాంత మనసు ఇప్పుడు అందుబాటులో లేదు. ఏదీ మారలేదు; కాసేపట్లో మళ్లీ ప్రయత్నించండి.",
  "அமைதியான மனம் இப்போது கிடைக்கவில்லை. எதுவும் மாற்றப்படவில்லை; சிறிது நேரத்தில் மீண்டும் முயலுங்கள்.",
  "Mente en calma no está disponible ahora. No se cambió nada; vuelve a intentarlo en un momento.", "Mente calma está indisponível agora. Nada foi alterado; tente de novo em instantes.",
  "Pikiran tenang sedang tidak tersedia. Tidak ada yang berubah; coba lagi sebentar lagi.", "العقل الهادئ غير متاح الآن. لم يتغير شيء؛ أعد المحاولة بعد قليل."],
 "The companion is unavailable right now. Try again shortly.": [
  "साथी अभी उपलब्ध नहीं है। थोड़ी देर में फिर कोशिश करें।", "সঙ্গী এখন পাওয়া যাচ্ছে না। একটু পরে আবার চেষ্টা করুন।", "सोबती सध्या उपलब्ध नाही. थोड्या वेळाने पुन्हा प्रयत्न करा.",
  "తోడు ఇప్పుడు అందుబాటులో లేదు. కాసేపట్లో మళ్లీ ప్రయత్నించండి.", "துணை இப்போது கிடைக்கவில்லை. சிறிது நேரத்தில் மீண்டும் முயலுங்கள்.",
  "El acompañante no está disponible ahora. Inténtalo de nuevo en breve.", "O companheiro está indisponível agora. Tente de novo em breve.",
  "Teman bicara sedang tidak tersedia. Coba lagi sebentar lagi.", "الرفيق غير متاح الآن. حاول مرة أخرى بعد قليل."],
 "I’m really glad you told me. What you’re feeling matters, and you deserve support right now from a person, not an app. Please call a helpline below or your local emergency number, or reach out to someone you trust. If you might act on these thoughts, call your emergency number now.": [
  "मुझे सच में खुशी है कि आपने बताया। आप जो महसूस कर रहे हैं वह मायने रखता है, और आपको अभी किसी इंसान का साथ चाहिए, ऐप का नहीं। कृपया नीचे दी गई हेल्पलाइन या अपने स्थानीय आपातकालीन नंबर पर कॉल करें, या किसी भरोसेमंद व्यक्ति से बात करें। अगर आप इन विचारों पर अमल कर सकते हैं, तो अभी आपातकालीन नंबर पर कॉल करें।",
  "আপনি বলেছেন বলে আমি সত্যিই খুশি। আপনার অনুভূতি গুরুত্বপূর্ণ, এবং এখন আপনার একজন মানুষের সহায়তা দরকার, অ্যাপের নয়। নিচের হেল্পলাইনে বা স্থানীয় জরুরি নম্বরে ফোন করুন, অথবা বিশ্বস্ত কারও সঙ্গে যোগাযোগ করুন। যদি এই চিন্তা অনুযায়ী কিছু করে ফেলতে পারেন, এখনই জরুরি নম্বরে ফোন করুন।",
  "तुम्ही सांगितलेत याचा मला खरंच आनंद आहे. तुम्हाला जे वाटते ते महत्त्वाचे आहे, आणि आत्ता तुम्हाला ॲपचा नाही तर माणसाचा आधार हवा आहे. कृपया खालील हेल्पलाइनवर किंवा स्थानिक आपत्कालीन नंबरवर कॉल करा, किंवा विश्वासू व्यक्तीशी संपर्क साधा. या विचारांवर तुम्ही कृती करू शकता असे वाटत असेल, तर आत्ताच आपत्कालीन नंबरवर कॉल करा.",
  "మీరు చెప్పినందుకు నిజంగా సంతోషం. మీరు అనుభవిస్తున్నది ముఖ్యమైనది, ఇప్పుడు మీకు యాప్ కాదు, ఒక మనిషి సహాయం కావాలి. దయచేసి కింద ఉన్న హెల్ప్‌లైన్‌కు లేదా మీ స్థానిక అత్యవసర నంబర్‌కు కాల్ చేయండి, లేదా మీరు నమ్మే వ్యక్తిని సంప్రదించండి. ఈ ఆలోచనలపై మీరు ఏదైనా చేసే అవకాశం ఉంటే, ఇప్పుడే అత్యవసర నంబర్‌కు కాల్ చేయండి.",
  "நீங்கள் சொன்னதற்கு உண்மையில் மகிழ்ச்சி. நீங்கள் உணர்வது முக்கியம், இப்போது உங்களுக்கு ஒரு செயலி அல்ல, ஒரு மனிதரின் ஆதரவு தேவை. கீழே உள்ள உதவி எண்ணையோ உங்கள் உள்ளூர் அவசர எண்ணையோ அழையுங்கள், அல்லது நம்பிக்கையான ஒருவரைத் தொடர்பு கொள்ளுங்கள். இந்த எண்ணங்களின்படி செயல்படக்கூடும் என்றால், இப்போதே அவசர எண்ணை அழையுங்கள்.",
  "Me alegra mucho que me lo hayas contado. Lo que sientes importa, y ahora mereces el apoyo de una persona, no de una app. Llama a una línea de ayuda de abajo o a tu número de emergencias, o busca a alguien de confianza. Si crees que podrías actuar según estos pensamientos, llama a emergencias ahora.",
  "Fico muito feliz que você tenha me contado. O que você sente importa, e agora você merece o apoio de uma pessoa, não de um app. Ligue para uma linha de apoio abaixo ou para o número de emergência local, ou procure alguém de confiança. Se você puder agir sobre esses pensamentos, ligue para a emergência agora.",
  "Aku sangat senang kamu mau cerita. Perasaanmu penting, dan saat ini kamu layak mendapat dukungan dari manusia, bukan aplikasi. Hubungi layanan bantuan di bawah atau nomor darurat setempat, atau hubungi orang yang kamu percaya. Jika kamu mungkin bertindak atas pikiran ini, hubungi nomor darurat sekarang.",
  "أنا سعيد حقًا لأنك أخبرتني. ما تشعر به مهم، وتستحق الآن دعم إنسان لا تطبيق. اتصل بأحد خطوط المساعدة أدناه أو برقم الطوارئ المحلي، أو تواصل مع شخص تثق به. إذا كنت قد تتصرف بناءً على هذه الأفكار، فاتصل برقم الطوارئ الآن."],
 "That sounds like it needs a doctor now. Please call your local emergency number (112 in India), or ask someone to take you to a doctor straight away. If it’s a panic attack, breathing slowly helps, but get checked if you’re not sure.": [
  "इसके लिए अभी डॉक्टर की ज़रूरत लगती है। कृपया अपने स्थानीय आपातकालीन नंबर (भारत में 112) पर कॉल करें, या किसी से कहें कि आपको तुरंत डॉक्टर के पास ले जाए। अगर यह पैनिक अटैक है तो धीरे साँस लेना मदद करता है, पर पक्का न हो तो जाँच करवाएँ।",
  "এর জন্য এখনই ডাক্তার দরকার বলে মনে হচ্ছে। স্থানীয় জরুরি নম্বরে (ভারতে ১১২) ফোন করুন, অথবা কাউকে বলুন এখনই আপনাকে ডাক্তারের কাছে নিয়ে যেতে। প্যানিক অ্যাটাক হলে ধীরে শ্বাস নেওয়া সাহায্য করে, তবে নিশ্চিত না হলে পরীক্ষা করান।",
  "यासाठी आत्ता डॉक्टरांची गरज आहे असे वाटते. कृपया स्थानिक आपत्कालीन नंबरवर (भारतात 112) कॉल करा, किंवा कोणाला तरी तुम्हाला लगेच डॉक्टरांकडे नेण्यास सांगा. पॅनिक अटॅक असेल तर हळू श्वास घेणे मदत करते, पण खात्री नसेल तर तपासणी करा.",
  "దీనికి ఇప్పుడే డాక్టర్ అవసరం అనిపిస్తోంది. దయచేసి మీ స్థానిక అత్యవసర నంబర్‌కు (భారతదేశంలో 112) కాల్ చేయండి, లేదా వెంటనే డాక్టర్ దగ్గరకు తీసుకెళ్లమని ఎవరినైనా అడగండి. పానిక్ అటాక్ అయితే నెమ్మదిగా శ్వాస తీసుకోవడం సహాయపడుతుంది, కానీ ఖచ్చితంగా తెలియకపోతే పరీక్ష చేయించుకోండి.",
  "இதற்கு இப்போதே மருத்துவர் தேவை எனத் தோன்றுகிறது. உங்கள் உள்ளூர் அவசர எண்ணை (இந்தியாவில் 112) அழையுங்கள், அல்லது உடனே மருத்துவரிடம் அழைத்துச் செல்ல யாரையாவது கேளுங்கள். பதற்றத் தாக்குதல் என்றால் மெதுவாக மூச்சு விடுவது உதவும், ஆனால் உறுதியாகத் தெரியாவிட்டால் பரிசோதியுங்கள்.",
  "Eso parece necesitar un médico ahora. Llama a tu número de emergencias local (112 en la India) o pide a alguien que te lleve al médico enseguida. Si es un ataque de pánico, respirar despacio ayuda, pero hazte revisar si no estás seguro.",
  "Isso parece precisar de um médico agora. Ligue para o número de emergência local (112 na Índia) ou peça a alguém para levar você ao médico imediatamente. Se for um ataque de pânico, respirar devagar ajuda, mas faça um exame se não tiver certeza.",
  "Sepertinya ini perlu dokter sekarang. Hubungi nomor darurat setempat (112 di India), atau minta seseorang mengantarmu ke dokter segera. Jika ini serangan panik, bernapas pelan membantu, tetapi periksakan diri jika kamu tidak yakin.",
  "يبدو أن هذا يحتاج إلى طبيب الآن. اتصل برقم الطوارئ المحلي (112 في الهند)، أو اطلب من أحد أن يأخذك إلى الطبيب فورًا. إن كانت نوبة هلع فالتنفس ببطء يساعد، لكن افحص نفسك إن لم تكن متأكدًا."],
 "The companion is for adults. If something is worrying you, talk to a parent, a teacher or another adult you trust; they would want to know. If you ever feel unsafe, call 112 or a helpline below.": [
  "साथी बड़ों के लिए है। अगर कोई बात आपको परेशान कर रही है, तो माता-पिता, शिक्षक या किसी भरोसेमंद बड़े से बात करें; वे जानना चाहेंगे। अगर कभी असुरक्षित महसूस हो, तो 112 या नीचे दी गई हेल्पलाइन पर कॉल करें।",
  "সঙ্গী প্রাপ্তবয়স্কদের জন্য। কিছু নিয়ে চিন্তা হলে বাবা-মা, শিক্ষক বা বিশ্বস্ত কোনো বড়র সঙ্গে কথা বলো; তাঁরা জানতে চাইবেন। কখনো অনিরাপদ মনে হলে ১১২ বা নিচের হেল্পলাইনে ফোন করো।",
  "सोबती मोठ्यांसाठी आहे. काही गोष्ट तुम्हाला सतावत असेल, तर आई-वडील, शिक्षक किंवा विश्वासू मोठ्या व्यक्तीशी बोला; त्यांना जाणून घ्यायला आवडेल. कधीही असुरक्षित वाटले तर 112 किंवा खालील हेल्पलाइनवर कॉल करा.",
  "తోడు పెద్దల కోసం. ఏదైనా మిమ్మల్ని బాధపెడుతుంటే, తల్లిదండ్రులు, టీచర్ లేదా మీరు నమ్మే పెద్దవారితో మాట్లాడండి; వారు తెలుసుకోవాలనుకుంటారు. ఎప్పుడైనా సురక్షితంగా లేదనిపిస్తే, 112 లేదా కింద ఉన్న హెల్ప్‌లైన్‌కు కాల్ చేయండి.",
  "துணை பெரியவர்களுக்கானது. ஏதாவது கவலை தந்தால், பெற்றோர், ஆசிரியர் அல்லது நம்பிக்கையான பெரியவரிடம் பேசுங்கள்; அவர்கள் தெரிந்துகொள்ள விரும்புவார்கள். எப்போதாவது பாதுகாப்பற்றதாக உணர்ந்தால், 112 அல்லது கீழே உள்ள உதவி எண்ணை அழையுங்கள்.",
  "El acompañante es para adultos. Si algo te preocupa, habla con tu madre, tu padre, un profesor u otro adulto de confianza; querrán saberlo. Si alguna vez no te sientes seguro, llama al 112 o a una línea de ayuda de abajo.",
  "O companheiro é para adultos. Se algo está preocupando você, fale com seus pais, um professor ou outro adulto de confiança; eles vão querer saber. Se algum dia não se sentir seguro, ligue para o 112 ou para uma linha de apoio abaixo.",
  "Teman bicara ini untuk orang dewasa. Jika ada yang membuatmu khawatir, bicaralah dengan orang tua, guru, atau orang dewasa lain yang kamu percaya; mereka ingin tahu. Jika kamu merasa tidak aman, hubungi 112 atau layanan bantuan di bawah.",
  "الرفيق مخصص للبالغين. إذا كان هناك ما يقلقك، فتحدث إلى أحد والديك أو معلم أو شخص بالغ تثق به؛ سيرغبون في معرفة ذلك. وإذا شعرت يومًا بعدم الأمان، فاتصل بـ 112 أو بخط مساعدة أدناه."],
 "I’m here with you. A few slow breaths can help right now. If this has been heavy for a while, talking with someone you trust or a doctor can really help.": [
  "मैं आपके साथ हूँ। अभी कुछ धीमी साँसें मदद कर सकती हैं। अगर यह कुछ समय से भारी लग रहा है, तो किसी भरोसेमंद व्यक्ति या डॉक्टर से बात करना सच में मदद करता है।",
  "আমি আপনার সঙ্গে আছি। এখন কয়েকটি ধীর শ্বাস সাহায্য করতে পারে। যদি কিছুদিন ধরে এটা ভারী লাগে, বিশ্বস্ত কারও বা ডাক্তারের সঙ্গে কথা বলা সত্যিই সাহায্য করে।",
  "मी तुमच्यासोबत आहे. आत्ता काही हळू श्वास मदत करू शकतात. हे काही काळापासून जड वाटत असेल, तर विश्वासू व्यक्तीशी किंवा डॉक्टरांशी बोलणे खरंच मदत करते.",
  "నేను మీతో ఉన్నాను. ఇప్పుడు కొన్ని నెమ్మదైన శ్వాసలు సహాయపడతాయి. ఇది కొంతకాలంగా భారంగా ఉంటే, మీరు నమ్మే వ్యక్తితో లేదా డాక్టర్‌తో మాట్లాడటం నిజంగా సహాయపడుతుంది.",
  "நான் உங்களுடன் இருக்கிறேன். இப்போது சில மெதுவான மூச்சுகள் உதவலாம். இது சில காலமாகக் கனமாக இருந்தால், நம்பிக்கையான ஒருவரிடமோ மருத்துவரிடமோ பேசுவது உண்மையில் உதவும்.",
  "Estoy aquí contigo. Unas respiraciones lentas pueden ayudar ahora. Si esto te pesa desde hace tiempo, hablar con alguien de confianza o con un médico puede ayudar de verdad.",
  "Estou aqui com você. Algumas respirações lentas podem ajudar agora. Se isso pesa há algum tempo, conversar com alguém de confiança ou com um médico pode ajudar de verdade.",
  "Aku di sini bersamamu. Beberapa napas pelan bisa membantu sekarang. Jika ini sudah terasa berat cukup lama, bicara dengan orang yang kamu percaya atau dokter benar-benar bisa membantu.",
  "أنا هنا معك. بضعة أنفاس بطيئة قد تساعد الآن. وإن كان هذا ثقيلًا عليك منذ فترة، فالحديث مع شخص تثق به أو مع طبيب يمكن أن يساعد حقًا."],
}
