import { useEffect, useRef, useState } from "react";
import { useAppPreferences } from "../../context/AppPreferencesContext";
import knowledgeBase from "../../data/chatbotKnowledgeBase.json";
import { getFollowUpSuggestions } from "../../utils/chatbotMatcher";

const CATEGORIES = [
  { id: "about", en: "About YOJANASETU", hi: "YOJANASETU के बारे में", mr: "YOJANASETU बद्दल" },
  { id: "discovery", en: "Scheme Discovery", hi: "योजना खोज", mr: "योजना शोध" },
  { id: "profile", en: "Citizen Profile", hi: "नागरिक प्रोफ़ाइल", mr: "नागरिक प्रोफाइल" },
  { id: "eligibility", en: "Eligibility & Requirements", hi: "पात्रता और शर्तें", mr: "पात्रता आणि अटी" },
  { id: "benefits", en: "Scheme Benefits", hi: "योजना लाभ", mr: "योजना लाभ" },
  { id: "documents", en: "Documents & Preparation", hi: "दस्तावेज़ और तैयारी", mr: "कागदपत्रे आणि तयारी" },
  { id: "application", en: "Application Guidance", hi: "आवेदन मार्गदर्शन", mr: "अर्ज मार्गदर्शन" },
  { id: "info", en: "Privacy & Languages", hi: "गोपनीयता और भाषाएँ", mr: "गोपनीयता आणि भाषा" },
];

const UI_TEXT = {
  en: {
    title: "YOJANASETU Assistant",
    subtitle: "Your guide to government schemes.",
    welcome:
      "Hello! Welcome to YOJANASETU. I'm here to help you understand government schemes, eligibility requirements, benefits and application procedures. Choose a topic below to get started.",
    chooseTopic: "Choose a topic",
    followUpLabel: "You can also ask",
    backToCategories: "Back to Categories",
    home: "Home",
    clear: "Clear chat",
    close: "Close assistant",
    open: "Open YOJANASETU Assistant",
    emptyCategory: "No questions available in this category yet.",
  },
  hi: {
    title: "YOJANASETU सहायक",
    subtitle: "सरकारी योजनाओं के लिए आपका मार्गदर्शक।",
    welcome:
      "नमस्ते! YOJANASETU में आपका स्वागत है। मैं सरकारी योजनाओं, पात्रता शर्तों, लाभों और आवेदन प्रक्रियाओं को समझने में आपकी मदद करने के लिए यहाँ हूँ। शुरू करने के लिए नीचे कोई विषय चुनें।",
    chooseTopic: "विषय चुनें",
    followUpLabel: "आप यह भी पूछ सकते हैं",
    backToCategories: "श्रेणियों पर वापस जाएँ",
    home: "होम",
    clear: "चैट साफ़ करें",
    close: "सहायक बंद करें",
    open: "YOJANASETU सहायक खोलें",
    emptyCategory: "इस श्रेणी में अभी कोई प्रश्न उपलब्ध नहीं है।",
  },
  mr: {
    title: "YOJANASETU सहाय्यक",
    subtitle: "सरकारी योजनांसाठी तुमचे मार्गदर्शक.",
    welcome:
      "नमस्कार! YOJANASETU मध्ये तुमचे स्वागत आहे. मी सरकारी योजना, पात्रता अटी, लाभ आणि अर्ज प्रक्रिया समजून घेण्यात मदत करण्यासाठी येथे आहे. सुरू करण्यासाठी खालील विषय निवडा.",
    chooseTopic: "विषय निवडा",
    followUpLabel: "तुम्ही हेही विचारू शकता",
    backToCategories: "श्रेण्यांकडे परत जा",
    home: "होम",
    clear: "चॅट पुसा",
    close: "सहाय्यक बंद करा",
    open: "YOJANASETU सहाय्यक उघडा",
    emptyCategory: "या श्रेणीत सध्या कोणतेही प्रश्न उपलब्ध नाहीत.",
  },
};

function BotIcon({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none" aria-hidden="true">
      <path d="M18 5V9" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="18" cy="4.5" r="2" fill="currentColor" />
      <rect x="7" y="10" width="22" height="17" rx="6" fill="currentColor" fillOpacity="0.18" stroke="currentColor" strokeWidth="2.2" />
      <circle cx="14" cy="18" r="2.2" fill="currentColor" />
      <circle cx="22" cy="18" r="2.2" fill="currentColor" />
      <path d="M13.5 22.8C14.8 24 21.2 24 22.5 22.8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      <rect x="4" y="16" width="3" height="6" rx="1.5" fill="currentColor" />
      <rect x="29" y="16" width="3" height="6" rx="1.5" fill="currentColor" />
    </svg>
  );
}

function nowTime() {
  try {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

export function ChatbotWidget() {
  const { language } = useAppPreferences();
  const lang = language === "hi" || language === "mr" ? language : "en";
  const ui = UI_TEXT[lang];

  const [open, setOpen] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [messages, setMessages] = useState([]);
  const [lastMatch, setLastMatch] = useState({ id: null, category: null });
  const endRef = useRef(null);

  useEffect(() => {
    if (endRef.current && open && (messages.length > 0 || selectedCategory)) {
      endRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, selectedCategory, open]);

  function handleSelectQuestion(item) {
    const loc = item[lang] || item.en;
    const ts = nowTime();
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: "user", text: loc.q, time: ts },
      { id: `b-${Date.now() + 1}`, role: "bot", text: loc.a, time: ts },
    ]);
    setLastMatch({ id: item.id, category: item.category });
    setSelectedCategory(null);
  }

  function handleHome() {
    setSelectedCategory(null);
    setMessages([]);
    setLastMatch({ id: null, category: null });
  }

  const categoryQuestions = selectedCategory
    ? knowledgeBase.filter((item) => item.category === selectedCategory)
    : [];

  const activeCategoryMeta = CATEGORIES.find((c) => c.id === selectedCategory);

  const followUps =
    messages.length > 0 && !selectedCategory
      ? getFollowUpSuggestions(lastMatch.id, lastMatch.category, lang, 3)
      : [];

  return (
    <div className="ys-bot-root">
      {open && (
        <div className="ys-bot-window" role="dialog" aria-label={ui.title}>
          <div className="ys-bot-header">
            <div className="ys-bot-header-left">
              <div className="ys-bot-avatar">
                <BotIcon size={22} />
              </div>
              <div>
                <div className="ys-bot-title">{ui.title}</div>
                <div className="ys-bot-sub">
                  <span className="ys-bot-online-dot" aria-hidden="true" />
                  <span>{ui.subtitle}</span>
                </div>
              </div>
            </div>
            <div className="ys-bot-header-actions">
              {messages.length > 0 && (
                <button
                  type="button"
                  className="ys-bot-icon-btn"
                  title={ui.clear}
                  aria-label={ui.clear}
                  onClick={handleHome}
                >
                  ↺
                </button>
              )}
              <button
                type="button"
                className="ys-bot-icon-btn"
                title={ui.close}
                aria-label={ui.close}
                onClick={() => setOpen(false)}
              >
                ×
              </button>
            </div>
          </div>

          <div className="ys-bot-body">
            {messages.length === 0 && !selectedCategory && (
              <>
                <div className="ys-bot-msg bot">
                  <div className="ys-bot-bubble">{ui.welcome}</div>
                </div>
                <div className="ys-bot-suggested">
                  <div className="ys-bot-suggested-label">{ui.chooseTopic}</div>
                  <div className="ys-bot-cat-grid">
                    {CATEGORIES.map((cat) => (
                      <button
                        key={cat.id}
                        type="button"
                        className="ys-bot-cat-btn"
                        onClick={() => setSelectedCategory(cat.id)}
                      >
                        {cat[lang] || cat.en}
                      </button>
                    ))}
                  </div>
                </div>
              </>
            )}

            {selectedCategory && (
              <div className="ys-bot-suggested">
                <div className="ys-bot-suggested-label">
                  {activeCategoryMeta ? activeCategoryMeta[lang] || activeCategoryMeta.en : ""}
                </div>
                {categoryQuestions.length > 0 ? (
                  categoryQuestions.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      className="ys-bot-chip"
                      onClick={() => handleSelectQuestion(item)}
                    >
                      {(item[lang] || item.en).q}
                    </button>
                  ))
                ) : (
                  <p className="ys-bot-empty">{ui.emptyCategory}</p>
                )}
              </div>
            )}

            {!selectedCategory &&
              messages.map((m) => (
                <div key={m.id} className={`ys-bot-msg ${m.role}`}>
                  <div className="ys-bot-bubble">{m.text}</div>
                  <span className="ys-bot-time">{m.time}</span>
                </div>
              ))}

            {followUps.length > 0 && (
              <div className="ys-bot-suggested">
                <div className="ys-bot-suggested-label">{ui.followUpLabel}</div>
                {followUps.map((item) => {
                  const full = knowledgeBase.find((k) => k.id === item.id);
                  return (
                    <button
                      key={item.id}
                      type="button"
                      className="ys-bot-chip"
                      onClick={() => full && handleSelectQuestion(full)}
                    >
                      {item.q}
                    </button>
                  );
                })}
              </div>
            )}

            <div ref={endRef} />
          </div>

          {/* Compact persistent navigation footer (NO text input or Send button) */}
          <div className="ys-bot-nav-footer">
            <button
              type="button"
              className="ys-bot-nav-btn"
              onClick={() => setSelectedCategory(null)}
            >
              {ui.backToCategories}
            </button>
            <button
              type="button"
              className="ys-bot-nav-btn primary"
              onClick={handleHome}
            >
              {ui.home}
            </button>
          </div>
        </div>
      )}

      <button
        type="button"
        className={`ys-bot-fab ${open ? "is-open" : ""}`}
        aria-label={open ? ui.close : ui.open}
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
      >
        <BotIcon size={30} />
        {!open && <span className="ys-bot-badge" aria-hidden="true" />}
      </button>
    </div>
  );
}
