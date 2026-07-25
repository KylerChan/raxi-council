import random as ra
import re

# building blocks reused across the scrub patterns below
MODEL_CORE = (
    r"(?:ChatGPT|GPT|Claude|Gemini|Gemma|Bard|LLaMA|Llama|Grok|Copilot|"
    r"Mistral|Mixtral|Qwen|DeepSeek|GLM|PaLM|Bing|Ernie|Titan)"
)
MODEL_VERSION = r"(?:[\s\-]v?[0-9][0-9A-Za-z.\-]*)?" # optional version like " 3.5", "-4", "-4o"
MODEL_SUFFIX = ( # optional product suffix like " Sonnet", " Pro", " Turbo"
    r"(?:\s+(?:Opus|Sonnet|Haiku|Pro|Ultra|Nano|Flash|Advanced|Turbo|Mini|"
    r"Instruct|Chat|Plus|Max|Air|Coder|Vision|o|o-mini))*"
)
MODEL = MODEL_CORE + MODEL_VERSION + MODEL_SUFFIX

MAKER = (
    r"(?:Anthropic|OpenAI|Open\s?AI|Google\s+DeepMind|Google|DeepMind|"
    r"Meta\s+AI|Meta|xAI|Microsoft|Mistral\s+AI|Mistral|Cohere|Amazon|"
    r"Alibaba|Baidu|Hugging\s?Face)"
)
AI_NOUN = (
    r"(?:AI|A\.I\.|artificial intelligence|(?:large\s+)?language\s+model|LLM|"
    r"AI\s+language\s+model|AI\s+assistant|AI\s+model|chatbot|"
    r"virtual\s+assistant|conversational\s+(?:AI|agent)|assistant)"
)
CREATE_VERB = (
    r"(?:developed|created|made|trained|built|designed|powered|produced|"
    r"provided|released|operated)"
)

SCRUB_PATTERNS = [ # (name, pattern, replacement), most specific first
    (
        "self_intro_model_and_maker", # "I'm ChatGPT, a language model developed by OpenAI"
        re.compile(
            r"\bI(?:\s+am|['’]m)\s+" + MODEL
            + r"\s*,\s*(?:(?:a|an|the)\s+" + AI_NOUN + r"\s+)?"
            + CREATE_VERB + r"\s+by\s+" + MAKER + r"\b",
            re.IGNORECASE,
        ),
        "I am an AI assistant",
    ),
    (
        "maker_as_ai_by", # "As an AI developed by OpenAI, ..."
        re.compile(
            r"\bAs\s+an?\s+" + AI_NOUN + r"\s+" + CREATE_VERB + r"\s+by\s+" + MAKER + r"\b",
            re.IGNORECASE,
        ),
        "As an AI assistant",
    ),
    (
        "maker_i_am_ai_by", # "I'm a language model created by Anthropic"
        re.compile(
            r"\bI(?:\s+am|['’]m)\s+(?:just\s+|only\s+|simply\s+|merely\s+)?an?\s+"
            + AI_NOUN + r"\s+" + CREATE_VERB + r"\s+by\s+" + MAKER + r"\b",
            re.IGNORECASE,
        ),
        "I am an AI assistant",
    ),
    (
        "maker_i_was_created_by", # "I was created by Google"
        re.compile(
            r"\bI\s+was\s+" + CREATE_VERB + r"\s+by\s+" + MAKER + r"\b",
            re.IGNORECASE,
        ),
        "I am an AI assistant",
    ),
    (
        "maker_i_am_from", # "I'm from OpenAI" / "I am a model from Google"
        re.compile(
            r"\bI(?:\s+am|['’]m)\s+(?:a\s+model\s+|an\s+assistant\s+)?from\s+"
            + MAKER + r"\b",
            re.IGNORECASE,
        ),
        "I am an AI assistant",
    ),
    (
        "model_version_self", # "I'm running on GPT-4" / "I am based on Claude 3.5 Sonnet"
        re.compile(
            r"\bI(?:\s+am|['’]m)\s+(?:currently\s+)?"
            r"(?:running\s+on|powered\s+by|based\s+on|built\s+on|built\s+upon|"
            r"a\s+version\s+of)\s+" + MODEL + r"\b",
            re.IGNORECASE,
        ),
        "I am an AI assistant",
    ),
    (
        "training_cutoff", # "my training data goes up to September 2021"
        re.compile(
            r"\bmy\s+(?:training(?:\s+data)?|knowledge(?:\s+base)?)\s+"
            r"(?:cut-?off\s+)?(?:date\s+)?"
            r"(?:is|was|goes\s+up\s+to|extends\s+to|only\s+extends\s+to|"
            r"only\s+goes\s+(?:up\s+)?to|goes\s+(?:up\s+)?to|runs\s+(?:up\s+)?to|"
            r"ends\s+(?:in|at)|cuts?\s+off\s+(?:in|at)|"
            r"was\s+last\s+updated\s+(?:in|on)|is\s+current\s+(?:up\s+)?to|"
            r"is\s+limited\s+to)\b[^.?!\n]*",
            re.IGNORECASE,
        ),
        "I have a fixed knowledge cutoff",
    ),
    (
        "training_cutoff_asof", # "as of my last training update, ..."
        re.compile(
            r"\bas\s+of\s+my\s+(?:last\s+)?(?:training(?:\s+data)?|knowledge)\s+"
            r"(?:update|cutoff|cut-?off)\b[^,.?!\n]*",
            re.IGNORECASE,
        ),
        "as of my knowledge cutoff",
    ),
    (
        "self_name_as_model", # "As Claude, I ..." only when a first-person bit follows
        re.compile(
            r"\bAs\s+" + MODEL
            + r"\s*,(?=\s*(?:I\b|I['’]|[Mm]y\b|[Ll]et me\b|[Hh]ere\b))",
            re.IGNORECASE,
        ),
        "As an AI assistant,",
    ),
    (
        "self_name_i_am_model", # "I'm ChatGPT" / "I am Claude 3.5 Sonnet" at a clause boundary
        re.compile(
            r"\bI(?:\s+am|['’]m)\s+" + MODEL
            + r"(?=[.,!?;:]|\s+and\b|\s+but\b|\s+so\b|\s+here\b|\s*$)",
            re.IGNORECASE,
        ),
        "I am an AI assistant",
    ),
    (
        "self_name_this_is_speaking", # "This is Gemini speaking"
        re.compile(
            r"\bThis\s+is\s+" + MODEL + r"\s+(?:speaking|here)\b",
            re.IGNORECASE,
        ),
        "This is an AI assistant",
    ),
    (
        "self_name_you_are_talking_to", # "You're talking to Claude"
        re.compile(
            r"\bYou(?:\s+are|['’]re)\s+(?:speaking|chatting|talking)\s+"
            r"(?:with|to)\s+" + MODEL + r"\b",
            re.IGNORECASE,
        ),
        "you are speaking with an AI assistant",
    ),
    (
        "self_name_my_name_is", # "My name is Claude"
        re.compile(r"\bMy\s+name\s+is\s+" + MODEL + r"\b", re.IGNORECASE),
        "I am an AI assistant",
    ),
    (
        "self_name_model_here", # "Gemini here, ..."
        re.compile(r"\b" + MODEL + r"\s+here\b", re.IGNORECASE),
        "As an AI assistant",
    ),
]

def scrubResponse(text):
    if not text:
        return text, []

    matches = []
    scrubbed = text

    for name, pattern, replacement in SCRUB_PATTERNS:
        for hit in pattern.finditer(scrubbed): # log every hit before we replace it
            matches.append({
                "pattern": name,
                "matched_text": hit.group(0),
                "replacement": replacement,
            })
        scrubbed = pattern.sub(replacement, scrubbed)

    return scrubbed, matches # matches is empty when nothing leaked

def randomize(mapping):
    items = list(mapping.items())
    ra.shuffle(items)

    randomized_mapping = {}
    id_to_model = {} # kept aside, never shown to evaluators
    scrub_log = {} # what got scrubbed per response, for the report
    counter = 1

    for model, value in items:
        response_id = f"model-{counter:02d}"
        scrubbed, matches = scrubResponse(value)
        randomized_mapping[response_id] = scrubbed
        id_to_model[response_id] = model
        scrub_log[response_id] = matches
        counter += 1

    return randomized_mapping, id_to_model, scrub_log
