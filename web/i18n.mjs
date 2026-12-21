export const TEXT = {
  "TR": {
    "benchmark": "Test",
    "title": "Türkçe Yapay Zekâ Karşılaştırmaları",
    "intro": "Yapay zekâ modellerini Türkçe görevlerde değerlendiren özel testler.",
    "stats": "{models} model · {questions} soru · {courses} ders",
    "overall": "Genel karşılaştırma",
    "course_accuracy": "Ders bazında doğruluk",
    "models": "Modeller",
    "models_help": "Tüm modelleri dahil etmek için boş bırakın.",
    "courses": "Dersler",
    "courses_help": "Tüm dersleri dahil etmek için boş bırakın.",
    "minimum": "En düşük doğruluk (%)",
    "sort": "Sıralama ölçütü",
    "sort_courses": "Dersleri sırala",
    "sort_courses_help": "Dersleri bir modelin doğruluğuna göre sıralamak için modeli seçin.",
    "order": "Sıralama yönü",
    "descending": "Azalan",
    "ascending": "Artan",
    "results": "Test sonuçları",
    "reset": "Filtreleri sıfırla",
    "download": "Filtrelenmiş CSV'yi indir",
    "rows": "{count} satır",
    "empty": "Bu filtrelerle eşleşen sonuç yok. Filtreleri değiştirin veya sıfırlayın.",
    "all_models": "Tüm modeller",
    "all_courses": "Tüm dersler",
    "selected": "{count} seçili",
    "search": "Ara…",
    "loading": "Sonuçlar yükleniyor…",
    "error": "Sonuçlar yüklenemedi. Lütfen tekrar deneyin.",
    "retry": "Tekrar dene",
    "filters": "Filtreler",
    "tables": "Sonuç tabloları",
    "stats_subject": "{models} sonuç · {questions} soru · {courses} konu",
    "course_accuracy_subject": "Konu bazında doğruluk",
    "courses_subject": "Konular",
    "courses_help_subject": "Tüm konuları dahil etmek için boş bırakın.",
    "all_courses_subject": "Tüm konular",
    "sort_courses_subject": "Konuları sırala",
    "sort_courses_help_subject": "Konuları bir modelin doğruluğuna göre sıralamak için modeli seçin.",
    "stats_category": "{models} sonuç · {questions} soru · {courses} kategori",
    "course_accuracy_category": "Kategori bazında doğruluk",
    "courses_category": "Kategoriler",
    "courses_help_category": "Tüm kategorileri dahil etmek için boş bırakın.",
    "all_courses_category": "Tüm kategoriler",
    "sort_courses_category": "Kategorileri sırala",
    "sort_courses_help_category": "Kategorileri bir modelin doğruluğuna göre sıralamak için modeli seçin.",
    "stats_domain": "{models} model · {questions} soru · {courses} bilim alanı",
    "course_accuracy_domain": "Bilim alanına göre doğruluk",
    "courses_domain": "Bilim alanları",
    "courses_help_domain": "Tüm bilim alanlarını dahil etmek için boş bırakın.",
    "all_courses_domain": "Tüm bilim alanları",
    "sort_courses_domain": "Bilim alanlarını sırala"
  },
  "EN": {
    "benchmark": "Benchmark",
    "title": "Turkish AI Benchmarks",
    "intro": "A collection of custom benchmarks evaluating AI models on Turkish-language tasks.",
    "stats": "{models} models · {questions} questions · {courses} courses",
    "overall": "Overall comparison",
    "course_accuracy": "Course accuracy",
    "models": "Models",
    "models_help": "Leave empty to include all models.",
    "courses": "Courses",
    "courses_help": "Leave empty to include all courses.",
    "minimum": "Minimum accuracy (%)",
    "sort": "Sort by",
    "sort_courses": "Sort courses by",
    "sort_courses_help": "Choose a model to sort courses by its accuracy.",
    "order": "Order",
    "descending": "Descending",
    "ascending": "Ascending",
    "results": "Benchmark results",
    "reset": "Reset filters",
    "download": "Download filtered CSV",
    "rows": "{count} rows",
    "empty": "No results match these filters. Adjust or reset the filters.",
    "all_models": "All models",
    "all_courses": "All courses",
    "selected": "{count} selected",
    "search": "Search…",
    "loading": "Loading results…",
    "error": "The results could not be loaded. Please try again.",
    "retry": "Try again",
    "filters": "Filters",
    "tables": "Result tables",
    "stats_subject": "{models} runs · {questions} questions · {courses} subjects",
    "course_accuracy_subject": "Subject accuracy",
    "courses_subject": "Subjects",
    "courses_help_subject": "Leave empty to include all subjects.",
    "all_courses_subject": "All subjects",
    "sort_courses_subject": "Sort subjects by",
    "sort_courses_help_subject": "Choose a model to sort subjects by its accuracy.",
    "stats_category": "{models} runs · {questions} questions · {courses} categories",
    "course_accuracy_category": "Category accuracy",
    "courses_category": "Categories",
    "courses_help_category": "Leave empty to include all categories.",
    "all_courses_category": "All categories",
    "sort_courses_category": "Sort categories by",
    "sort_courses_help_category": "Choose a model to sort categories by its accuracy.",
    "stats_domain": "{models} models · {questions} questions · {courses} domains",
    "course_accuracy_domain": "Accuracy by domain",
    "courses_domain": "Domains",
    "courses_help_domain": "Leave empty to include all domains.",
    "all_courses_domain": "All domains",
    "sort_courses_domain": "Sort domains by"
  }
};

export const HEADERS_TR = {
  "Experiment": "Deney",
  "Language": "Dil",
  "Model": "Model",
  "Quantization": "Nicemleme",
  "Course": "Ders",
  "Questions": "Soru sayısı",
  "Correct": "Doğru",
  "Incorrect": "Yanlış",
  "Invalid / missing": "Geçersiz / eksik",
  "Accuracy": "Doğruluk",
  "Valid-answer rate": "Geçerli yanıt oranı",
  "Accuracy among valid predictions": "Geçerli yanıtlarda doğruluk",
  "Cut-off rate": "Kesilme oranı",
  "Calibration error": "Kalibrasyon hatası"
};

export const COURSE_LABELS = {
  "BİYOLOJİ": [
    "Biyoloji",
    "Biology"
  ],
  "COĞRAFYA": [
    "Coğrafya",
    "Geography"
  ],
  "EDEBİYAT": [
    "Edebiyat",
    "Literature"
  ],
  "FELSEFE_DİN": [
    "Felsefe ve Din",
    "Philosophy and Religion"
  ],
  "FEN": [
    "Fen",
    "Science"
  ],
  "FİZİK": [
    "Fizik",
    "Physics"
  ],
  "GEOMETRİ": [
    "Geometri",
    "Geometry"
  ],
  "KİMYA": [
    "Kimya",
    "Chemistry"
  ],
  "MATEMATİK": [
    "Matematik",
    "Mathematics"
  ],
  "SOSYAL_BİLİMLER": [
    "Sosyal Bilimler",
    "Social Sciences"
  ],
  "TARİH": [
    "Tarih",
    "History"
  ],
  "TÜRKÇE": [
    "Türkçe",
    "Turkish"
  ],
  "abstract_algebra": ["Soyut cebir", "Abstract algebra"],
  "anatomy": ["Anatomi", "Anatomy"],
  "astronomy": ["Astronomi", "Astronomy"],
  "business_ethics": ["İş etiği", "Business ethics"],
  "clinical_knowledge": ["Klinik bilgi", "Clinical knowledge"],
  "college_biology": ["Üniversite biyolojisi", "College biology"],
  "college_chemistry": ["Üniversite kimyası", "College chemistry"],
  "college_computer_science": ["Üniversite bilgisayar bilimi", "College computer science"],
  "college_mathematics": ["Üniversite matematiği", "College mathematics"],
  "college_medicine": ["Üniversite tıbbı", "College medicine"],
  "college_physics": ["Üniversite fiziği", "College physics"],
  "computer_security": ["Bilgisayar güvenliği", "Computer security"],
  "conceptual_physics": ["Kavramsal fizik", "Conceptual physics"],
  "econometrics": ["Ekonometri", "Econometrics"],
  "electrical_engineering": ["Elektrik mühendisliği", "Electrical engineering"],
  "elementary_mathematics": ["Temel matematik", "Elementary mathematics"],
  "formal_logic": ["Biçimsel mantık", "Formal logic"],
  "global_facts": ["Küresel olgular", "Global facts"],
  "high_school_biology": ["Lise biyolojisi", "High school biology"],
  "high_school_chemistry": ["Lise kimyası", "High school chemistry"],
  "high_school_computer_science": ["Lise bilgisayar bilimi", "High school computer science"],
  "high_school_european_history": ["Lise Avrupa tarihi", "High school european history"],
  "high_school_geography": ["Lise coğrafyası", "High school geography"],
  "high_school_government_and_politics": ["Lise devlet yönetimi ve siyaset", "High school government and politics"],
  "high_school_macroeconomics": ["Lise makroekonomisi", "High school macroeconomics"],
  "high_school_mathematics": ["Lise matematiği", "High school mathematics"],
  "high_school_microeconomics": ["Lise mikroekonomisi", "High school microeconomics"],
  "high_school_physics": ["Lise fiziği", "High school physics"],
  "high_school_psychology": ["Lise psikolojisi", "High school psychology"],
  "high_school_statistics": ["Lise istatistiği", "High school statistics"],
  "high_school_us_history": ["Lise ABD tarihi", "High school us history"],
  "high_school_world_history": ["Lise dünya tarihi", "High school world history"],
  "human_aging": ["İnsan yaşlanması", "Human aging"],
  "human_sexuality": ["İnsan cinselliği", "Human sexuality"],
  "international_law": ["Uluslararası hukuk", "International law"],
  "jurisprudence": ["Hukuk felsefesi", "Jurisprudence"],
  "logical_fallacies": ["Mantık hataları", "Logical fallacies"],
  "machine_learning": ["Makine öğrenmesi", "Machine learning"],
  "management": ["Yönetim", "Management"],
  "marketing": ["Pazarlama", "Marketing"],
  "medical_genetics": ["Tıbbi genetik", "Medical genetics"],
  "miscellaneous": ["Çeşitli konular", "Miscellaneous"],
  "moral_disputes": ["Ahlaki tartışmalar", "Moral disputes"],
  "moral_scenarios": ["Ahlaki senaryolar", "Moral scenarios"],
  "nutrition": ["Beslenme", "Nutrition"],
  "philosophy": ["Felsefe", "Philosophy"],
  "prehistory": ["Tarih öncesi", "Prehistory"],
  "professional_accounting": ["Profesyonel muhasebe", "Professional accounting"],
  "professional_law": ["Profesyonel hukuk", "Professional law"],
  "professional_medicine": ["Profesyonel tıp", "Professional medicine"],
  "professional_psychology": ["Profesyonel psikoloji", "Professional psychology"],
  "public_relations": ["Halkla ilişkiler", "Public relations"],
  "security_studies": ["Güvenlik çalışmaları", "Security studies"],
  "sociology": ["Sosyoloji", "Sociology"],
  "us_foreign_policy": ["ABD dış politikası", "Us foreign policy"],
  "virology": ["Viroloji", "Virology"],
  "world_religions": ["Dünya dinleri", "World religions"],
  "biology": ["Biyoloji", "Biology"],
  "business": ["İşletme", "Business"],
  "chemistry": ["Kimya", "Chemistry"],
  "computer science": ["Bilgisayar bilimi", "Computer science"],
  "economics": ["Ekonomi", "Economics"],
  "engineering": ["Mühendislik", "Engineering"],
  "health": ["Sağlık", "Health"],
  "history": ["Tarih", "History"],
  "law": ["Hukuk", "Law"],
  "math": ["Matematik", "Math"],
  "other": ["Çeşitli konular", "Other"],
  "physics": ["Fizik", "Physics"],
  "psychology": ["Psikoloji", "Psychology"],
  "biology/medicine": ["Biyoloji/Tıp", "Biology/Medicine"],
  "computer science/ai": ["Bilgisayar bilimi/Yapay zekâ", "Computer science/AI"],
  "humanities/social science": ["Beşerî bilimler/Sosyal bilimler", "Humanities/Social science"]
};

export function text(language, key, values = {}) {
  return Object.entries(values).reduce((message, [key, value]) => message.replaceAll(`{${key}}`, String(value)), TEXT[language][key]);
}

export function courseLabel(course, language) {
  return COURSE_LABELS[course]?.[language === "TR" ? 0 : 1] ?? course;
}

export function headerLabel(column, language, rate = false, unit = "course") {
  if (column === "Course" && unit === "subject") return language === "TR" ? "Konu" : "Subject";
  if (column === "Course" && unit === "category") return language === "TR" ? "Kategori" : "Category";
  if (column === "Course" && unit === "domain") return language === "TR" ? "Bilim alanı" : "Domain";
  let label = language === "TR" ? (HEADERS_TR[column] ?? column.replace(/^Exp /, "Deney ")) : column;
  return label + (rate ? " (%)" : "");
}
