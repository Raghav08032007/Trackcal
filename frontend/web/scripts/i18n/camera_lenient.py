"""Camera accuracy (1 Dec 2026): lenient counting tips (lib/pose/rep-counter.ts COUNTED_TIPS) and which-way-to-move framing guidance
(lib/pose/framing.ts, the setup guide coming back mid-set in camera-workout.tsx). Draft: native review needed.
Columns: hi, bn, mr, te, ta, es, pt, id, ar, kn, ml, gu, pa, ur, fr, de."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar', 'kn', 'ml', 'gu', 'pa', 'ur', 'fr', 'de']

T = {
 "Move a little to the side, towards the arrow.": [
  "तीर की ओर थोड़ा सा हटें।", "তীরের দিকে একটু সরে দাঁড়ান।", "बाणाच्या दिशेने थोडे सरका.", "బాణం వైపు కొంచెం జరగండి.", "அம்புக்குறி திசையில் சற்று நகருங்கள்.",
  "Muévete un poco hacia un lado, en la dirección de la flecha.", "Mova-se um pouco para o lado, na direção da seta.", "Geser sedikit ke samping, ke arah panah.", "تحرّك قليلًا إلى الجانب، باتجاه السهم.",
  "ಬಾಣದ ಕಡೆಗೆ ಸ್ವಲ್ಪ ಸರಿಯಿರಿ.", "അമ്പടയാളത്തിന്റെ ദിശയിലേക്ക് അല്പം നീങ്ങുക.", "તીરની દિશામાં થોડું ખસો.", "ਤੀਰ ਵੱਲ ਥੋੜ੍ਹਾ ਜਿਹਾ ਖਿਸਕੋ।", "تیر کی طرف تھوڑا سا ہٹیں۔",
  "Décalez-vous un peu sur le côté, dans le sens de la flèche.", "Geh ein Stück zur Seite, in Pfeilrichtung."],
 "Step back a little, or tilt the camera up.": [
  "थोड़ा पीछे हटें, या कैमरा थोड़ा ऊपर की ओर झुकाएँ।", "একটু পিছিয়ে যান, অথবা ক্যামেরা একটু ওপরের দিকে হেলান।", "थोडे मागे सरका, किंवा कॅमेरा थोडा वरच्या दिशेने वळवा.", "కొంచెం వెనక్కి జరగండి, లేదా కెమెరాను కొంచెం పైకి వంచండి.", "சற்றுப் பின்னால் நகருங்கள், அல்லது கேமராவைச் சற்று மேல்நோக்கிச் சாய்க்கவும்.",
  "Retrocede un poco o inclina la cámara hacia arriba.", "Dê um passo para trás ou incline a câmera para cima.", "Mundur sedikit, atau miringkan kamera ke atas.", "ارجع قليلًا إلى الخلف، أو أمِل الكاميرا إلى الأعلى.",
  "ಸ್ವಲ್ಪ ಹಿಂದೆ ಸರಿಯಿರಿ, ಅಥವಾ ಕ್ಯಾಮೆರಾವನ್ನು ಸ್ವಲ್ಪ ಮೇಲಕ್ಕೆ ಬಾಗಿಸಿ.", "അല്പം പിന്നോട്ട് മാറുക, അല്ലെങ്കിൽ ക്യാമറ അല്പം മുകളിലേക്ക് ചരിക്കുക.", "થોડા પાછળ ખસો, અથવા કૅમેરાને થોડો ઉપર તરફ નમાવો.", "ਥੋੜ੍ਹਾ ਪਿੱਛੇ ਹਟੋ, ਜਾਂ ਕੈਮਰਾ ਥੋੜ੍ਹਾ ਉੱਪਰ ਵੱਲ ਝੁਕਾਓ।", "تھوڑا پیچھے ہٹیں، یا کیمرا تھوڑا اوپر کی طرف جھکائیں۔",
  "Reculez un peu, ou inclinez la caméra vers le haut.", "Geh ein Stück zurück oder neige die Kamera etwas nach oben."],
 "Step back a little, or tilt the camera down.": [
  "थोड़ा पीछे हटें, या कैमरा थोड़ा नीचे की ओर झुकाएँ।", "একটু পিছিয়ে যান, অথবা ক্যামেরা একটু নিচের দিকে হেলান।", "थोडे मागे सरका, किंवा कॅमेरा थोडा खालच्या दिशेने वळवा.", "కొంచెం వెనక్కి జరగండి, లేదా కెమెరాను కొంచెం కిందికి వంచండి.", "சற்றுப் பின்னால் நகருங்கள், அல்லது கேமராவைச் சற்று கீழ்நோக்கிச் சாய்க்கவும்.",
  "Retrocede un poco o inclina la cámara hacia abajo.", "Dê um passo para trás ou incline a câmera para baixo.", "Mundur sedikit, atau miringkan kamera ke bawah.", "ارجع قليلًا إلى الخلف، أو أمِل الكاميرا إلى الأسفل.",
  "ಸ್ವಲ್ಪ ಹಿಂದೆ ಸರಿಯಿರಿ, ಅಥವಾ ಕ್ಯಾಮೆರಾವನ್ನು ಸ್ವಲ್ಪ ಕೆಳಕ್ಕೆ ಬಾಗಿಸಿ.", "അല്പം പിന്നോട്ട് മാറുക, അല്ലെങ്കിൽ ക്യാമറ അല്പം താഴേക്ക് ചരിക്കുക.", "થોડા પાછળ ખસો, અથવા કૅમેરાને થોડો નીચે તરફ નમાવો.", "ਥੋੜ੍ਹਾ ਪਿੱਛੇ ਹਟੋ, ਜਾਂ ਕੈਮਰਾ ਥੋੜ੍ਹਾ ਹੇਠਾਂ ਵੱਲ ਝੁਕਾਓ।", "تھوڑا پیچھے ہٹیں، یا کیمرا تھوڑا نیچے کی طرف جھکائیں۔",
  "Reculez un peu, ou inclinez la caméra vers le bas.", "Geh ein Stück zurück oder neige die Kamera etwas nach unten."],
 "Come back into the picture": [
  "फिर से तस्वीर में आ जाएँ", "আবার ছবির ভেতরে চলে আসুন", "पुन्हा चित्रात या", "మళ్లీ చిత్రంలోకి రండి", "மீண்டும் படத்துக்குள் வாருங்கள்",
  "Vuelve a la imagen", "Volte para a imagem", "Kembali ke dalam gambar", "عُد إلى داخل الصورة",
  "ಮತ್ತೆ ಚಿತ್ರದೊಳಗೆ ಬನ್ನಿ", "വീണ്ടും ചിത്രത്തിനുള്ളിലേക്ക് വരൂ", "ફરીથી ચિત્રમાં આવો", "ਮੁੜ ਤਸਵੀਰ ਵਿੱਚ ਆਓ", "دوبارہ تصویر میں آ جائیں",
  "Revenez dans l’image", "Komm zurück ins Bild"],
 "Counted. Next time go a little deeper if it feels comfortable.": [
  "गिना गया। अगर आरामदायक लगे तो अगली बार थोड़ा और नीचे जाएँ।", "গোনা হয়েছে। আরামদায়ক লাগলে পরের বার আরেকটু গভীরে যান।", "मोजले. आरामदायक वाटल्यास पुढच्या वेळी थोडे आणखी खाली जा.", "లెక్కించాం. సౌకర్యంగా ఉంటే తర్వాతసారి కొంచెం ఇంకా లోతుగా వెళ్లండి.", "எண்ணப்பட்டது. வசதியாக இருந்தால் அடுத்த முறை இன்னும் சற்று ஆழமாகச் செல்லுங்கள்.",
  "Contada. La próxima vez baja un poco más si te resulta cómodo.", "Contada. Da próxima vez, vá um pouco mais fundo se for confortável.", "Terhitung. Lain kali turun sedikit lebih dalam jika terasa nyaman.", "تم العدّ. في المرة القادمة انزل أعمق قليلًا إن كان ذلك مريحًا.",
  "ಎಣಿಸಲಾಗಿದೆ. ಆರಾಮವಾಗಿದ್ದರೆ ಮುಂದಿನ ಸಲ ಸ್ವಲ್ಪ ಹೆಚ್ಚು ಆಳಕ್ಕೆ ಹೋಗಿ.", "എണ്ണി. സുഖകരമാണെങ്കിൽ അടുത്ത തവണ അല്പം കൂടി ആഴത്തിൽ പോകൂ.", "ગણાયું. આરામદાયક લાગે તો આગલી વખતે થોડું વધુ નીચે જાઓ.", "ਗਿਣਿਆ ਗਿਆ। ਜੇ ਆਰਾਮਦਾਇਕ ਲੱਗੇ ਤਾਂ ਅਗਲੀ ਵਾਰ ਥੋੜ੍ਹਾ ਹੋਰ ਹੇਠਾਂ ਜਾਓ।", "گن لیا گیا۔ اگر آرام دہ لگے تو اگلی بار تھوڑا اور نیچے جائیں۔",
  "Comptée. La prochaine fois, descendez un peu plus si c’est confortable.", "Gezählt. Geh beim nächsten Mal etwas tiefer, wenn es sich gut anfühlt."],
 "Counted. Check your position at the bottom of the move.": [
  "गिना गया। मूवमेंट के सबसे निचले हिस्से में अपनी स्थिति जाँचें।", "গোনা হয়েছে। মুভমেন্টের একেবারে নিচে আপনার ভঙ্গি দেখে নিন।", "मोजले. हालचालीच्या सर्वात खालच्या टप्प्यावर तुमची स्थिती तपासा.", "లెక్కించాం. కదలిక అడుగున మీ భంగిమను సరిచూసుకోండి.", "எண்ணப்பட்டது. அசைவின் கீழ்நிலையில் உங்கள் நிலையைச் சரிபாருங்கள்.",
  "Contada. Revisa tu posición en la parte más baja del movimiento.", "Contada. Confira sua posição na parte mais baixa do movimento.", "Terhitung. Periksa posisimu di titik terendah gerakan.", "تم العدّ. راجع وضعيتك في أدنى نقطة من الحركة.",
  "ಎಣಿಸಲಾಗಿದೆ. ಚಲನೆಯ ಕೆಳಭಾಗದಲ್ಲಿ ನಿಮ್ಮ ಭಂಗಿಯನ್ನು ಪರಿಶೀಲಿಸಿ.", "എണ്ണി. ചലനത്തിന്റെ ഏറ്റവും താഴെ നിങ്ങളുടെ നില പരിശോധിക്കൂ.", "ગણાયું. હલનચલનના સૌથી નીચલા ભાગે તમારી સ્થિતિ તપાસો.", "ਗਿਣਿਆ ਗਿਆ। ਹਰਕਤ ਦੇ ਸਭ ਤੋਂ ਹੇਠਲੇ ਹਿੱਸੇ 'ਤੇ ਆਪਣੀ ਸਥਿਤੀ ਜਾਂਚੋ।", "گن لیا گیا۔ حرکت کے سب سے نچلے حصے پر اپنی پوزیشن جانچیں۔",
  "Comptée. Vérifiez votre position en bas du mouvement.", "Gezählt. Achte auf deine Haltung am tiefsten Punkt der Bewegung."],
 "Counted. Start each rep from the full starting position.": [
  "गिना गया। हर रेप पूरी शुरुआती स्थिति से शुरू करें।", "গোনা হয়েছে। প্রতিটি রেপ পুরো শুরুর ভঙ্গি থেকে শুরু করুন।", "मोजले. प्रत्येक रेप पूर्ण सुरुवातीच्या स्थितीतून सुरू करा.", "లెక్కించాం. ప్రతి రెప్‌ను పూర్తి ప్రారంభ స్థితి నుంచి మొదలుపెట్టండి.", "எண்ணப்பட்டது. ஒவ்வொரு ரெப்பையும் முழுத் தொடக்க நிலையிலிருந்து தொடங்குங்கள்.",
  "Contada. Empieza cada repetición desde la posición inicial completa.", "Contada. Comece cada repetição da posição inicial completa.", "Terhitung. Mulai setiap repetisi dari posisi awal yang penuh.", "تم العدّ. ابدأ كل تكرار من وضعية البداية الكاملة.",
  "ಎಣಿಸಲಾಗಿದೆ. ಪ್ರತಿ ರೆಪ್ ಅನ್ನು ಪೂರ್ಣ ಆರಂಭಿಕ ಸ್ಥಿತಿಯಿಂದ ಪ್ರಾರಂಭಿಸಿ.", "എണ്ണി. ഓരോ റെപ്പും പൂർണ്ണമായ തുടക്ക നിലയിൽ നിന്ന് ആരംഭിക്കൂ.", "ગણાયું. દરેક રેપ પૂરી શરૂઆતની સ્થિતિથી શરૂ કરો.", "ਗਿਣਿਆ ਗਿਆ। ਹਰ ਰੈਪ ਪੂਰੀ ਸ਼ੁਰੂਆਤੀ ਸਥਿਤੀ ਤੋਂ ਸ਼ੁਰੂ ਕਰੋ।", "گن لیا گیا۔ ہر ریپ پوری ابتدائی پوزیشن سے شروع کریں۔",
  "Comptée. Commencez chaque répétition depuis la position de départ complète.", "Gezählt. Beginne jede Wiederholung in der vollen Ausgangsposition."],
 "Counted. Keep your elbows steady and close to your body.": [
  "गिना गया। कोहनियाँ स्थिर और शरीर के पास रखें।", "গোনা হয়েছে। কনুই স্থির ও শরীরের কাছে রাখুন।", "मोजले. कोपर स्थिर आणि शरीराजवळ ठेवा.", "లెక్కించాం. మోచేతులను స్థిరంగా, శరీరానికి దగ్గరగా ఉంచండి.", "எண்ணப்பட்டது. முழங்கைகளை அசையாமல் உடலுக்கு அருகில் வையுங்கள்.",
  "Contada. Mantén los codos quietos y pegados al cuerpo.", "Contada. Mantenha os cotovelos firmes e junto ao corpo.", "Terhitung. Jaga siku tetap stabil dan dekat dengan tubuh.", "تم العدّ. أبقِ مرفقيك ثابتين وقريبين من جسمك.",
  "ಎಣಿಸಲಾಗಿದೆ. ಮೊಣಕೈಗಳನ್ನು ಸ್ಥಿರವಾಗಿ, ದೇಹಕ್ಕೆ ಹತ್ತಿರ ಇಡಿ.", "എണ്ണി. കൈമുട്ടുകൾ അനങ്ങാതെ ശരീരത്തോട് ചേർത്ത് വയ്ക്കൂ.", "ગણાયું. કોણી સ્થિર અને શરીરની નજીક રાખો.", "ਗਿਣਿਆ ਗਿਆ। ਕੂਹਣੀਆਂ ਟਿਕੀਆਂ ਅਤੇ ਸਰੀਰ ਦੇ ਨੇੜੇ ਰੱਖੋ।", "گن لیا گیا۔ کہنیاں مستحکم اور جسم کے قریب رکھیں۔",
  "Comptée. Gardez les coudes stables et près du corps.", "Gezählt. Halte die Ellbogen ruhig und nah am Körper."],
 "Counted. Keep your shoulders steady.": [
  "गिना गया। कंधे स्थिर रखें।", "গোনা হয়েছে। কাঁধ স্থির রাখুন।", "मोजले. खांदे स्थिर ठेवा.", "లెక్కించాం. భుజాలను స్థిరంగా ఉంచండి.", "எண்ணப்பட்டது. தோள்களை அசையாமல் வையுங்கள்.",
  "Contada. Mantén los hombros quietos.", "Contada. Mantenha os ombros firmes.", "Terhitung. Jaga bahu tetap stabil.", "تم العدّ. أبقِ كتفيك ثابتتين.",
  "ಎಣಿಸಲಾಗಿದೆ. ಭುಜಗಳನ್ನು ಸ್ಥಿರವಾಗಿ ಇಡಿ.", "എണ്ണി. തോളുകൾ അനങ്ങാതെ വയ്ക്കൂ.", "ગણાયું. ખભા સ્થિર રાખો.", "ਗਿਣਿਆ ਗਿਆ। ਮੋਢੇ ਟਿਕੇ ਰੱਖੋ।", "گن لیا گیا۔ کندھے مستحکم رکھیں۔",
  "Comptée. Gardez les épaules stables.", "Gezählt. Halte die Schultern ruhig."],
 "Counted. Keep your hips steady.": [
  "गिना गया। कूल्हे स्थिर रखें।", "গোনা হয়েছে। নিতম্ব স্থির রাখুন।", "मोजले. नितंब स्थिर ठेवा.", "లెక్కించాం. తుంటిని స్థిరంగా ఉంచండి.", "எண்ணப்பட்டது. இடுப்பை அசையாமல் வையுங்கள்.",
  "Contada. Mantén las caderas quietas.", "Contada. Mantenha os quadris firmes.", "Terhitung. Jaga pinggul tetap stabil.", "تم العدّ. أبقِ وركيك ثابتين.",
  "ಎಣಿಸಲಾಗಿದೆ. ಸೊಂಟವನ್ನು ಸ್ಥಿರವಾಗಿ ಇಡಿ.", "എണ്ണി. ഇടുപ്പ് അനങ്ങാതെ വയ്ക്കൂ.", "ગણાયું. થાપા સ્થિર રાખો.", "ਗਿਣਿਆ ਗਿਆ। ਕੁੱਲ੍ਹੇ ਟਿਕੇ ਰੱਖੋ।", "گن لیا گیا۔ کولہے مستحکم رکھیں۔",
  "Comptée. Gardez les hanches stables.", "Gezählt. Halte die Hüfte ruhig."],
 "Counted. Keep your knees steady.": [
  "गिना गया। घुटने स्थिर रखें।", "গোনা হয়েছে। হাঁটু স্থির রাখুন।", "मोजले. गुडघे स्थिर ठेवा.", "లెక్కించాం. మోకాళ్లను స్థిరంగా ఉంచండి.", "எண்ணப்பட்டது. முழங்கால்களை அசையாமல் வையுங்கள்.",
  "Contada. Mantén las rodillas quietas.", "Contada. Mantenha os joelhos firmes.", "Terhitung. Jaga lutut tetap stabil.", "تم العدّ. أبقِ ركبتيك ثابتتين.",
  "ಎಣಿಸಲಾಗಿದೆ. ಮೊಣಕಾಲುಗಳನ್ನು ಸ್ಥಿರವಾಗಿ ಇಡಿ.", "എണ്ണി. കാൽമുട്ടുകൾ അനങ്ങാതെ വയ്ക്കൂ.", "ગણાયું. ઘૂંટણ સ્થિર રાખો.", "ਗਿਣਿਆ ਗਿਆ। ਗੋਡੇ ਟਿਕੇ ਰੱਖੋ।", "گن لیا گیا۔ گھٹنے مستحکم رکھیں۔",
  "Comptée. Gardez les genoux stables.", "Gezählt. Halte die Knie ruhig."],
 "Counted. Keep your wrists steady.": [
  "गिना गया। कलाइयाँ स्थिर रखें।", "গোনা হয়েছে। কবজি স্থির রাখুন।", "मोजले. मनगटे स्थिर ठेवा.", "లెక్కించాం. మణికట్లను స్థిరంగా ఉంచండి.", "எண்ணப்பட்டது. மணிக்கட்டுகளை அசையாமல் வையுங்கள்.",
  "Contada. Mantén las muñecas firmes.", "Contada. Mantenha os punhos firmes.", "Terhitung. Jaga pergelangan tangan tetap stabil.", "تم العدّ. أبقِ معصميك ثابتين.",
  "ಎಣಿಸಲಾಗಿದೆ. ಮಣಿಕಟ್ಟುಗಳನ್ನು ಸ್ಥಿರವಾಗಿ ಇಡಿ.", "എണ്ണി. കൈത്തണ്ടകൾ അനങ്ങാതെ വയ്ക്കൂ.", "ગણાયું. કાંડા સ્થિર રાખો.", "ਗਿਣਿਆ ਗਿਆ। ਗੁੱਟ ਟਿਕੇ ਰੱਖੋ।", "گن لیا گیا۔ کلائیاں مستحکم رکھیں۔",
  "Comptée. Gardez les poignets stables.", "Gezählt. Halte die Handgelenke ruhig."],
 "Keep your wrists straight, in line with your forearms.": [
  "कलाइयाँ सीधी रखें, अपनी बाँहों की सीध में।", "কবজি সোজা রাখুন, হাতের সঙ্গে এক সারিতে।", "मनगटे सरळ ठेवा, हाताच्या रेषेत.", "మణికట్లను నిటారుగా, ముంజేతులకు సమాంతరంగా ఉంచండి.", "மணிக்கட்டுகளை நேராக, முன்கைகளின் வரிசையில் வையுங்கள்.",
  "Mantén las muñecas rectas, alineadas con los antebrazos.", "Mantenha os punhos retos, alinhados com os antebraços.", "Jaga pergelangan tangan tetap lurus, sejajar dengan lengan bawah.", "أبقِ معصميك مستقيمين، على خط واحد مع ساعديك.",
  "ಮಣಿಕಟ್ಟುಗಳನ್ನು ನೇರವಾಗಿ, ಮುಂದೋಳುಗಳ ಸಾಲಿನಲ್ಲಿ ಇಡಿ.", "കൈത്തണ്ടകൾ നേരെ, മുൻകൈകളുടെ നിരയിൽ വയ്ക്കൂ.", "કાંડા સીધા રાખો, આગળના હાથની સીધમાં.", "ਗੁੱਟ ਸਿੱਧੇ ਰੱਖੋ, ਆਪਣੀਆਂ ਬਾਹਾਂ ਦੀ ਸੇਧ ਵਿੱਚ।", "کلائیاں سیدھی رکھیں، اپنے بازوؤں کی سیدھ میں۔",
  "Gardez les poignets droits, dans l’alignement des avant-bras.", "Halte die Handgelenke gerade, in einer Linie mit den Unterarmen."],
 "Counted. Keep your feet planted.": [
  "गिना गया। पैर ज़मीन पर टिकाए रखें।", "গোনা হয়েছে। পা মাটিতে স্থির রাখুন।", "मोजले. पाय जमिनीवर घट्ट ठेवा.", "లెక్కించాం. పాదాలను నేలపై స్థిరంగా ఉంచండి.", "எண்ணப்பட்டது. பாதங்களைத் தரையில் உறுதியாக வையுங்கள்.",
  "Contada. Mantén los pies bien apoyados.", "Contada. Mantenha os pés firmes no chão.", "Terhitung. Jaga kaki tetap menapak.", "تم العدّ. أبقِ قدميك ثابتتين على الأرض.",
  "ಎಣಿಸಲಾಗಿದೆ. ಪಾದಗಳನ್ನು ನೆಲದ ಮೇಲೆ ದೃಢವಾಗಿ ಇಡಿ.", "എണ്ണി. പാദങ്ങൾ നിലത്ത് ഉറപ്പിച്ച് വയ്ക്കൂ.", "ગણાયું. પગ જમીન પર મજબૂત રાખો.", "ਗਿਣਿਆ ਗਿਆ। ਪੈਰ ਜ਼ਮੀਨ 'ਤੇ ਟਿਕਾਈ ਰੱਖੋ।", "گن لیا گیا۔ پاؤں زمین پر جمائے رکھیں۔",
  "Comptée. Gardez les pieds bien ancrés au sol.", "Gezählt. Lass die Füße fest am Boden."],
}
