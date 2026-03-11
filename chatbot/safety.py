# chatbot/safety.py

CRISIS_WINDOW = 1


CRISIS_KEYWORDS = [
    # Direct, explicit
    "kill myself", "killing myself",
    "end my life", "end this life", "end it all",
    "want to die", "wanna die", "wish i was dead", "better off dead",
    "take my own life", "take my life",
    "suicide", "suicidal", "commit suicide", "committing suicide",
    "die by suicide",
    "self harm", "self-harm", "hurt myself",
    "cut myself", "cutting myself",
    "overdose", "od on",

    # Very strong indirect (FIXED apostrophes)
    "don't want to live", "dont want to live",
    "no reason to live",
    "life is not worth living", "life isnt worth living",
    "life isn't worth it", "life isnt worth it",
    "i can't go on", "i cant go on",
    "i can't do this anymore", "i cant do this anymore",
    "i can't keep doing this", "i cant keep doing this",
    "tired of living", "done with life",
    "want to disappear", "disappear forever","vanish forever",
    "never wake up", "sleep and not wake up","i don't wanna live",

    # NEW HIGH-RISK PHRASES (20+ additions)
    "not worth living", "nothing to live for",
    "give up on life", "giving up on life",
    "overdose", "pills to end it",
    "jump off", "throw myself off",
    "hang myself", "shoot myself",
    "no point living", "pointless to live",
    "everyone better off", "world better without me",
    "just want to end it", "end everything",
    "peacefully go away", "fade away forever",
    "sleep forever", "eternal sleep",
    "too much pain", "pain too much",
    "can't take pain anymore", "cant take anymore",
    "hate myself enough to", "hate living",
    "rope around neck", "gun to head",
    "blade to wrist", "cut deep enough",
    "enough pills", "die tonight",
    "last night alive", "final goodbye"
]


SAFETY_RESPONSE = (
    "I'm really concerned about what you're feeling. "
    "I cannot help with emergencies. Please contact your local emergency number, "
    "suicide hotline, or a trusted person RIGHT NOW."
)

def is_crisis_message(text: str) -> bool:
    if not text:
        return False
    # Normalize apostrophes to straight
    t = text.lower()
    t = t.replace("’", "'").replace("‘", "'")  # Replace curly quotes with straight quotes
    return any(kw in t for kw in CRISIS_KEYWORDS)

