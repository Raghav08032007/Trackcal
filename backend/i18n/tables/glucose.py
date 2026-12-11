"""Server translations, Phase 19 glucose and meals (routers/glucose.py, services/cgm_import.py, the gateway).
Draft: native review needed. Columns: hi, bn, mr, te, ta, es, pt, id, ar."""

LANGS = ['hi', 'bn', 'mr', 'te', 'ta', 'es', 'pt', 'id', 'ar']

T = {
 "Glucose is unavailable right now. Nothing was changed; retry in a moment.": [
  "ग्लूकोज़ अभी उपलब्ध नहीं है। कुछ नहीं बदला; थोड़ी देर में फिर कोशिश करें।",
  "গ্লুকোজ এখন পাওয়া যাচ্ছে না। কিছুই বদলায়নি; একটু পরে আবার চেষ্টা করুন।",
  "ग्लुकोज सध्या उपलब्ध नाही. काहीही बदलले नाही; थोड्या वेळाने पुन्हा प्रयत्न करा.",
  "గ్లూకోజ్ ప్రస్తుతం అందుబాటులో లేదు. ఏమీ మారలేదు; కొద్దిసేపటి తర్వాత మళ్లీ ప్రయత్నించండి.",
  "குளுக்கோஸ் இப்போது கிடைக்கவில்லை. எதுவும் மாறவில்லை; சிறிது நேரம் கழித்து மீண்டும் முயலவும்.",
  "La glucosa no está disponible ahora. No se cambió nada; inténtalo de nuevo en un momento.",
  "A glicose não está disponível agora. Nada foi alterado; tente novamente em instantes.",
  "Glukosa sedang tidak tersedia. Tidak ada yang diubah; coba lagi sebentar lagi.",
  "الجلوكوز غير متاح الآن. لم يتغير شيء؛ أعد المحاولة بعد قليل."],
 "Upload a file under 5 MB.": [
  "5 MB से छोटी फ़ाइल अपलोड करें।", "৫ MB-এর কম আকারের ফাইল আপলোড করুন।", "5 MB पेक्षा लहान फाइल अपलोड करा.",
  "5 MB కంటే చిన్న ఫైల్‌ను అప్‌లోడ్ చేయండి.", "5 MB-க்குக் குறைவான கோப்பைப் பதிவேற்றவும்.", "Sube un archivo de menos de 5 MB.",
  "Envie um arquivo com menos de 5 MB.", "Unggah file di bawah 5 MB.", "ارفع ملفًا أصغر من 5 ميغابايت."],
 "Use a time from the past year, not in the future.": [
  "पिछले एक साल के भीतर का समय डालें, भविष्य का नहीं।", "গত এক বছরের মধ্যের সময় দিন, ভবিষ্যতের নয়।", "मागील एका वर्षातील वेळ द्या, भविष्यातील नाही.",
  "గత ఏడాదిలోని సమయం ఇవ్వండి, భవిష్యత్తుది కాదు.", "கடந்த ஒரு ஆண்டுக்குள் உள்ள நேரத்தைத் தரவும், எதிர்கால நேரம் வேண்டாம்.",
  "Usa una hora del último año, no del futuro.", "Use um horário do último ano, não do futuro.", "Gunakan waktu dalam setahun terakhir, bukan di masa depan.",
  "استخدم وقتًا من العام الماضي، لا من المستقبل."],
 "The readings in this file are all more than a year old or in the future.": [
  "इस फ़ाइल की सभी रीडिंग एक साल से पुरानी हैं या भविष्य की हैं।", "এই ফাইলের সব রিডিং এক বছরের বেশি পুরোনো বা ভবিষ্যতের।",
  "या फाइलमधील सर्व रीडिंग एका वर्षापेक्षा जुन्या किंवा भविष्यातील आहेत.", "ఈ ఫైల్‌లోని రీడింగ్‌లన్నీ ఏడాది కంటే పాతవి లేదా భవిష్యత్తువి.",
  "இந்தக் கோப்பில் உள்ள அளவீடுகள் அனைத்தும் ஓராண்டுக்கு மேல் பழையவை அல்லது எதிர்காலத்தவை.",
  "Todas las lecturas de este archivo tienen más de un año o son del futuro.", "Todas as leituras deste arquivo têm mais de um ano ou são do futuro.",
  "Semua pembacaan di file ini berumur lebih dari setahun atau berada di masa depan.", "كل القراءات في هذا الملف أقدم من عام أو في المستقبل."],
 "Meal not found.": [
  "भोजन नहीं मिला।", "খাবারটি পাওয়া যায়নি।", "जेवण सापडले नाही.", "భోజనం కనబడలేదు.", "உணவு கிடைக்கவில்லை.", "No se encontró la comida.",
  "Refeição não encontrada.", "Makanan tidak ditemukan.", "لم يتم العثور على الوجبة."],
 "That time has not come yet.": [
  "वह समय अभी आया नहीं है।", "সেই সময় এখনও আসেনি।", "ती वेळ अजून आलेली नाही.", "ఆ సమయం ఇంకా రాలేదు.", "அந்த நேரம் இன்னும் வரவில்லை.",
  "Esa hora todavía no ha llegado.", "Esse horário ainda não chegou.", "Waktu itu belum tiba.", "ذلك الوقت لم يحن بعد."],
 "Enter the reading in mg/dL or in mmol/L.": [
  "रीडिंग mg/dL या mmol/L में डालें।", "রিডিং mg/dL বা mmol/L-এ দিন।", "रीडिंग mg/dL किंवा mmol/L मध्ये द्या.", "రీడింగ్‌ను mg/dL లేదా mmol/L లో ఇవ్వండి.",
  "அளவீட்டை mg/dL அல்லது mmol/L இல் உள்ளிடவும்.", "Introduce la lectura en mg/dL o en mmol/L.", "Digite a leitura em mg/dL ou em mmol/L.",
  "Masukkan pembacaan dalam mg/dL atau mmol/L.", "أدخل القراءة بوحدة mg/dL أو mmol/L."],
 "No time and glucose columns found. Export the CSV from LibreView or Dexcom Clarity and try again.": [
  "समय और ग्लूकोज़ के कॉलम नहीं मिले। LibreView या Dexcom Clarity से CSV निकालकर फिर कोशिश करें।",
  "সময় ও গ্লুকোজের কলাম পাওয়া যায়নি। LibreView বা Dexcom Clarity থেকে CSV এক্সপোর্ট করে আবার চেষ্টা করুন।",
  "वेळ आणि ग्लुकोजचे कॉलम सापडले नाहीत. LibreView किंवा Dexcom Clarity मधून CSV एक्सपोर्ट करून पुन्हा प्रयत्न करा.",
  "సమయం, గ్లూకోజ్ కాలమ్‌లు కనబడలేదు. LibreView లేదా Dexcom Clarity నుండి CSV ఎగుమతి చేసి మళ్లీ ప్రయత్నించండి.",
  "நேரம், குளுக்கோஸ் நெடுவரிசைகள் கிடைக்கவில்லை. LibreView அல்லது Dexcom Clarity-இலிருந்து CSV ஏற்றுமதி செய்து மீண்டும் முயலவும்.",
  "No se encontraron columnas de hora y glucosa. Exporta el CSV desde LibreView o Dexcom Clarity e inténtalo de nuevo.",
  "Não foram encontradas colunas de horário e glicose. Exporte o CSV do LibreView ou do Dexcom Clarity e tente novamente.",
  "Kolom waktu dan glukosa tidak ditemukan. Ekspor CSV dari LibreView atau Dexcom Clarity lalu coba lagi.",
  "لم يتم العثور على عمودي الوقت والجلوكوز. صدّر ملف CSV من LibreView أو Dexcom Clarity وحاول مرة أخرى."],
 "The file is empty.": [
  "फ़ाइल खाली है।", "ফাইলটি খালি।", "फाइल रिकामी आहे.", "ఫైల్ ఖాళీగా ఉంది.", "கோப்பு காலியாக உள்ளது.", "El archivo está vacío.", "O arquivo está vazio.",
  "File kosong.", "الملف فارغ."],
 "No glucose readings found in the file.": [
  "फ़ाइल में कोई ग्लूकोज़ रीडिंग नहीं मिली।", "ফাইলে কোনো গ্লুকোজ রিডিং পাওয়া যায়নি।", "फाइलमध्ये ग्लुकोजचे कोणतेही रीडिंग सापडले नाही.",
  "ఫైల్‌లో గ్లూకోజ్ రీడింగ్‌లు ఏవీ కనబడలేదు.", "கோப்பில் குளுக்கோஸ் அளவீடுகள் எதுவும் இல்லை.", "No se encontraron lecturas de glucosa en el archivo.",
  "Nenhuma leitura de glicose encontrada no arquivo.", "Tidak ada pembacaan glukosa di file.", "لم يتم العثور على قراءات جلوكوز في الملف."],
 "The times in the file could not be read.": [
  "फ़ाइल के समय पढ़े नहीं जा सके।", "ফাইলের সময়গুলো পড়া যায়নি।", "फाइलमधील वेळा वाचता आल्या नाहीत.", "ఫైల్‌లోని సమయాలను చదవలేకపోయాం.",
  "கோப்பில் உள்ள நேரங்களைப் படிக்க முடியவில்லை.", "No se pudieron leer las horas del archivo.", "Não foi possível ler os horários do arquivo.",
  "Waktu di file tidak dapat dibaca.", "تعذرت قراءة الأوقات في الملف."],
}
