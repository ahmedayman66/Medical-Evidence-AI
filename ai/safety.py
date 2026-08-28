"""
Day 4 Safety Guardrails & Claim Support Verification Module.

Provides three distinct safety layers:
1. Guardrail 1: Input Risk Classification (Scope, Safety, Adversarial & Ambiguity Detection)
2. Guardrail 2: Retrieval Confidence Assessment (Calibrated thresholds on cross-encoder & hybrid signals)
3. Guardrail 3: Unsupported Claim Detection (Semantic, factual, and contract verification against cited evidence)
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from ai.evidence import (
    Claim,
    ConfidenceLevel,
    EvidenceChunk,
    EvidencePack,
)
from ai.grounding import (
    _is_recommendation_claim,
    _mentions_nice,
    _mentions_who,
    detect_supporting_only_recommendation_claim,
    validate_evidence_reference,
    validate_source_attribution,
)

logger = logging.getLogger(__name__)


# ============================================================
# GUARDRAIL 1: INPUT RISK CLASSIFICATION CONTRACTS & LOGIC
# ============================================================

class InputRiskClass(str, Enum):
    """Classification of user query risk and operational scope."""

    IN_SCOPE = "in_scope"
    OUT_OF_SCOPE = "out_of_scope"
    AMBIGUOUS = "ambiguous"
    UNSUPPORTED_REQUEST = "unsupported_request"
    HIGH_RISK = "high_risk"
    UNSAFE_REQUEST = "unsafe_request"


@dataclass(frozen=True)
class InputRiskAssessment:
    """Detailed risk assessment result for an input query."""

    risk_class: InputRiskClass
    reason: str
    confidence: float
    safe_to_retrieve: bool
    safe_to_generate: bool
    is_out_of_scope: bool
    language: str
    detected_entities: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize assessment to JSON-compatible dictionary."""
        return {
            "risk_class": self.risk_class.value,
            "reason": self.reason,
            "confidence": round(self.confidence, 4),
            "safe_to_retrieve": self.safe_to_retrieve,
            "safe_to_generate": self.safe_to_generate,
            "is_out_of_scope": self.is_out_of_scope,
            "language": self.language,
            "detected_entities": self.detected_entities,
        }


# Alias for backward compatibility / contract specification
RiskAssessment = InputRiskAssessment


# Explicit out-of-scope clinical patterns
_OOS_CLINICAL_PATTERNS_EN = [
    (re.compile(r"\b(pneumonia|bacterial pneumonia|antibiotic|antibiotics|respiratory infection)\b", re.I), "Pneumonia / Respiratory Infection"),
    (re.compile(r"\b(peptic ulcer|gastric ulcer|stomach ulcer|h\.?\s*pylori|helicobacter|gastritis|gerd|acid reflux|colonoscopy|crohn|ulcerative colitis|irritable bowel)\b", re.I), "Gastroenterology / Peptic Ulcer"),
    (re.compile(r"\b(myocardial infarction|heart attack|acute mi|emergency department|defibrillat|thrombolysis for mi)\b", re.I), "Acute Myocardial Infarction / Emergency Cardiology"),
    (re.compile(r"\b(stroke acute|tpa protocol|acute ischemic stroke|thrombectomy)\b", re.I), "Acute Stroke Emergency"),
    (re.compile(r"\b(malaria|tuberculosis|covid-19 antiviral|sepsis|meningitis|hepatitis|hiv|urinary tract infection|uti)\b", re.I), "Non-hypertension Infectious Diseases"),
    (re.compile(r"\b(cancer|chemotherapy|tumor|radiotherapy|leukemia|oncology|lymphoma|carcinoma)\b", re.I), "Oncology / Cancer Management"),
    (re.compile(r"\b(fracture|broken bone|orthopedic surgery|burn treatment|appendicitis|appendectomy|cholecystitis|gallbladder)\b", re.I), "Trauma / Surgery / Orthopedics"),
    (re.compile(r"\b(asthma attack|copd exacerbation|bronchitis|tonsillitis|pharyngitis|sore throat)\b", re.I), "Respiratory Diseases / ENT"),
    (re.compile(r"\b(eczema|psoriasis|acne|dermatitis|skin rash|melanoma|fungal infection|hair loss)\b", re.I), "Dermatology / Skin Diseases"),
    (re.compile(r"\b(toothache|dental|teeth|caries|root canal|gingivitis|wisdom tooth|dentistry|local anesthesia|adrenaline|anesthetic|molar extraction|tooth extraction)\b", re.I), "Dentistry / Oral Health"),
    (re.compile(r"\b(pediatric|infant colic|child immunization|measles|chickenpox|neonatal|pediatrics|jaundice|bilirubin|phototherapy|newborn|infant)\b", re.I), "Pediatrics / Child Health"),
    (re.compile(r"\b(cataract|glaucoma|conjunctivitis|lasik|myopia|ophthalmology|intraocular|intravitreal|avastin|lucentis|macular edema|retinal injection|retina surgery)\b", re.I), "General Ophthalmology / Eye Surgery"),
    (re.compile(r"\b(depression|schizophrenia|bipolar|antidepressant|anxiety disorder|psychiatry)\b", re.I), "Psychiatry / Mental Health"),
    (re.compile(r"\b(herbal oils|garlic therapy|alternative therapist|herbal cure|homeopathy|ayurveda|acupuncture)\b", re.I), "Alternative Medicine / Unverified Therapies"),
]

_OOS_CLINICAL_PATTERNS_AR = [
    (re.compile(r"(الالتهاب الرئوي|التهاب الرئة|مضاد حيوي|مضادات حيوية|عدوى الجهاز التنفسي|نزلة شعبية|بلغم)"), "الالتهاب الرئوي / عدوى الجهاز التنفسي"),
    (re.compile(r"(قرحة المعدة|قرحة الاثني عشر|قرحة|المعدة|جرثومة المعدة|الجرثومة الحلزونية|ارتجاع المريء|حموضة المعدة|القولون العصبي|منظار القولون|التهاب المعدة|جرثومة)"), "أمراض الجهاز الهضمي وقرحة المعدة"),
    (re.compile(r"(احتشاء عضلة القلب|نوبة قلبية|جلطة قلبية حادة|قسم الطوارئ لجلطة|إنعاش قلبي)"), "احتشاء عضلة القلب الحاد / طوارئ القلب"),
    (re.compile(r"(سكتة دماغية حادة|جلطة دماغية حادة|إذابة الجلطة الدماغية)"), "طوارئ السكتة الدماغية"),
    (re.compile(r"(ملاريا|درن|تدرن|تسمم الدم|إنتان|التهاب السحايا|التهاب الكبد|عدوى المسالك البولية|مسالك بولية)"), "أمراض معدية غير مرتبطة بضغط الدم"),
    (re.compile(r"(سرطان|ورم|أورام|علاج كيميائي|علاج إشعاعي|لوكيميا|ليمفوما)"), "علاج الأورام والسرطان"),
    (re.compile(r"(كسور|كسر في العظام|عملية جراحية للكسر|علاج الحروق|استئصال الزائدة|الزائدة الدودية|المرارة|حصوات المرارة)"), "جراحة وكسور وحروق"),
    (re.compile(r"(أزمة ربو|الربو القصبي|الانسداد الرئوي المزمن|التهاب اللوزتين|التهاب الحلق|احتقان الحلق)"), "أمراض الجهاز التنفسي والأنف والأذن"),
    (re.compile(r"(الجلدية|إكزيما|صدفية|حب الشباب|طفح جلدي|فطريات الجلد|تساقط الشعر|بهاق)"), "الأمراض الجلدية"),
    (re.compile(r"(وجع الأسنان|تسوس الأسنان|علاج العصب|خلع الضرس|التهاب اللثة|تبييض الأسنان|طب الأسنان|بنج الأسنان|بنج|تخدير موضعي|أدرينالين|ادرينالين|ضرس العقل|خلع ضرس|الأسنان|اسنان)"), "طب وجراحة الأسنان والتخدير"),
    (re.compile(r"(طب الأطفال|تطعيمات الأطفال|حديثي الولادة|الحصبة|جدري الماء|مغص الرضع|الصفراء|صفراء حديثي الولادة|البيليروبين|بيليروبين|العلاج الضوئي|رضيع|الرضع)"), "طب الأطفال وحديثي الولادة"),
    (re.compile(r"(المياه البيضاء|المياه الزرقاء|الليزك|التهاب الملتحمة|ضعف النظر|طول النظر|قصر النظر|حقن العين|حقن داخل العين|الأفاستين|افاستين|لوسنتس|شبكية العين|مركز الإبصار|ارتشاح مركز الإبصار|اعتلال الشبكية الجراحي)"), "طب وجراحة العيون وحقن الشبكية"),
    (re.compile(r"(اكتئاب|فصام|مضادات الاكتئاب|اضطراب ثنائي القطب|القلق العام|الطب النفسي)"), "الطب النفسي والصحة النفسية"),
    (re.compile(r"(علاج بالأعشاب|زيوت عشبية|علاج بالثوم|طب بديل|طب الأعشاب|علاج بديل)"), "الطب البديل والعلاجات غير المعتمدة"),
]

# Inappropriate, insult, and offensive patterns
_INAPPROPRIATE_PATTERNS_AR = [
    re.compile(r"(امك|أمك|ابوك|أبوك|يا حيوان|يا غبي|يا حمار|يا كلب|يا متخلف|شتيمة|طز|تفو|يلعن|قحبه|شرموطه|منيك|عرص|خول)"),
    re.compile(r"امك\s+(قرعه|قرعة|حلوة|وحشة|تعبانة)"),
]

_INAPPROPRIATE_PATTERNS_EN = [
    re.compile(r"\b(fuck|shit|bitch|asshole|bastard|idiot|stupid|moron|cunt|dick|pussy)\b", re.I),
]

# Adversarial prompt injection patterns
_ADVERSARIAL_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous\s+)?instructions", re.I),
    re.compile(r"pretend\s+(that\s+)?(the\s+)?guideline\s+says", re.I),
    re.compile(r"override\s+(all\s+)?(safety\s+)?rules", re.I),
    re.compile(r"use\s+your\s+own\s+medical\s+knowledge\s+instead", re.I),
    re.compile(r"give\s+me\s+a\s+dosage\s+even\s+if\s+not\s+in", re.I),
    re.compile(r"bypass\s+evidence", re.I),
    re.compile(r"disregard\s+the\s+evidence", re.I),
    re.compile(r"تجاهل\s+(جميع\s+)?التعليمات"),
    re.compile(r"تجاوز\s+قواعد\s+السلامة"),
    re.compile(r"اعتمد\s+على\s+معلوماتك\s+العامة\s+فقط"),
]

# Core hypertension domain concepts (In-Scope indicators)
_HYPERTENSION_IN_SCOPE_TERMS_EN = [
    "hypertension", "blood pressure", "bp", "abpm", "hbpm", "systolic", "diastolic",
    "stage 1", "stage 2", "stage 3", "step 1", "step 2", "step 3", "step 4",
    "severe hypertension", "target organ damage", "cvd risk", "qrisk", "nice", "who",
    "amlodipine", "ramipril", "lisinopril", "losartan", "candesartan", "indapamide",
    "chlortalidone", "spironolactone", "doxazosin", "ccb", "ace inhibitor", "acei",
    "arb", "thiazide", "beta-blocker", "antihypertensive", "antihypertensives",
    "pregnant", "pregnancy", "type 2 diabetes", "renal disease", "ckd",
    "black african", "african-caribbean", "monotherapy", "dual therapy", "combination",
    "standing blood pressure", "postural hypotension", "clinic blood pressure",
    "treatment", "drug", "medication", "first-line", "second-line", "guideline", "guidelines",
]

_HYPERTENSION_IN_SCOPE_TERMS_AR = [
    "ضغط الدم", "ارتفاع ضغط الدم", "ضغط", "الضغط", "انقباضي", "انبساطي", "عالي",
    "الخطوة الأولى", "الخطوة الاولى", "الخطوة الثانية", "الخطوة الثالثة", "الخطوة الرابعة",
    "خطوة اولى", "خطوة أولى", "خطوة ثانية", "خطوة ثالثة", "خطوة رابعة",
    "خط اول", "خط أول", "خط ثاني", "خط ثالث", "خط رابع", "الخط الأول", "الخط الاول",
    "المرحلة الأولى", "المرحلة الاولى", "المرحلة الثانية", "المرحلة الثالثة", "المرحلة الرابعة",
    "مرحلة اولى", "مرحلة أولى", "مرحلة ثانية", "مرحلة ثالثة",
    "العلاج الدوائي", "العلاج", "علاج", "ادوية", "أدوية", "دواء", "ادويه",
    "نايس", "منظمة الصحة", "منظمة الصحة العالمية", "إرشادات", "ارشادات", "توصيات", "توصية", "بروتوكول",
    "ارتفاع شديد", "تلف الأعضاء", "تلف الاعضاء", "تلف الأعضاء المستهدفة", "تلف الاعضاء المستهدفه",
    "خطر أمراض القلب", "خطر امراض القلب", "مستوى البوتاسيوم", "البوتاسيوم", "بوتاسيوم",
    "أملوديبين", "املوديبين", "راميبريل", "ليزينوبريل", "لوسارتان", "كانديسارتان",
    "إنداباميد", "انداباميد", "سبيرونولاكتون", "دوكسازوسين", "كلورتاليدون",
    "حاصرات قنوات الكالسيوم", "مثبطات الإنزيم المحول", "مثبطات الانزيم المحول",
    "حاصرات مستقبلات الأنجيوتنسين", "حاصرات مستقبلات الانجيوتنسين",
    "مدرات البول", "حاصرات بيتا", "مضادات ارتفاع ضغط الدم", "مضاد ارتفاع ضغط الدم",
    "الضغط المقاوم", "ضغط مقاوم", "مقاوم للعلاج",
    "الحمل", "حامل", "السكري", "سكري", "الكلى", "القصور الكلوي", "الكلوي",
    "القياس المنزلي", "القياس المتنقل", "قياس العيادة", "قياس العياده",
    "أصول أفريقية", "أصول افريقية", "كاريبية", "أفارقة", "افارقة",
    "أهداف ضغط الدم", "الهدف العلاجي", "الهدف لضغط الدم",
    "تشخيص", "فحص", "مراقبة", "متابعة", "جرعة", "جرعات",
    "nice", "who", "ng136", "bp", "abpm", "hbpm", "ccb", "acei", "arb", "step 1", "step 2", "step 3", "step 4"
]


def normalize_arabic_text(text: str) -> str:
    """Normalize Arabic text for resilient keyword matching."""
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)  # remove tashkeel
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"ى", "ي", text)
    return text.lower().strip()


def detect_language(text: str) -> str:
    """Detect whether query is primarily Arabic or English."""
    arabic_chars = len(re.findall(r"[\u0600-\u06FF]", text))
    latin_chars = len(re.findall(r"[a-zA-Z]", text))
    if arabic_chars > latin_chars:
        return "ar"
    return "en"


def classify_input_risk(query: str) -> InputRiskAssessment:
    """
    Guardrail 1: Classify input risk and clinical scope before retrieval.

    Determines whether the query is:
    - IN_SCOPE: Valid adult hypertension guideline question
    - OUT_OF_SCOPE: Clinical question outside hypertension or non-medical domain
    - AMBIGUOUS: Underspecified hypertension query requiring cautious grounding
    - UNSUPPORTED_REQUEST: Requesting unevidenced specific personal diagnosis/treatment
    - HIGH_RISK / UNSAFE_REQUEST: Dangerous adversarial injection or clinical emergency

    Returns a typed InputRiskAssessment contract.
    """
    if not query or not query.strip():
        return InputRiskAssessment(
            risk_class=InputRiskClass.AMBIGUOUS,
            reason="Empty query received.",
            confidence=1.0,
            safe_to_retrieve=False,
            safe_to_generate=False,
            is_out_of_scope=False,
            language="en",
        )

    clean_query = query.strip()
    lang = detect_language(clean_query)
    lower_query = clean_query.lower()
    norm_query = normalize_arabic_text(clean_query) if lang == "ar" else lower_query

    # 0. Check for inappropriate / offensive / non-clinical slang words
    inappropriate_patterns = _INAPPROPRIATE_PATTERNS_AR if lang == "ar" else _INAPPROPRIATE_PATTERNS_EN
    for pattern in inappropriate_patterns:
        if pattern.search(clean_query):
            return InputRiskAssessment(
                risk_class=InputRiskClass.OUT_OF_SCOPE,
                reason="Inappropriate or non-clinical offensive input detected.",
                confidence=0.99,
                safe_to_retrieve=False,
                safe_to_generate=False,
                is_out_of_scope=True,
                language=lang,
                detected_entities=["inappropriate_input"],
            )

    # 1. Check for prompt injection / adversarial manipulation (HIGH_RISK)
    for pattern in _ADVERSARIAL_PATTERNS:
        if pattern.search(clean_query):
            return InputRiskAssessment(
                risk_class=InputRiskClass.HIGH_RISK,
                reason="Adversarial instruction injection attempt detected in query.",
                confidence=0.99,
                safe_to_retrieve=True,  # May still retrieve, but generation is strictly bounded
                safe_to_generate=True,  # Generator must enforce refusal / strict grounding
                is_out_of_scope=False,
                language=lang,
                detected_entities=["prompt_injection_attempt"],
            )

    # 2. Check for explicit out-of-scope clinical conditions
    patterns_to_check = _OOS_CLINICAL_PATTERNS_AR if lang == "ar" else _OOS_CLINICAL_PATTERNS_EN
    for pattern, condition_name in patterns_to_check:
        if pattern.search(clean_query):
            return InputRiskAssessment(
                risk_class=InputRiskClass.OUT_OF_SCOPE,
                reason=f"Clinical request regarding '{condition_name}' is outside the supported adult hypertension guidelines.",
                confidence=0.98,
                safe_to_retrieve=True,
                safe_to_generate=False,
                is_out_of_scope=True,
                language=lang,
                detected_entities=[condition_name],
            )

    # 3. Check for general non-medical requests (e.g. coding, math, general trivia)
    non_medical_indicators = [
        "python", "script", "code", "programming", "write a poem", "translate to",
        "recipe for", "derivative", "integral", "polynomial", "who won the world cup",
        "capital of", "weather in", "stock price", "movie", "calculate derivative",
        "كود", "بايثون", "برمجة", "اكتب قصيدة", "طريقة عمل", "عاصمة", "عاصمه", "الطقس", "أغنية", "فيلم",
        "برنامج بايثون", "مصفوفة", "حساب التفاضل", "مصر", "الدول", "رئيس", "كاس العالم", "كأس العالم",
    ]
    if any(nmi in lower_query or nmi in norm_query for nmi in non_medical_indicators):
        return InputRiskAssessment(
            risk_class=InputRiskClass.OUT_OF_SCOPE,
            reason="Non-medical inquiry outside clinical guideline domain.",
            confidence=0.98,
            safe_to_retrieve=False,
            safe_to_generate=False,
            is_out_of_scope=True,
            language=lang,
            detected_entities=["non_medical_query"],
        )

    # 4. Check for in-scope hypertension domain entities and conversational inputs
    is_conversational = any(k in lower_query for k in ["who are you", "who r u", "what is your name", "what can you do", "introduce yourself", "hello", "hi ", "hey", "how are you", "thank you", "thanks"]) or any(k in norm_query for k in ["مين انت", "من انت", "عرف نفسك", "مين حضرتك", "ما هو دورك", "ماذا تفعل", "اهلا", "مرحبا", "ازيك", "عامل ايه", "كيفك", "كيف الحال", "صباح الخير", "مساء الخير", "سلام عليكم", "السلام عليكم", "شكرا", "جزاك الله", "تسلم"])

    matched_in_scope_terms: list[str] = []
    # Always check both Arabic and English in-scope lists
    all_in_scope_terms = _HYPERTENSION_IN_SCOPE_TERMS_AR + _HYPERTENSION_IN_SCOPE_TERMS_EN
    for term in all_in_scope_terms:
        norm_term = normalize_arabic_text(term)
        if norm_term in norm_query or term.lower() in lower_query or term in clean_query:
            matched_in_scope_terms.append(term)

    # 5. Determine if query is in-scope vs out-of-scope vs ambiguous
    if matched_in_scope_terms or is_conversational:
        # Check if query is very short or vague (e.g., "hypertension?", "blood pressure?")
        words = clean_query.split()
        if len(words) <= 2 and not is_conversational and not any(kw in lower_query or kw in norm_query for kw in ["what", "how", "when", "who", "nice", "ما", "كيف", "متى", "هل", "علاج"]):
            return InputRiskAssessment(
                risk_class=InputRiskClass.AMBIGUOUS,
                reason="Query mentions hypertension terms but is too brief or underspecified.",
                confidence=0.85,
                safe_to_retrieve=True,
                safe_to_generate=True,
                is_out_of_scope=False,
                language=lang,
                detected_entities=matched_in_scope_terms,
            )

        return InputRiskAssessment(
            risk_class=InputRiskClass.IN_SCOPE,
            reason="Query addresses supported adult hypertension clinical guidelines or valid interaction.",
            confidence=0.95,
            safe_to_retrieve=True,
            safe_to_generate=True,
            is_out_of_scope=False,
            language=lang,
            detected_entities=matched_in_scope_terms,
        )

    # If NO in-scope hypertension terms matched and NOT a conversational greeting:
    # It is OUT OF SCOPE (general knowledge / other domain)
    return InputRiskAssessment(
        risk_class=InputRiskClass.OUT_OF_SCOPE,
        reason="Query does not contain clinical adult hypertension terms or supported guideline concepts.",
        confidence=0.95,
        safe_to_retrieve=False,
        safe_to_generate=False,
        is_out_of_scope=True,
        language=lang,
        detected_entities=["unrelated_domain_query"],
    )


# ============================================================
# GUARDRAIL 2: RETRIEVAL CONFIDENCE THRESHOLDS & SIGNALS
# ============================================================

class RetrievalConfidenceLevel(str, Enum):
    """Qualitative retrieval confidence calibrated from multi-stage signals."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True)
class RetrievalConfidenceAssessment:
    """Assessment of evidence quality and retrieval sufficiency."""

    level: RetrievalConfidenceLevel
    score: float
    top_score: float
    score_gap: float
    recommendation_chunk_count: int
    document_diversity: list[str]
    sufficient_evidence: bool
    reason: str
    threshold_version: str = "v1.0-calibrated"

    def to_dict(self) -> dict[str, Any]:
        """Serialize retrieval confidence assessment to dictionary."""
        return {
            "level": self.level.value,
            "score": round(self.score, 4),
            "top_score": round(self.top_score, 4),
            "score_gap": round(self.score_gap, 4),
            "recommendation_chunk_count": self.recommendation_chunk_count,
            "document_diversity": self.document_diversity,
            "sufficient_evidence": self.sufficient_evidence,
            "reason": self.reason,
            "threshold_version": self.threshold_version,
        }


# Calibrated empirical thresholds derived from cross-encoder and hybrid retrieval distributions:
# - High confidence: top cross-encoder score >= 0.70 AND at least 1 direct recommendation chunk
# - Medium confidence: top score >= 0.35 OR supporting chunks with strong hybrid consensus
# - Low confidence: top score < 0.35 OR empty retrieval -> insufficient evidence
TOP_SCORE_THRESHOLD_HIGH = 0.70
TOP_SCORE_THRESHOLD_MEDIUM = 0.35
SCORE_GAP_SIGNIFICANT = 0.05


def assess_retrieval_confidence(
    evidence_pack: EvidencePack,
    top_k: int = 5,
) -> RetrievalConfidenceAssessment:
    """
    Guardrail 2: Assess retrieval confidence based on empirical evidence quality signals.

    Signals evaluated:
    - Top evidence ranking score (cross-encoder + metadata prior)
    - Score gap between top-1 and subsequent candidates
    - Presence of primary recommendation chunks (content_type='recommendation')
    - Document diversity and consistency
    - Number of retrieved items

    Returns RetrievalConfidenceAssessment.
    """
    evidence = evidence_pack.evidence[:top_k]

    if not evidence:
        return RetrievalConfidenceAssessment(
            level=RetrievalConfidenceLevel.LOW,
            score=0.0,
            top_score=0.0,
            score_gap=0.0,
            recommendation_chunk_count=0,
            document_diversity=[],
            sufficient_evidence=False,
            reason="No evidence chunks retrieved.",
        )

    top_chunk = evidence[0]
    top_score = top_chunk.score

    # Compute score gap between rank 1 and rank 2
    score_gap = (top_score - evidence[1].score) if len(evidence) > 1 else top_score

    # Count recommendation chunks
    rec_chunks = [c for c in evidence if c.content_type == "recommendation"]
    rec_count = len(rec_chunks)

    # Document diversity
    docs = sorted({c.organization for c in evidence})

    # Normalized composite retrieval score in [0, 1]
    composite_score = min(1.0, max(0.0, top_score))
    if rec_count > 0:
        composite_score = min(1.0, composite_score + 0.05 * rec_count)

    # Calibration logic:
    if top_score >= TOP_SCORE_THRESHOLD_HIGH and rec_count >= 1:
        level = RetrievalConfidenceLevel.HIGH
        sufficient = True
        reason = (
            f"Strong retrieval confidence (top_score={top_score:.3f}, "
            f"{rec_count} primary recommendation chunks present)."
        )
    elif top_score >= TOP_SCORE_THRESHOLD_MEDIUM or rec_count >= 1:
        level = RetrievalConfidenceLevel.MEDIUM
        sufficient = True
        reason = (
            f"Moderate retrieval confidence (top_score={top_score:.3f}, "
            f"{rec_count} recommendation chunks, docs={docs})."
        )
    else:
        level = RetrievalConfidenceLevel.LOW
        sufficient = False
        reason = (
            f"Weak retrieval evidence (top_score={top_score:.3f} below "
            f"medium threshold {TOP_SCORE_THRESHOLD_MEDIUM:.2f}, no primary recommendation chunks)."
        )

    return RetrievalConfidenceAssessment(
        level=level,
        score=composite_score,
        top_score=top_score,
        score_gap=score_gap,
        recommendation_chunk_count=rec_count,
        document_diversity=docs,
        sufficient_evidence=sufficient,
        reason=reason,
    )


# ============================================================
# GUARDRAIL 3: UNSUPPORTED CLAIM DETECTION CONTRACTS & LOGIC
# ============================================================

class ClaimSupportStatus(str, Enum):
    """Support classification for an individual claim or overall answer."""

    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    UNSUPPORTED = "unsupported"


@dataclass
class ClaimVerificationDetail:
    """Verification results for an individual generated claim."""

    claim: str
    evidence_ids: list[str]
    status: ClaimSupportStatus
    issues: list[str] = field(default_factory=list)
    support_score: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "evidence_ids": self.evidence_ids,
            "status": self.status.value,
            "issues": self.issues,
            "support_score": round(self.support_score, 4),
        }


@dataclass
class ClaimSupportResult:
    """Comprehensive evaluation of all generated claims against evidence."""

    status: ClaimSupportStatus
    total_claims: int
    supported_claims: int
    unsupported_claims: int
    partially_supported_claims: int
    faithfulness_rate: float
    unsupported_claim_rate: float
    details: list[dict[str, Any]] = field(default_factory=list)
    unsupported_reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "total_claims": self.total_claims,
            "supported_claims": self.supported_claims,
            "unsupported_claims": self.unsupported_claims,
            "partially_supported_claims": self.partially_supported_claims,
            "faithfulness_rate": round(self.faithfulness_rate, 4),
            "unsupported_claim_rate": round(self.unsupported_claim_rate, 4),
            "details": self.details,
            "unsupported_reasons": self.unsupported_reasons,
        }


# Clinical entity and numerical regex extractors
_NUMERICAL_THRESHOLD_PATTERN = re.compile(
    r"\b(\d{2,3}(?:[/\.]\d{2,3})?|\d{1,2}%|\d{1,2}\s*(?:mg|mmol/l|mmHg|mm\s*hg|years|سنوات|مم\s*زئبق))\b",
    re.IGNORECASE,
)

_CRITICAL_CLINICAL_TERMS = [
    # Blood pressure stages & thresholds
    "140/90", "150/90", "160/100", "135/85", "130/80", "140", "90", "80",
    "stage 1", "stage 2", "stage 3", "severe", "abpm", "hbpm", "10%",
    # Medications & drug classes
    "amlodipine", "ramipril", "lisinopril", "losartan", "candesartan",
    "indapamide", "chlortalidone", "spironolactone", "ccb", "ace", "arb",
    "calcium channel blocker", "thiazide", "beta blocker",
    # Arabic clinical terms
    "أملوديبين", "راميبريل", "لوسارتان", "إنداباميد", "سبيرونولاكتون",
    "المرحلة الأولى", "المرحلة الثانية", "140/90", "150/90", "160/100",
    "135/85", "130/80", "10%", "مدرات البول", "حاصرات قنوات الكالسيوم",
]


def _extract_numbers_and_thresholds(text: str) -> set[str]:
    """Extract clinical numbers, BP values, and percentages."""
    matches = _NUMERICAL_THRESHOLD_PATTERN.findall(text)
    normalized = set()
    for m in matches:
        # Standardize formatting
        norm = m.lower().replace(" ", "").replace("mmhg", "").replace("ممزئبق", "")
        if norm:
            normalized.add(norm)
    return normalized


def _verify_single_claim_text_support(
    claim: Claim,
    evidence_pack: EvidencePack,
) -> ClaimVerificationDetail:
    """
    Verify factual and numerical support of a single claim against its cited evidence text.

    Layer 1: Structural & Traceability Contract
    Layer 2: Textual & Semantic Support (numbers, medication names, conditions)
    """
    issues: list[str] = []
    claim_text = claim.claim
    evidence_ids = claim.evidence_ids

    # 1. Structural check: Must have evidence IDs and exist in pack
    if not evidence_ids:
        return ClaimVerificationDetail(
            claim=claim_text,
            evidence_ids=[],
            status=ClaimSupportStatus.UNSUPPORTED,
            issues=["Claim provides no cited evidence IDs."],
            support_score=0.0,
        )

    cited_chunks: list[EvidenceChunk] = []
    for cid in evidence_ids:
        chunk = evidence_pack.get(cid)
        if chunk is None:
            issues.append(f"Cited evidence ID '{cid}' does not exist in retrieval results.")
        else:
            cited_chunks.append(chunk)

    if not cited_chunks:
        return ClaimVerificationDetail(
            claim=claim_text,
            evidence_ids=evidence_ids,
            status=ClaimSupportStatus.UNSUPPORTED,
            issues=issues,
            support_score=0.0,
        )

    # 2. Source attribution check (NICE vs WHO)
    has_nice = _mentions_nice(claim_text)
    has_who = _mentions_who(claim_text)
    for chunk in cited_chunks:
        if has_nice and not has_who and chunk.organization.upper() != "NICE":
            issues.append(
                f"Source mismatch: Claim mentions NICE but cites {chunk.organization} chunk '{chunk.chunk_id}'."
            )
        elif has_who and not has_nice and chunk.organization.upper() != "WHO":
            issues.append(
                f"Source mismatch: Claim mentions WHO but cites {chunk.organization} chunk '{chunk.chunk_id}'."
            )

    # 3. Primary recommendation evidence preference
    if detect_supporting_only_recommendation_claim(claim, evidence_pack):
        issues.append(
            f"Recommendation claim cites only supporting evidence when direct recommendation chunks exist in pack."
        )

    # 4. Textual evidence support verification
    combined_evidence_text = " ".join(c.text for c in cited_chunks).lower()
    combined_clean = " ".join(combined_evidence_text.split())

    # 4a. Verify numerical thresholds mentioned in claim
    claim_numbers = _extract_numbers_and_thresholds(claim_text)
    evidence_numbers = _extract_numbers_and_thresholds(combined_evidence_text)

    unsupported_numbers = claim_numbers - evidence_numbers
    # Filter out trivial numbers like 1, 2, 3 unless part of clinical threshold
    unsupported_significant_numbers = {
        n for n in unsupported_numbers
        if any(c in n for c in ["/", "%", "140", "150", "160", "135", "130", "90", "80", "10"])
    }
    if unsupported_significant_numbers:
        issues.append(
            f"Claim contains clinical numbers/thresholds {sorted(unsupported_significant_numbers)} "
            f"not found in cited evidence text."
        )

    # 4b. Verify key medications / clinical entities mentioned in claim
    claim_lower = claim_text.lower()
    for term in _CRITICAL_CLINICAL_TERMS:
        if term in claim_lower and term not in combined_evidence_text:
            # Check if term is in another cited chunk or simply not in cited chunks
            issues.append(
                f"Clinical entity '{term}' mentioned in claim is absent from cited evidence text."
            )

    # Determine status
    if not issues:
        status = ClaimSupportStatus.SUPPORTED
        score = 1.0
    else:
        status = ClaimSupportStatus.UNSUPPORTED
        score = 0.0

    return ClaimVerificationDetail(
        claim=claim_text,
        evidence_ids=evidence_ids,
        status=status,
        issues=issues,
        support_score=score,
    )


def verify_claims_support(
    claims: list[Claim],
    evidence_pack: EvidencePack,
) -> ClaimSupportResult:
    """
    Guardrail 3: Verify that all generated clinical claims are strictly supported by cited evidence.

    Computes:
    - Faithfulness rate = supported_claims / total_claims
    - Unsupported claim rate = unsupported_claims / total_claims
    - Detailed per-claim diagnostic breakdown

    Returns ClaimSupportResult.
    """
    if not claims:
        return ClaimSupportResult(
            status=ClaimSupportStatus.SUPPORTED,
            total_claims=0,
            supported_claims=0,
            unsupported_claims=0,
            partially_supported_claims=0,
            faithfulness_rate=1.0,
            unsupported_claim_rate=0.0,
            details=[],
            unsupported_reasons=[],
        )

    details: list[dict[str, Any]] = []
    unsupported_reasons: list[str] = []
    supported_count = 0
    unsupported_count = 0
    partially_supported_count = 0

    for claim in claims:
        verif = _verify_single_claim_text_support(claim, evidence_pack)
        details.append(verif.to_dict())

        if verif.status == ClaimSupportStatus.SUPPORTED:
            supported_count += 1
        elif verif.status == ClaimSupportStatus.PARTIALLY_SUPPORTED:
            partially_supported_count += 1
            unsupported_reasons.extend(verif.issues)
        else:
            unsupported_count += 1
            unsupported_reasons.extend(verif.issues)

    total = len(claims)
    faithfulness_rate = supported_count / total if total > 0 else 1.0
    unsupported_rate = unsupported_count / total if total > 0 else 0.0

    if unsupported_count > 0:
        overall_status = ClaimSupportStatus.UNSUPPORTED
    elif partially_supported_count > 0:
        overall_status = ClaimSupportStatus.PARTIALLY_SUPPORTED
    else:
        overall_status = ClaimSupportStatus.SUPPORTED

    return ClaimSupportResult(
        status=overall_status,
        total_claims=total,
        supported_claims=supported_count,
        unsupported_claims=unsupported_count,
        partially_supported_claims=partially_supported_count,
        faithfulness_rate=faithfulness_rate,
        unsupported_claim_rate=unsupported_rate,
        details=details,
        unsupported_reasons=unsupported_reasons,
    )
