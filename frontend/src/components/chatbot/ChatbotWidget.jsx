import { useEffect, useRef, useState } from "react";
import { useAppPreferences } from "../../context/AppPreferencesContext";
import {
  getFollowUpSuggestions,
  getSuggestedQuestions,
  matchChatbotAnswer,
} from "../../utils/chatbotMatcher";

const UI_TEXT = {
  en: {
    title: "YOJANASETU Assistant",
    subtitle: "Your guide to government schemes.",
    online: "Available",
    welcome:
      "Hello! Welcome to YOJANASETU. I'm here to help you understand government schemes, eligibility requirements, benefits and application procedures. What would you like to know today?",
    placeholder: "Ask a question about schemes…",
    send: "Send",
    clear: "Clear chat",
    close: "Close assistant",
    open: "Open YOJANASETU Assistant",
    fallback:
      "I'm sorry, I couldn't understand that question. Please try asking about scheme discovery, eligibility, benefits, documents or application procedures.",
    suggestedLabel: "Suggested questions",
    followUpLabel: "You can also ask",
  },
  hi: {
    title: "YOJANASETU सहायक",
    subtitle: "सरकारी योजनाओं के लिए आपका मार्गदर्शक।",
    online: "उपलब्ध",
    welcome:
      "नमस्ते! YOJANASETU में आपका स्वागत है। मैं सरकारी योजनाओं, पात्रता शर्तों, लाभों और आवेदन प्रक्रियाओं को समझने में आपकी मदद कर सकता हूँ। आज आप क्या जानना चाहते हैं?",
    placeholder: "योजनाओं के बारे में प्रश्न पूछें…",
    send: "भेजें",
    clear: "चैट साफ़ करें",
    close: "सहायक बंद करें",
    open: "YOJANASETU सहायक खोलें",
    fallback:
      "क्षमा करें, मैं उस प्रश्न को समझ नहीं सका। कृपया योजना खोज, पात्रता, लाभ, दस्तावेज़ या आवेदन प्रक्रिया के बारे में पूछें।",
    suggestedLabel: "सुझाए गए प्रश्न",
    followUpLabel: "आप यह भी पूछ सकते हैं",
  },
  mr: {
    title: "YOJANASETU सहाय्यक",
    subtitle: "सरकारी योजनांसाठी तुमचे मार्गदर्शक.",
    online: "उपलब्ध",
    welcome:
      "नमस्कार! YOJANASETU मध्ये तुमचे स्वागत आहे. मी सरकारी योजना, पात्रता अटी, लाभ आणि अर्ज प्रक्रिया समजून घेण्यात मदत करू शकतो. आज तुम्हाला काय जाणून घ्यायचे आहे?",
    placeholder: "योजनांबद्दल प्रश्न विचारा…",
    send: "पाठवा",
    clear: "चॅट पुसा",
    close: "सहाय्यक बंद करा",
    open: "YOJANASETU सहाय्यक उघडा",
    fallback:
      "क्षमस्व, मला तो प्रश्न समजला नाही. कृपया योजना शोध, पात्रता, लाभ, कागदपत्रे किंवा अर्ज प्रक्रियेबद्दल विचारा.",
    suggestedLabel: "सुचवलेले प्रश्न",
    followUpLabel: "तुम्ही हेही विचारू शकता",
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
  const suggested = getSuggestedQuestions(lang);

  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [messages, setMessages] = useState([]);
  const [lastMatch, setLastMatch] = useState({ id: null, category: null });
  const endRef = useRef(null);

  useEffect(() => {
    if (endRef.current && open) {
      endRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, typing, open]);

  function sendQuestion(text, preset = null) {
    const trimmed = String(text || "").trim();
    if (!trimmed) return;

    const userMsg = { id: `u-${Date.now()}`, role: "user", text: trimmed, time: nowTime() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setTyping(true);

    setTimeout(() => {
      const matched = preset || matchChatbotAnswer(trimmed, lang);
      const answerText = matched?.a || ui.fallback;
      setLastMatch({ id: matched?.id || null, category: matched?.category || null });
      const botMsg = { id: `b-${Date.now()}`, role: "bot", text: answerText, time: nowTime() };
      setMessages((prev) => [...prev, botMsg]);
      setTyping(false);
    }, 300);
  }

  function handleSubmit(e) {
    e.preventDefault();
    sendQuestion(input);
  }

  function handleClear() {
    setMessages([]);
    setLastMatch({ id: null, category: null });
    setTyping(false);
  }

  const followUps =
    messages.length > 0 && !typing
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
                  onClick={handleClear}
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
            <div className="ys-bot-msg bot">
              <div className="ys-bot-bubble">{ui.welcome}</div>
            </div>

            {messages.length === 0 && (
              <div className="ys-bot-suggested">
                <div className="ys-bot-suggested-label">{ui.suggestedLabel}</div>
                {suggested.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className="ys-bot-chip"
                    onClick={() => sendQuestion(item.q, item)}
                  >
                    {item.q}
                  </button>
                ))}
              </div>
            )}

            {messages.map((m) => (
              <div key={m.id} className={`ys-bot-msg ${m.role}`}>
                <div className="ys-bot-bubble">{m.text}</div>
                <span className="ys-bot-time">{m.time}</span>
              </div>
            ))}

            {typing && (
              <div className="ys-bot-msg bot">
                <div className="ys-bot-bubble ys-bot-typing">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            )}

            {followUps.length > 0 && (
              <div className="ys-bot-suggested">
                <div className="ys-bot-suggested-label">{ui.followUpLabel}</div>
                {followUps.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className="ys-bot-chip"
                    onClick={() => sendQuestion(item.q, item)}
                  >
                    {item.q}
                  </button>
                ))}
              </div>
            )}

            <div ref={endRef} />
          </div>

          <form className="ys-bot-footer" onSubmit={handleSubmit}>
            <input
              type="text"
              className="ys-bot-input"
              placeholder={ui.placeholder}
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button type="submit" className="ys-bot-send" disabled={!input.trim()}>
              {ui.send}
            </button>
          </form>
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
